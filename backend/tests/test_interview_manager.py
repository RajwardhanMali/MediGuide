import pytest
from services.interview_manager import (
    start_new_interview,
    continue_interview,
    detect_context_switch,
    complete_interview,
    set_current_question,
)


def test_start_new_interview():
    evidence = [{"id": "s_headache", "choice_id": "present", "source": "initial"}]
    state = start_new_interview(evidence, language="en")
    assert state["evidence"] == evidence
    assert state["initial_symptoms"] == ["s_headache"]
    assert state["interview_complete"] is False
    assert state["language"] == "en"


def test_continue_interview_adds_new_evidence():
    initial_evidence = [{"id": "s_headache", "choice_id": "present", "source": "initial"}]
    state = start_new_interview(initial_evidence)
    new_evidence = [{"id": "s_fever", "choice_id": "present", "source": "suggest"}]
    updated = continue_interview(state, new_evidence)
    assert len(updated["evidence"]) == 2
    assert updated["turn_count"] == 1


def test_continue_interview_does_not_duplicate_evidence():
    initial_evidence = [{"id": "s_headache", "choice_id": "present", "source": "initial"}]
    state = start_new_interview(initial_evidence)
    duplicate_evidence = [{"id": "s_headache", "choice_id": "present", "source": "suggest"}]
    updated = continue_interview(state, duplicate_evidence)
    assert len(updated["evidence"]) == 1


def test_detect_context_switch_true():
    state = {
        "initial_symptoms": ["s_headache", "s_fever"],
        "evidence": [],
    }
    new_evidence = [{"id": "s_knee_pain", "choice_id": "present"}]
    assert detect_context_switch(state, new_evidence, threshold=0.3) is True


def test_detect_context_switch_false():
    state = {
        "initial_symptoms": ["s_headache", "s_fever"],
        "evidence": [],
    }
    new_evidence = [{"id": "s_headache", "choice_id": "present"}]
    assert detect_context_switch(state, new_evidence, threshold=0.3) is False


def test_detect_context_switch_no_initial_symptoms():
    state = {"initial_symptoms": [], "evidence": []}
    new_evidence = [{"id": "s_headache", "choice_id": "present"}]
    assert detect_context_switch(state, new_evidence) is False


def test_detect_context_switch_no_new_evidence():
    state = {"initial_symptoms": ["s_headache"], "evidence": []}
    assert detect_context_switch(state, []) is False


def test_complete_interview():
    state = start_new_interview([{"id": "s_headache", "choice_id": "present", "source": "initial"}])
    conditions = [{"id": "c_flu", "name": "Flu", "probability": 0.9}]
    triage = {"triage_level": "consultation", "label": "Consultation"}
    completed = complete_interview(state, conditions, triage)
    assert completed["interview_complete"] is True
    assert completed["conditions"] == conditions
    assert completed["triage"] == triage
    assert completed["current_question"] == {}


def test_set_current_question():
    state = start_new_interview([])
    question = {"type": "single", "text": "Do you have a fever?", "items": []}
    updated = set_current_question(state, question)
    assert updated["current_question"] == question
