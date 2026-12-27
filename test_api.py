from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_health_dashboard_and_ai_demo():
    assert client.get("/health").status_code == 200
    assert client.get("/").status_code == 200
    ai = client.get("/ai-test")
    assert ai.status_code == 200
    assert ai.json()["paid_ai_required"] is False


def test_demo_ndr_list_and_pagination():
    response = client.get("/api/ndr?status=open&page=1&page_size=1")
    assert response.status_code == 200
    payload = response.json()
    assert payload["success"] is True
    assert payload["total"] >= 1
    assert len(payload["data"]["data"]) == 1


def start_test_chat(language="English"):
    response = client.post("/api/chat/start", json={
        "shipment_id": "DLV-TEST-001", "customer_name": "Test Customer",
        "reason_code": "CUSTOMER_NOT_REACHABLE", "language": language,
    })
    assert response.status_code == 200
    return response.json()["conversation_id"]


def test_customer_reschedule_flow():
    conversation_id = start_test_chat()
    reply = client.post(f"/api/chat/{conversation_id}/message", json={"text": "RESCHEDULE"})
    assert reply.status_code == 200
    assert reply.json()["outcome"] == "reattempt_requested"
    assert len(client.get(f"/api/chat/{conversation_id}").json()["messages"]) == 3


def test_address_submission_and_stop_opt_out():
    conversation_id = start_test_chat()
    first = client.post(f"/api/chat/{conversation_id}/message", json={"text": "ADDRESS"})
    assert first.json()["status"] == "waiting_for_address"
    second = client.post(f"/api/chat/{conversation_id}/message", json={"text": "12 Lake Road, Hyderabad, 500001"})
    assert second.json()["outcome"] == "address_submitted_for_review"
    stop = client.post(f"/api/chat/{conversation_id}/message", json={"text": "STOP"})
    assert stop.json()["status"] == "opted_out"
    assert client.post(f"/api/chat/{conversation_id}/message", json={"text": "hello"}).status_code == 409


def test_telugu_language_greeting():
    conversation_id = start_test_chat("Telugu")
    history = client.get(f"/api/chat/{conversation_id}").json()
    assert "నమస్కారం" in history["messages"][0]["text"]
