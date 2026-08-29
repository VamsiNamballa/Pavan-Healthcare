from __future__ import annotations

import asyncio
import random
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.database import seed
from app.services import check_claim, patient, ranked_patients, risk_score, run_agent, soap, triage


@asynccontextmanager
async def lifespan(_: FastAPI):
    seed()
    yield


app = FastAPI(title="Clinical Ops Learning POC", version="0.1.0", lifespan=lifespan)

class TextIn(BaseModel): patient_id: int | None = None; text: str
class BookingIn(BaseModel): patient_id: int; scheduled_for: str; reason: str; urgency: str = "routine"
class ClaimIn(BaseModel): icd10_code: str; cpt_code: str; documentation: str
class AgentIn(BaseModel): patient_id: int; instruction: str

@app.get("/")
def dashboard(): return FileResponse("app/static/dashboard.html")

@app.get("/health")
def health(): return {"status": "ok", "mode": "local-learning", "medical_use": False}

@app.get("/risk/")
def risks(): return ranked_patients()

@app.get("/risk/{patient_id}")
def risk(patient_id: int):
    row = patient(patient_id)
    if not row: raise HTTPException(404, "patient not found")
    return {**row, **risk_score(row)}

@app.post("/notes/soap")
def notes(payload: TextIn): return {"patient_id": payload.patient_id, "note": soap(payload.text), "mode": "deterministic-local"}

@app.post("/triage/message")
def triage_message(payload: TextIn): return {"patient_id": payload.patient_id, "triage_result": triage(payload.text)}

@app.post("/claims/check")
def claims(payload: ClaimIn):
    errors = check_claim(payload.icd10_code, payload.cpt_code, payload.documentation)
    return {"status": "flagged" if errors else "passed", "errors": errors, "disclaimer": "Educational rules only"}

@app.post("/agent/run")
def agent(payload: AgentIn):
    try: return run_agent(payload.patient_id, payload.instruction)
    except ValueError as e: raise HTTPException(404, str(e))

@app.websocket("/ws/vitals")
async def vitals(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            row = random.choice(ranked_patients()).copy()
            row["heart_rate"] = round(row["heart_rate"] * random.uniform(.96, 1.06), 1)
            row["spo2"] = round(max(82, min(100, row["spo2"] + random.uniform(-2, 1))), 1)
            await websocket.send_json({"patient_id": row["id"], "patient_name": row["name"], "vitals": {"heart_rate": row["heart_rate"], "spo2": row["spo2"]}, **risk_score(row)})
            await asyncio.sleep(2)
    except WebSocketDisconnect: pass

