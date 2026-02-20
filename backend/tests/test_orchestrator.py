from unittest.mock import patch, MagicMock
import pytest
from services.orchestrator import run_chat


MOCK_GRAPH_RESULT = {
    "reply": "Do you have a fever?",
    "interview_state": {
        "evidence": [{"id": "s_headache", "choice_id": "present", "source": "initial"}],
        "initial_symptoms": ["s_headache"],
        "current_question": {"type": "single", "text": "Do you have a fever?", "items": []},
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


@patch("services.orchestrator.translate_from_english")
@patch("services.orchestrator.translate_to_english")
@patch("services.orchestrator.detect_language")
@patch("services.orchestrator.interview_graph")
def test_run_chat_english(mock_graph, mock_detect, mock_to_en, mock_from_en):
    mock_detect.return_value = "en"
    mock_to_en.return_value = "I have a headache"
    mock_from_en.return_value = "Do you have a fever?"
    mock_graph.invoke.return_value = MOCK_GRAPH_RESULT

    result = run_chat(
        message="I have a headache",
        interview_state={},
        age=30,
        sex="male",
        language="en",
    )

    assert result["reply"] == "Do you have a fever?"
    assert result["interview_complete"] is False
    assert "updated_interview_state" in result
    mock_graph.invoke.assert_called_once()


@patch("services.orchestrator.translate_from_english")
@patch("services.orchestrator.translate_to_english")
@patch("services.orchestrator.detect_language")
@patch("services.orchestrator.interview_graph")
def test_run_chat_french(mock_graph, mock_detect, mock_to_en, mock_from_en):
    mock_detect.return_value = "fr"
    mock_to_en.return_value = "I have a headache"
    mock_from_en.return_value = "Avez-vous de la fièvre?"
    mock_graph.invoke.return_value = MOCK_GRAPH_RESULT

    result = run_chat(
        message="J'ai mal à la tête",
        interview_state={},
        age=30,
        sex="male",
        language="fr",
    )

    assert result["reply"] == "Avez-vous de la fièvre?"
    mock_to_en.assert_called_once_with("J'ai mal à la tête", "fr")
    mock_from_en.assert_called_once()


@patch("services.orchestrator.translate_from_english")
@patch("services.orchestrator.translate_to_english")
@patch("services.orchestrator.detect_language")
@patch("services.orchestrator.interview_graph")
def test_run_chat_returns_correct_structure(mock_graph, mock_detect, mock_to_en, mock_from_en):
    mock_detect.return_value = "en"
    mock_to_en.return_value = "test message"
    mock_from_en.return_value = "test reply"
    completed_result = {**MOCK_GRAPH_RESULT, "interview_complete": True, "conditions": [{"id": "c_flu"}], "triage": {"triage_level": "consultation"}}
    mock_graph.invoke.return_value = completed_result

    result = run_chat("test", {}, 25, "female", "en")

    assert "reply" in result
    assert "updated_interview_state" in result
    assert "interview_complete" in result
    assert "conditions" in result
    assert "triage" in result
