from unittest.mock import patch, MagicMock
import pytest
from services.infermedica_service import parse_symptoms, run_diagnosis, run_triage


def _make_mention(id_="s_13", choice_id="present"):
    m = MagicMock()
    m.id = id_
    m.choice_id = choice_id
    return m


def _make_condition(id_, name, prob):
    c = MagicMock()
    c.id = id_
    c.name = name
    c.common_name = name
    c.probability = prob
    return c


@patch("services.infermedica_service._get_api")
def test_parse_symptoms_returns_evidence(mock_get_api):
    api = MagicMock()
    parse_result = MagicMock()
    parse_result.mentions = [_make_mention("s_13")]
    api.parse.return_value = parse_result
    mock_get_api.return_value = api

    result = parse_symptoms("I have a headache", 30, "male")
    assert len(result) == 1
    assert result[0]["id"] == "s_13"
    assert result[0]["choice_id"] == "present"


@patch("services.infermedica_service._get_api")
def test_parse_symptoms_empty_on_exception(mock_get_api):
    api = MagicMock()
    api.parse.side_effect = Exception("API error")
    mock_get_api.return_value = api

    result = parse_symptoms("some text", 30, "male")
    assert result == []


@patch("services.infermedica_service._get_api")
def test_run_diagnosis_returns_conditions_and_question(mock_get_api):
    api = MagicMock()
    diag_result = MagicMock()
    diag_result.conditions = [_make_condition("c_flu", "Flu", 0.8)]
    question = MagicMock()
    question.type = "single"
    question.text = "Do you have a fever?"
    item = MagicMock()
    item.id = "s_13"
    item.name = "Fever"
    item.choices = []
    question.items = [item]
    diag_result.question = question
    diag_result.should_stop = False
    api.diagnosis.return_value = diag_result
    mock_get_api.return_value = api

    result = run_diagnosis([{"id": "s_13", "choice_id": "present"}], 30, "male")
    assert len(result["conditions"]) == 1
    assert result["conditions"][0]["name"] == "Flu"
    assert result["question"]["text"] == "Do you have a fever?"
    assert result["should_stop"] is False


@patch("services.infermedica_service._get_api")
def test_run_diagnosis_filters_invalid_evidence_ids(mock_get_api):
    api = MagicMock()
    diag_result = MagicMock()
    diag_result.conditions = []
    diag_result.question = None
    diag_result.should_stop = False
    api.diagnosis.return_value = diag_result
    mock_get_api.return_value = api

    # Mix of valid and invalid IDs — invalid should be stripped
    evidence = [
        {"id": "s_13", "choice_id": "present"},
        {"id": "s_fever", "choice_id": "present"},   # invalid — name not number
        {"id": "p_144", "choice_id": "present"},
        {"id": "x_99", "choice_id": "present"},       # invalid prefix
    ]
    run_diagnosis(evidence, 30, "male")
    call_args = api.diagnosis.call_args[0][0]
    sent_ids = [e["id"] for e in call_args["evidence"]]
    assert "s_13" in sent_ids
    assert "p_144" in sent_ids
    assert "s_fever" not in sent_ids
    assert "x_99" not in sent_ids


@patch("services.infermedica_service._get_api")
def test_run_diagnosis_empty_when_all_evidence_invalid(mock_get_api):
    api = MagicMock()
    mock_get_api.return_value = api
    result = run_diagnosis([{"id": "s_fever", "choice_id": "present"}], 30, "male")
    assert result == {"conditions": [], "question": None, "should_stop": False}
    api.diagnosis.assert_not_called()


@patch("services.infermedica_service._get_api")
def test_run_triage_returns_triage_level(mock_get_api):
    api = MagicMock()
    triage_result = MagicMock()
    triage_result.triage_level = "consultation"
    triage_result.label = "Consultation"
    triage_result.description = "See a doctor"
    triage_result.serious = []
    api.triage.return_value = triage_result
    mock_get_api.return_value = api

    result = run_triage([{"id": "s_13", "choice_id": "present"}], 30, "male")
    assert result["triage_level"] == "consultation"
    assert result["label"] == "Consultation"