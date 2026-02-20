import logging
from utils.groq_client import chat_completion

logger = logging.getLogger(__name__)

# Languages where short common words should NOT trigger detection
# (these are too ambiguous for 1-2 word inputs like "yes", "no", "ok")
AMBIGUOUS_WORDS = {
    "yes", "no", "ok", "okay", "hi", "hello", "bye", "thanks", "thank you",
    "sure", "maybe", "good", "fine", "great", "nice", "cool",
}


def detect_language(text: str) -> str:
    stripped = text.strip().lower()
    if stripped in AMBIGUOUS_WORDS:
        return "en"  # Too ambiguous — don't misdetect
    if len(stripped.split()) <= 1:
        return "en"

    prompt = [
        {
            "role": "system",
            "content": (
                "You are a language detection assistant. "
                "Respond with ONLY the ISO 639-1 two-letter language code (e.g. en, fr, es, de, hi, ta, bn). "
                "No explanation, no punctuation."
            ),
        },
        {"role": "user", "content": f"Detect the language: {text}"},
    ]
    result = chat_completion(prompt, temperature=0.0, max_tokens=5)
    code = result.strip().lower()[:2]
    if not code.isalpha():
        return "en"
    logger.debug("detect_language('%s') -> %s", text[:40], code)
    return code


def translate_to_english(text: str, source_language: str) -> str:
    if source_language == "en":
        return text
    prompt = [
        {
            "role": "system",
            "content": (
                "You are a professional translator. "
                "Translate the following text to English accurately and naturally. "
                "Preserve the original meaning. "
                "Return ONLY the translated text — no explanation, no prefix like 'Translation:'."
            ),
        },
        {"role": "user", "content": f"Source language: {source_language}\n\n{text}"},
    ]
    result = chat_completion(prompt, temperature=0.0, max_tokens=512)
    logger.debug("translate_to_en [%s]: '%s' -> '%s'", source_language, text[:40], result[:40])
    return result


def translate_from_english(text: str, target_language: str) -> str:
    """
    Translate English text to target language.
    Returns original text if target is English or text is empty.
    Handles long text by bumping token limit.
    """
    if not text or not text.strip():
        return text
    if target_language == "en":
        return text

    # Estimate needed tokens: ~1.5× word count as rough upper bound
    word_count = len(text.split())
    max_tok = max(256, min(int(word_count * 2.5), 1024))

    prompt = [
        {
            "role": "system",
            "content": (
                f"You are a professional translator. "
                f"Translate the following English text to {target_language} completely and accurately. "
                f"Translate EVERY word — do not leave any English text untranslated. "
                f"Preserve the tone, meaning, and formatting. "
                f"Return ONLY the translated text — no explanation, no prefix."
            ),
        },
        {"role": "user", "content": text},
    ]
    result = chat_completion(prompt, temperature=0.0, max_tokens=max_tok)
    logger.debug("translate_from_en [%s]: '%s' -> '%s'", target_language, text[:40], result[:40])
    return result