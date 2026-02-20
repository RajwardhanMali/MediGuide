from unittest.mock import patch
import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

MOCK_ORCHESTRATOR_RESULT = {
    "reply": "Do you have a fever?",
    "updated_interview_state": {
        "evidence": [{"id": "s_headache", "choice_id": "present", "source": "initial"}],
        "initial_symptoms": ["s_headache"],
        "current_question": {},
        "interview_complete": False,
        "conditions": [],
        "triage": None,
        "language": "en",
        "turn_count": 1,
    },
    "interview_complete": False,
    "conditions": [],
    "triage": None,
}


def _valid_payload(**overrides):
    base = {
        "user_id": "user_123",
        "message": "I have a headache",
        "interview_state": {},
        "user_profile": {"age": 30, "sex": "male", "medical_history": []},
        "language": "en",
    }
    base.update(overrides)
    return base


@patch("routes.chat.run_chat")
def test_chat_endpoint_success(mock_run_chat):
    mock_run_chat.return_value = MOCK_ORCHESTRATOR_RESULT
    response = client.post("/chat", json=_valid_payload())
    assert response.status_code == 200
    data = response.json()
    assert data["reply"] == "Do you have a fever?"
    assert data["interview_complete"] is False
    assert "updated_interview_state" in data
    assert "conditions" in data
    assert "triage" in data


@patch("routes.chat.run_chat")
def test_chat_endpoint_with_existing_state(mock_run_chat):
    mock_run_chat.return_value = MOCK_ORCHESTRATOR_RESULT
    existing_state = {
        "evidence": [{"id": "s_headache", "choice_id": "present", "source": "initial"}],
        "initial_symptoms": ["s_headache"],
    }
    response = client.post("/chat", json=_valid_payload(interview_state=existing_state))
    assert response.status_code == 200
    mock_run_chat.assert_called_once()


def test_chat_endpoint_missing_user_profile():
    payload = {
        "user_id": "user_123",
        "message": "I have a headache",
        "interview_state": {},
        "language": "en",
    }
    response = client.post("/chat", json=payload)
    assert response.status_code == 422


def test_chat_endpoint_invalid_method():
    response = client.get("/chat")
    assert response.status_code == 405


@patch("routes.chat.run_chat")
def test_chat_endpoint_orchestrator_exception(mock_run_chat):
    mock_run_chat.side_effect = Exception("Internal error")
    response = client.post("/chat", json=_valid_payload())
    assert response.status_code == 500


@patch("routes.chat.run_chat")
def test_chat_endpoint_interview_complete(mock_run_chat):
    completed_result = {
        **MOCK_ORCHESTRATOR_RESULT,
        "interview_complete": True,
        "conditions": [{"id": "c_flu", "name": "Flu", "probability": 0.85}],
        "triage": {"triage_level": "consultation", "label": "Consultation"},
    }
    mock_run_chat.return_value = completed_result
    response = client.post("/chat", json=_valid_payload(message="No, I don't have a rash"))
    assert response.status_code == 200
    data = response.json()
    assert data["interview_complete"] is True
    assert len(data["conditions"]) == 1
    assert data["triage"]["triage_level"] == "consultation"
