import logging
from utils.groq_client import chat_completion

logger = logging.getLogger(__name__)

VALID_INTENTS = {
    "REPORT_SYMPTOM",       # user describes symptoms they are experiencing
    "ANSWER_QUESTION",      # user is answering a bot diagnostic question
    "HEALTH_QUERY",         # general health/medical information question (no personal symptoms)
    "SEARCH_REQUEST",       # user explicitly wants links, videos, resources
    "EMERGENCY",            # life-threatening situation
    "OFF_TOPIC",            # unrelated to health
    "CHITCHAT",             # greeting, thanks, small talk
}

SYSTEM_PROMPT = """You are a medical chatbot intent classifier.

Classify the user message into EXACTLY one of these intents:

REPORT_SYMPTOM   - user describes a symptom they are personally experiencing right now
                   e.g. "I have a headache", "my throat hurts", "I feel dizzy"

ANSWER_QUESTION  - user is directly responding to a question the bot just asked
                   RULE: if the bot has a pending question AND user gives any response, use this
                   e.g. "yes", "no", "a little", "since yesterday", "on my left side"

HEALTH_QUERY     - user asks for health/medical information without reporting personal symptoms
                   e.g. "what causes migraines?", "how does flu spread?", "what is hypertension?"

SEARCH_REQUEST   - user explicitly wants links, videos, or external resources
                   e.g. "show me videos about headaches", "find articles about fever", "search for flu remedies"

EMERGENCY        - life-threatening emergency
                   e.g. "I can't breathe", "severe chest pain and sweating", "I'm having a stroke"

CHITCHAT         - greeting, thanks, small talk, not health-related
                   e.g. "hi", "thanks", "you're helpful", "how are you"

OFF_TOPIC        - completely unrelated to health
                   e.g. "what's the weather?", "tell me a joke", "write me code"

RULES:
- If bot has a PENDING QUESTION and user gives ANY response → ANSWER_QUESTION (highest priority)
- Short responses (yes/no/maybe/a little/since morning) with pending question → ANSWER_QUESTION
- Only use REPORT_SYMPTOM for first-person present symptoms
- HEALTH_QUERY is for information-seeking, not symptom reporting

Reply with ONLY the intent name, nothing else."""


def classify_intent(message: str, current_question: dict | None = None) -> str:
    context = ""
    if current_question and current_question.get("text"):
        context = (
            f'\n\nPENDING BOT QUESTION: "{current_question["text"]}"'
            "\nSince the bot has a pending question, if the user's response is plausibly an answer, use ANSWER_QUESTION."
        )

    prompt = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"User message: {message}{context}"},
    ]
    result = chat_completion(prompt, temperature=0.0, max_tokens=20)
    intent = result.strip().upper().split()[0]  # take first word in case of explanation
    if intent not in VALID_INTENTS:
        # Safe fallbacks
        if current_question and current_question.get("text"):
            return "ANSWER_QUESTION"
        return "HEALTH_QUERY"
    logger.info("intent: '%s' -> %s", message[:50], intent)
    return intent