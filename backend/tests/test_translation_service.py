from unittest.mock import patch
import pytest
from services.translation_service import detect_language, translate_to_english, translate_from_english


@patch("services.translation_service.chat_completion")
def test_detect_language_english(mock_cc):
    mock_cc.return_value = "en"
    result = detect_language("I have a headache")
    assert result == "en"
    mock_cc.assert_called_once()


@patch("services.translation_service.chat_completion")
def test_detect_language_french(mock_cc):
    mock_cc.return_value = "fr"
    result = detect_language("J'ai mal à la tête")
    assert result == "fr"


@patch("services.translation_service.chat_completion")
def test_detect_language_invalid_falls_back_to_en(mock_cc):
    mock_cc.return_value = "xyz123"
    result = detect_language("some text")
    assert result == "en"


@patch("services.translation_service.chat_completion")
def test_translate_to_english_skips_if_already_english(mock_cc):
    result = translate_to_english("Hello", "en")
    assert result == "Hello"
    mock_cc.assert_not_called()


@patch("services.translation_service.chat_completion")
def test_translate_to_english_calls_llm(mock_cc):
    mock_cc.return_value = "I have a headache"
    result = translate_to_english("J'ai mal à la tête", "fr")
    assert result == "I have a headache"
    mock_cc.assert_called_once()


@patch("services.translation_service.chat_completion")
def test_translate_from_english_skips_if_target_english(mock_cc):
    result = translate_from_english("You have a fever", "en")
    assert result == "You have a fever"
    mock_cc.assert_not_called()


@patch("services.translation_service.chat_completion")
def test_translate_from_english_calls_llm(mock_cc):
    mock_cc.return_value = "Vous avez de la fièvre"
    result = translate_from_english("You have a fever", "fr")
    assert result == "Vous avez de la fièvre"
    mock_cc.assert_called_once()
