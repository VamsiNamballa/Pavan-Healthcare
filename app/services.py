from __future__ import annotations

import math
import re
from datetime import datetime, timedelta, timezone

from app.database import connect

FEATURES = ("age", "heart_rate", "resp_rate", "temp_c", "systolic_bp", "wbc", "lactate", "spo2")


def risk_score(patient: dict) -> dict:
    """Transparent educational score; not a validated clinical model."""
    z = (-1.8 + .018 * patient["age"] + .025 * patient["heart_rate"]
         + .09 * patient["resp_rate"] + .55 * (patient["temp_c"] - 37)
         - .022 * patient["systolic_bp"] + .07 * patient["wbc"]
         + .62 * patient["lactate"] - .08 * patient["spo2"])
    score = round(1 / (1 + math.exp(-z)), 3)
    band = "HIGH" if score >= .65 else "MODERATE" if score >= .3 else "LOW"
    return {"risk_score": score, "risk_band": band}


def patient(patient_id: int) -> dict | None:
    with connect() as db:
        row = db.execute("SELECT * FROM patients WHERE id=?", (patient_id,)).fetchone()
    return dict(row) if row else None


def ranked_patients() -> list[dict]:
    with connect() as db:
        rows = [dict(r) for r in db.execute("SELECT * FROM patients")]
    result = [{**r, **risk_score(r)} for r in rows]
    return sorted(result, key=lambda x: x["risk_score"], reverse=True)


def triage(text: str) -> dict:
    value = text.lower()
    emergencies = ("chest pain", "can't breathe", "cannot breathe", "severe bleeding", "suicidal", "face droop", "anaphylaxis")
    urgent = ("fever", "wheezing", "persistent", "worsening", "infection")
    if any(x in value for x in emergencies):
        return {"urgency": "er_now", "message": "Possible emergency signs detected. Call emergency services now; do not rely on this demo."}
    if any(x in value for x in urgent):
        return {"urgency": "book_appointment", "message": "Arrange prompt clinical assessment. This demo does not diagnose."}
    return {"urgency": "self_care", "message": "No emergency keyword was detected. Monitor symptoms and seek professional advice if concerned."}


def soap(text: str) -> dict:
    sentences = [s.strip() for s in re.split(r"[.\n]+", text) if s.strip()]
    objective = [s for s in sentences if re.search(r"\b(bp|heart rate|temperature|spo2|exam|measured)\b", s, re.I)]
    plan = [s for s in sentences if re.search(r"\b(plan|start|order|follow|return|prescribe)\b", s, re.I)]
    remaining = [s for s in sentences if s not in objective and s not in plan]
    return {"subjective": " ".join(remaining) or "Not stated", "objective": " ".join(objective) or "Not stated", "assessment": "Not generated in local deterministic mode", "plan": " ".join(plan) or "Not stated"}


def check_claim(icd10: str, cpt: str, documentation: str) -> list[str]:
    errors = []
    if not re.fullmatch(r"[A-Z][0-9]{2}(?:\.[A-Z0-9]{1,4})?", icd10): errors.append("Invalid ICD-10 format")
    if not re.fullmatch(r"[0-9]{5}", cpt): errors.append("Invalid CPT format")
    if (icd10, cpt) in {("Z00.00", "99215"), ("J06.9", "71046")}: errors.append("Known educational diagnosis/procedure mismatch")
    if len(documentation.strip()) < 25: errors.append("Supporting documentation is too short")
    return errors


GUIDELINES = {
    "sepsis": "Educational sample: assess lactate and perfusion promptly; escalate suspected sepsis to a qualified clinician.",
    "heart failure": "Educational sample: medication reconciliation, symptom monitoring, and timely follow-up can reduce readmission risk.",
    "atrial fibrillation": "Educational sample: clinician-led stroke and bleeding risk assessment guides anticoagulation decisions.",
}


def search_guidelines(query: str) -> dict:
    words = set(re.findall(r"[a-z]+", query.lower()))
    key = max(GUIDELINES, key=lambda k: len(words & set(k.split())))
    return {"topic": key, "text": GUIDELINES[key]}


def run_agent(patient_id: int, instruction: str) -> dict:
    chart = patient(patient_id)
    if not chart: raise ValueError("patient not found")
    trace = [{"tool": "get_patient_chart", "result": chart}]
    risk = risk_score(chart)
    trace.append({"tool": "check_risk_score", "result": risk})
    actions = []
    if risk["risk_band"] in {"MODERATE", "HIGH"}:
        guide = search_guidelines(instruction)
        trace.append({"tool": "search_guidelines", "result": guide})
        if "lactate" in instruction.lower():
            with connect() as db:
                cur = db.execute("INSERT INTO lab_orders(patient_id,test_name) VALUES (?,?)", (patient_id, "lactate panel"))
                order_id = cur.lastrowid
            trace.append({"tool": "order_lab_test", "result": {"order_id": order_id}}); actions.append("lactate panel ordered")
        when = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
        with connect() as db:
            cur = db.execute("INSERT INTO appointments(patient_id,scheduled_for,reason,urgency) VALUES (?,?,?,?)", (patient_id, when, "risk follow-up", "urgent"))
            appointment_id = cur.lastrowid
        trace.append({"tool": "schedule_followup", "result": {"appointment_id": appointment_id, "scheduled_for": when}}); actions.append("follow-up scheduled")
    return {"summary": f"Risk is {risk['risk_band']} ({risk['risk_score']}). " + (", ".join(actions) or "No write actions taken."), "trace": trace}
