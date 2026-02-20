from utils.groq_client import chat_completion


def detect_language(text: str) -> str:
    prompt = [
        {
            "role": "system",
            "content": (
                "You are a language detection assistant. "
                "Respond ONLY with the ISO 639-1 two-letter language code (e.g. en, fr, es, de). "
                "No explanation."
            ),
        },
        {"role": "user", "content": f"Detect the language of this text: {text}"},
    ]
    try:
        result = chat_completion(prompt, temperature=0.0, max_tokens=5)
    except Exception:  # allow operation when groq is absent or API fails
        return "en"

    code = result.strip().lower()[:2]
    if not code.isalpha():
        return "en"
    return code


def translate_to_english(text: str, source_language: str) -> str:
    if source_language == "en":
        return text
    prompt = [
        {
            "role": "system",
            "content": (
                "You are a professional medical translator. "
                "Translate the following text to English. "
                "Return ONLY the translated text, no explanation."
            ),
        },
        {
            "role": "user",
            "content": f"Source language: {source_language}\nText: {text}",
        },
    ]
    try:
        return chat_completion(prompt, temperature=0.1, max_tokens=512)
    except Exception:
        # if the model isn't available, fall back to returning the original text so
        # the rest of the pipeline can continue.
        return text


def translate_from_english(text: str, target_language: str) -> str:
    if target_language == "en":
        return text
    prompt = [
        {
            "role": "system",
            "content": (
                "You are a professional medical translator. "
                "Translate the following English text to the target language. "
                "Return ONLY the translated text, no explanation."
            ),
        },
        {
            "role": "user",
            "content": f"Target language: {target_language}\nText: {text}",
        },
    ]
    try:
        return chat_completion(prompt, temperature=0.1, max_tokens=512)
    except Exception:
        return text
