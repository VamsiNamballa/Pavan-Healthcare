from fastapi.testclient import TestClient
from app.main import app

def test_end_to_end():
    with TestClient(app) as client:
        assert client.get("/health").json()["status"] == "ok"
        risks = client.get("/risk/").json()
        assert risks[0]["name"] == "Jordan Chen"
        claim = client.post("/claims/check", json={"icd10_code":"J06.9","cpt_code":"71046","documentation":"short"}).json()
        assert claim["status"] == "flagged"
        triage = client.post("/triage/message", json={"patient_id":1,"text":"severe chest pain"}).json()
        assert triage["triage_result"]["urgency"] == "er_now"
        run = client.post("/agent/run", json={"patient_id":4,"instruction":"Review sepsis guidance and order lactate"}).json()
        assert len(run["trace"]) >= 4

