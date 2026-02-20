import json
import logging
from services.infermedica_service import parse_symptoms, search_symptom
from utils.groq_client import chat_completion

logger = logging.getLogger(__name__)

# ── Symptom extraction prompt ──────────────────────────────────────────────────
LLM_SYMPTOM_PROMPT = """Extract medical symptoms from the user message.
Return a JSON array only. Each item: {"symptom": "<short phrase>", "present": true/false}
Examples: [{"symptom": "headache", "present": true}, {"symptom": "fever", "present": true}]
If none found: []
Return ONLY the JSON array, no markdown, no explanation."""

# ── Answer interpretation prompt ───────────────────────────────────────────────
ANSWER_INTERP_PROMPT = """Interpret the patient's answer to a yes/no medical question.
Question: {question}
Answer: {answer}
Reply with exactly one word — present, absent, or unknown — nothing else."""

GROUP_ANSWER_PROMPT = """The bot asked: {question}
Options: {options}
Patient answered: {answer}

Map each option ID to present, absent, or unknown based on the answer.
Return ONLY a JSON object like: {{"s_13": "present", "s_98": "absent"}}"""

# ── Deterministic yes/no sets ──────────────────────────────────────────────────
_PRESENT = {
    "yes", "yeah", "yep", "yup", "yea", "sure", "correct", "right", "true",
    "definitely", "absolutely", "certainly", "affirmative", "indeed",
    "i do", "i have", "i did", "i think so", "a little", "a bit",
    "kind of", "kinda", "sort of", "sometimes", "occasionally", "mild",
    "slight", "slightly", "somewhat", "mildly",
}
_ABSENT = {
    "no", "nope", "nah", "nay", "never", "not", "none", "false", "negative",
    "i don't", "i dont", "i haven't", "i haven't", "i do not", "i have not",
    "not really", "not much", "barely", "hardly", "no i don't", "no i do not",
    "no bro", "no man",
}
_UNKNOWN = {
    "maybe", "perhaps", "possibly", "not sure", "don't know", "dont know",
    "unsure", "uncertain", "hard to say", "i think", "i'm not sure",
}


def _deterministic_choice(answer: str) -> str | None:
    """Fast deterministic yes/no/unknown detection. Returns None if ambiguous."""
    a = answer.lower().strip().rstrip(".,!?")
    # Exact match first
    if a in _PRESENT:
        return "present"
    if a in _ABSENT:
        return "absent"
    if a in _UNKNOWN:
        return "unknown"
    # Substring scan for multi-word answers
    for phrase in sorted(_ABSENT, key=len, reverse=True):
        if phrase in a:
            return "absent"
    for phrase in sorted(_UNKNOWN, key=len, reverse=True):
        if phrase in a:
            return "unknown"
    for phrase in sorted(_PRESENT, key=len, reverse=True):
        if phrase in a:
            return "present"
    return None


def _interpret_answer(question_text: str, answer: str) -> str:
    """Interpret yes/no answer: deterministic first, LLM fallback."""
    choice = _deterministic_choice(answer)
    if choice:
        logger.info("answer interpreted deterministically: '%s' -> %s", answer, choice)
        return choice

    # LLM fallback for ambiguous natural language
    prompt = [
        {"role": "system", "content": ANSWER_INTERP_PROMPT.format(
            question=question_text, answer=answer)},
    ]
    raw = chat_completion(prompt, temperature=0.0, max_tokens=5)
    result = raw.strip().lower().split()[0] if raw.strip() else "unknown"
    if result not in {"present", "absent", "unknown"}:
        result = "unknown"
    logger.info("answer interpreted by LLM: '%s' -> %s", answer, result)
    return result


def extract_evidence(message: str, age: int, sex: str, use_llm_fallback: bool = True) -> list[dict]:
    # Primary: Infermedica parse()
    evidence = parse_symptoms(text=message, age=age, sex=sex)
    if evidence:
        logger.info("extract_evidence: parse() -> %d items", len(evidence))
        return evidence

    if not use_llm_fallback:
        return []

    logger.info("extract_evidence: parse() empty, trying LLM fallback")
    prompt = [
        {"role": "system", "content": LLM_SYMPTOM_PROMPT},
        {"role": "user", "content": message},
    ]
    raw = chat_completion(prompt, temperature=0.0, max_tokens=256)

    try:
        clean = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        items = json.loads(clean)
        if not isinstance(items, list):
            return []
    except (json.JSONDecodeError, TypeError) as exc:
        logger.error("LLM symptom JSON parse failed: %s | raw=%s", exc, raw)
        return []

    result = []
    seen_ids: set[str] = set()

    for item in items:
        if not isinstance(item, dict) or "symptom" not in item:
            continue
        phrase = item["symptom"].strip()
        choice_id = "present" if item.get("present", True) else "absent"

        hits = search_symptom(phrase, age=age, sex=sex)
        if not hits:
            # Try each word individually
            for word in phrase.split():
                if len(word) > 3:
                    hits = search_symptom(word, age=age, sex=sex)
                    if hits:
                        break

        if not hits:
            logger.warning("Could not resolve '%s' to Infermedica ID, skipping", phrase)
            continue

        eid = hits[0]["id"]
        if eid in seen_ids:
            continue
        seen_ids.add(eid)
        logger.info("Resolved '%s' -> %s (%s)", phrase, eid, hits[0].get("label"))
        result.append({"id": eid, "choice_id": choice_id, "source": "initial"})

    logger.info("extract_evidence LLM fallback: resolved %d/%d", len(result), len(items))
    return result


def answer_to_evidence(question: dict, answer: str, age: int, sex: str, already_asked: bool = False) -> list[dict]:
    """
    Convert user answer to Infermedica evidence format.
    already_asked: if True and answer resolves to 'unknown', use 'absent' instead
    so Infermedica doesn't loop on the same question.
    """
    q_type = question.get("type", "single")
    items = question.get("items", [])
    question_text = question.get("text", "")

    if not items:
        logger.warning("answer_to_evidence: question has no items")
        return []

    if q_type == "single":
        item = items[0]
        item_id = item.get("id", "")
        if not item_id:
            return []
        choice_id = _interpret_answer(question_text, answer)
        # If user was unclear and this question was already asked, treat as absent
        # to prevent Infermedica from asking the same thing again
        if choice_id == "unknown" and already_asked:
            logger.info("answer_to_evidence: 'unknown' on repeated question %s -> forcing 'absent'", item_id)
            choice_id = "absent"
        logger.info("answer_to_evidence [single]: %s -> %s", item_id, choice_id)
        return [{"id": item_id, "choice_id": choice_id, "source": "suggest"}]

    elif q_type == "group_single":
        options_desc = ", ".join(f'{i["id"]} ({i.get("name", "")})' for i in items)
        prompt = [
            {"role": "system", "content": GROUP_ANSWER_PROMPT.format(
                question=question_text, options=options_desc, answer=answer)},
        ]
        raw = chat_completion(prompt, temperature=0.0, max_tokens=200)
        try:
            clean = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
            mapping: dict = json.loads(clean)
        except (json.JSONDecodeError, TypeError):
            logger.warning("group answer LLM parse failed, defaulting to unknown")
            return [{"id": i["id"], "choice_id": "unknown", "source": "suggest"} for i in items]

        evidence = []
        for item in items:
            iid = item.get("id", "")
            choice = mapping.get(iid, "unknown")
            if choice not in {"present", "absent", "unknown"}:
                choice = "unknown"
            logger.info("answer_to_evidence [group]: %s -> %s", iid, choice)
            evidence.append({"id": iid, "choice_id": choice, "source": "suggest"})
        return evidence

    return []