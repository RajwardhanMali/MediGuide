from unittest.mock import patch
import pytest
from services.intent_router import classify_intent


@patch("services.intent_router.chat_completion")
def test_classify_new_symptom(mock_cc):
    mock_cc.return_value = "NEW_SYMPTOM"
    result = classify_intent("I have a headache and fever")
    assert result == "NEW_SYMPTOM"


@patch("services.intent_router.chat_completion")
def test_classify_answer_question(mock_cc):
    mock_cc.return_value = "ANSWER_QUESTION"
    result = classify_intent("Yes", {"text": "Do you have a cough?"})
    assert result == "ANSWER_QUESTION"


@patch("services.intent_router.chat_completion")
def test_classify_emergency(mock_cc):
    mock_cc.return_value = "EMERGENCY"
    result = classify_intent("I have severe chest pain and cannot breathe")
    assert result == "EMERGENCY"


@patch("services.intent_router.chat_completion")
def test_classify_off_topic(mock_cc):
    mock_cc.return_value = "OFF_TOPIC"
    result = classify_intent("What is the weather today?")
    assert result == "OFF_TOPIC"


@patch("services.intent_router.chat_completion")
def test_classify_general_query(mock_cc):
    mock_cc.return_value = "GENERAL_QUERY"
    result = classify_intent("How do I prevent flu?")
    assert result == "GENERAL_QUERY"


@patch("services.intent_router.chat_completion")
def test_invalid_intent_falls_back_to_general_query(mock_cc):
    mock_cc.return_value = "UNKNOWN_INTENT_XYZ"
    result = classify_intent("something unclear")
    assert result == "GENERAL_QUERY"
