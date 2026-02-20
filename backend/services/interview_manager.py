import logging
from typing import Any

logger = logging.getLogger(__name__)

CONTEXT_SWITCH_THRESHOLD = 0.3
MAX_EVIDENCE_ITEMS = 30
MAX_QUESTIONS = 10  # Force triage after this many questions regardless of should_stop


def _default_state() -> dict[str, Any]:
    return {
        "evidence": [],
        "initial_symptoms": [],
        "current_question": {},
        "asked_question_ids": [],   # track which question item IDs have been asked
        "interview_complete": False,
        "conditions": [],
        "triage": None,
        "language": "en",
        "turn_count": 0,
        "question_count": 0,
    }


def start_new_interview(initial_evidence: list[dict], language: str = "en") -> dict[str, Any]:
    state = _default_state()
    state["evidence"] = list(initial_evidence)
    state["initial_symptoms"] = [e["id"] for e in initial_evidence]
    state["language"] = language
    logger.info("start_new_interview: %d initial evidence items", len(initial_evidence))
    return state


def continue_interview(state: dict[str, Any], new_evidence: list[dict]) -> dict[str, Any]:
    updated = dict(state)
    updated.setdefault("evidence", [])
    updated.setdefault("initial_symptoms", [])
    updated.setdefault("current_question", {})
    updated.setdefault("asked_question_ids", [])
    updated.setdefault("interview_complete", False)
    updated.setdefault("conditions", [])
    updated.setdefault("triage", None)
    updated.setdefault("language", "en")
    updated.setdefault("question_count", 0)

    # Upsert evidence: answers always overwrite prior entry for the same symptom ID
    evidence_map: dict[str, dict] = {e["id"]: e for e in updated["evidence"]}
    for ev in new_evidence:
        eid = ev["id"]
        if eid in evidence_map and evidence_map[eid]["choice_id"] != ev["choice_id"]:
            logger.info("evidence upsert: %s %s -> %s", eid,
                        evidence_map[eid]["choice_id"], ev["choice_id"])
        evidence_map[eid] = ev

    updated["evidence"] = list(evidence_map.values())
    updated["turn_count"] = updated.get("turn_count", 0) + 1

    if len(updated["evidence"]) > MAX_EVIDENCE_ITEMS:
        updated["evidence"] = updated["evidence"][-MAX_EVIDENCE_ITEMS:]

    logger.info("continue_interview: evidence=%d turn=%d questions=%d",
                len(updated["evidence"]), updated["turn_count"], updated["question_count"])
    return updated


def record_question_asked(state: dict[str, Any], question: dict) -> dict[str, Any]:
    """Increment question counter and record asked item IDs."""
    updated = dict(state)
    updated.setdefault("asked_question_ids", [])
    updated.setdefault("question_count", 0)
    updated["question_count"] = updated["question_count"] + 1
    for item in question.get("items", []):
        iid = item.get("id")
        if iid and iid not in updated["asked_question_ids"]:
            updated["asked_question_ids"].append(iid)
    logger.info("question_count now %d/%d", updated["question_count"], MAX_QUESTIONS)
    return updated


def should_force_stop(state: dict[str, Any]) -> bool:
    """Return True when we must stop asking questions and run triage."""
    qcount = state.get("question_count", 0)
    if qcount >= MAX_QUESTIONS:
        logger.info("force stop: question_count=%d >= MAX_QUESTIONS=%d", qcount, MAX_QUESTIONS)
        return True
    return False


def is_repeated_question(state: dict[str, Any], question: dict) -> bool:
    """Return True if all items in the question have already been asked."""
    asked = set(state.get("asked_question_ids", []))
    item_ids = {item.get("id") for item in question.get("items", []) if item.get("id")}
    if not item_ids:
        return False
    repeated = item_ids.issubset(asked)
    if repeated:
        logger.warning("repeated question detected: %s already in %s", item_ids, asked)
    return repeated


def detect_context_switch(
    state: dict[str, Any],
    new_evidence: list[dict],
    threshold: float = CONTEXT_SWITCH_THRESHOLD,
) -> bool:
    initial_symptoms = set(state.get("initial_symptoms", []))
    if not initial_symptoms:
        return False
    new_symptom_ids = {e["id"] for e in new_evidence}
    if not new_symptom_ids:
        return False
    overlap = initial_symptoms & new_symptom_ids
    overlap_ratio = len(overlap) / len(initial_symptoms)
    result = overlap_ratio < threshold
    if result:
        logger.info("context switch: overlap=%.2f < %.2f", overlap_ratio, threshold)
    return result


def complete_interview(state: dict[str, Any], conditions: list[dict], triage: dict | None) -> dict[str, Any]:
    updated = dict(state)
    updated["interview_complete"] = True
    updated["conditions"] = conditions
    updated["triage"] = triage
    updated["current_question"] = {}
    logger.info("interview complete: %d conditions, triage=%s",
                len(conditions), triage.get("triage_level") if triage else None)
    return updated


def set_current_question(state: dict[str, Any], question: dict) -> dict[str, Any]:
    updated = dict(state)
    updated["current_question"] = question
    return updated