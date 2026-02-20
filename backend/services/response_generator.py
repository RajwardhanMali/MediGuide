"""
Response generator — produces structured block lists for the Infermedica interview module.
Warm, conversational tone. Single unified summary block at end.
"""
import logging
from utils.groq_client import chat_completion
from services.recommendation_service import get_recommendation

logger = logging.getLogger(__name__)

# Acknowledgement pool — rotated to avoid feeling repetitive
_ACK_MAP = {
    "yes": "Got it, noted.",
    "yeah": "Okay, noted.",
    "yep": "Understood.",
    "yup": "Noted.",
    "no": "Alright, good to know.",
    "nope": "Okay, that's helpful.",
    "nah": "Alright.",
    "not really": "Alright, that's useful to know.",
    "a little": "Thanks for letting me know.",
    "a bit": "Noted, that's helpful.",
    "sometimes": "Okay, that context helps.",
    "maybe": "Understood, we'll keep that in mind.",
    "i don't know": "No worries, that's fine.",
    "not sure": "That's okay, don't worry about it.",
}

WARM_QUESTION_PROMPT = """You are MediGuide, a warm and empathetic medical assistant.

You need to ask a diagnostic question to a patient who has just told you about their symptoms.
Make it feel like a natural part of the conversation — not a clinical interview form.

The question to ask: {question}

Rules:
- 1-2 sentences only
- Start with a very brief empathetic connector if appropriate (e.g., "To help me understand better," / "Just to get a clearer picture,")
- Keep the actual question clear and simple
- Do NOT diagnose or mention conditions
- Do NOT add greetings or filler like "Great!" or "I'm so glad..."
- Return ONLY the final question text

Examples of good output:
"To help me understand better, have you been running a fever or feeling unusually warm?"
"Just to get a clearer picture — is the pain on one side or does it feel more widespread?"
"Have you noticed any nausea or stomach discomfort along with this?"
"""


def generate_question_block(simplified_question: str, q_type: str = "single") -> dict:
    return {
        "type": "question",
        "content": simplified_question or "Can you describe what you're feeling in a bit more detail?",
        "question_type": q_type,
    }


def generate_warm_question(raw_question: str) -> str:
    """Wrap a simplified question in a warm conversational framing."""
    prompt = [
        {"role": "system", "content": WARM_QUESTION_PROMPT.format(question=raw_question)},
    ]
    result = chat_completion(prompt, temperature=0.4, max_tokens=100)
    return result.strip() if result.strip() else raw_question


def generate_completion_blocks(conditions: list[dict], triage: dict | None) -> list[dict]:
    """
    Build a SINGLE unified summary block containing everything:
    - Warm intro message
    - Top conditions with probabilities
    - Triage level, urgency, action
    - Friendly closing advice

    This replaces the previous pattern of separate text + summary blocks,
    so the frontend only needs to render one card.
    """
    triage_level = triage.get("triage_level", "unknown") if triage else "unknown"
    rec = get_recommendation(triage_level)
    label = triage.get("label", triage_level) if triage else triage_level

    # Build the narrative content for the summary card
    cond_names = []
    if conditions:
        for c in conditions[:3]:
            name = c.get("common_name") or c.get("name", "Unknown")
            prob = round(c.get("probability", 0) * 100)
            cond_names.append(f"{name} ({prob}%)")

    # Use LLM to write a warm, unified closing message
    closing_prompt = [
        {
            "role": "system",
            "content": (
                "You are MediGuide, a warm and caring medical assistant. "
                "Write a brief, friendly closing message (2-3 sentences) summarising a symptom check. "
                "Be warm and reassuring. Never diagnose. Always recommend seeing a doctor. "
                "Do not use bullet points or lists. Plain prose only."
            ),
        },
        {
            "role": "user",
            "content": (
                f"Conditions identified: {', '.join(cond_names) if cond_names else 'inconclusive'}.\n"
                f"Triage level: {label}.\n"
                f"Recommended action: {rec.get('action', '')}.\n"
                "Write the closing message now."
            ),
        },
    ]
    narrative = chat_completion(closing_prompt, temperature=0.4, max_tokens=150)

    return [{
        "type": "summary",
        "content": narrative,
        "conditions": conditions[:3],
        "triage_level": triage_level,
        "urgency": rec.get("urgency"),
        "action": rec.get("action"),
        "timeframe": rec.get("timeframe"),
        "care_setting": rec.get("care_setting"),
        "label": label,
        # Serious conditions from triage (may be empty list)
        "serious": triage.get("serious", []) if triage else [],
    }]


def generate_no_evidence_block() -> dict:
    return {
        "type": "text",
        "content": "I want to make sure I understand what you're experiencing. Could you describe your symptoms in a bit more detail?",
    }


def generate_acknowledgement_block(message: str) -> dict:
    """Return a brief, varied acknowledgement before the next question."""
    key = message.lower().strip().rstrip(".,!?")
    ack = _ACK_MAP.get(key, "")
    if not ack:
        # LLM for anything not in the map
        prompt = [
            {
                "role": "system",
                "content": (
                    "Generate a brief 3-6 word empathetic acknowledgement for a patient's answer in a medical interview. "
                    "Vary your responses — don't always say 'Got it' or 'Noted'. "
                    "Examples: 'Thanks for letting me know.', 'Okay, that helps.', 'Understood, that's useful.', 'Alright, good to know.' "
                    "Return ONLY the acknowledgement, no punctuation needed at end."
                ),
            },
            {"role": "user", "content": f"Patient answered: {message}"},
        ]
        ack = chat_completion(prompt, temperature=0.6, max_tokens=15).strip()
    return {"type": "text", "content": ack}