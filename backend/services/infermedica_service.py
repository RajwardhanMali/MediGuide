import os
import re
import logging
import infermedica_api as infermedica
from typing import Any

logger = logging.getLogger(__name__)

_VALID_ID_RE = re.compile(r"^[sp]_\d+$")


def _get_api() -> infermedica.APIv3Connector:
    app_id = os.environ["INFERMEDICA_APP_ID"]
    app_key = os.environ["INFERMEDICA_APP_KEY"]
    return infermedica.APIv3Connector(app_id=app_id, app_key=app_key)


def _is_valid_evidence_id(eid: str) -> bool:
    return bool(_VALID_ID_RE.match(eid))


def _filter_valid_evidence(evidence: list[dict]) -> list[dict]:
    valid = [e for e in evidence if _is_valid_evidence_id(e.get("id", ""))]
    invalid = [e["id"] for e in evidence if not _is_valid_evidence_id(e.get("id", ""))]
    if invalid:
        logger.warning("Filtered out invalid evidence IDs: %s", invalid)
    return valid


def _extract_mentions(result: Any) -> list[dict]:
    """Normalize parse() result — handles both dict and object SDK responses."""
    if isinstance(result, dict):
        mentions = result.get("mentions", []) or []
    else:
        mentions = getattr(result, "mentions", []) or []

    evidence = []
    for mention in mentions:
        if isinstance(mention, dict):
            eid = mention.get("id", "")
            choice = mention.get("choice_id", "present")
        else:
            eid = getattr(mention, "id", "")
            choice = getattr(mention, "choice_id", "present")
        if _is_valid_evidence_id(eid):
            evidence.append({"id": eid, "choice_id": choice, "source": "initial"})
        else:
            logger.warning("parse() returned invalid ID '%s', skipping", eid)
    return evidence


def search_symptom(phrase: str, age: int, sex: str) -> list[dict[str, Any]]:
    api = _get_api()
    try:
        results = api.search(phrase=phrase, age=age, sex=sex, max_results=5, types=["symptom", "risk_factor"])
        if not isinstance(results, list):
            return []
        items = []
        for r in results:
            if isinstance(r, dict):
                items.append({"id": r.get("id", ""), "label": r.get("label", "")})
            else:
                items.append({"id": getattr(r, "id", ""), "label": getattr(r, "label", "")})
        return [i for i in items if _is_valid_evidence_id(i["id"])]
    except Exception as exc:
        logger.error("search_symptom failed for '%s': %s", phrase, exc)
        return []


def parse_symptoms(text: str, age: int, sex: str) -> list[dict[str, Any]]:
    """Call Infermedica /parse.
    SDK signature: parse(text, age, correct_spelling=False, concept_types=None, context=None, interview_id=None)
    Note: sex is NOT a parameter of parse() in this SDK version.
    """
    api = _get_api()
    try:
        result = api.parse(text=text, age=age)
        evidence = _extract_mentions(result)
        logger.info("parse_symptoms('%s') -> %d items", text, len(evidence))
        return evidence
    except Exception as exc:
        logger.error("parse_symptoms failed: %s", exc, exc_info=True)
        return []


def run_diagnosis(evidence: list[dict], age: int, sex: str) -> dict[str, Any]:
    api = _get_api()
    safe_evidence = _filter_valid_evidence(evidence)
    if not safe_evidence:
        logger.warning("run_diagnosis: no valid evidence")
        return {"conditions": [], "question": None, "should_stop": False}

    try:
        result = api.diagnosis(evidence=safe_evidence, sex=sex, age=age)
    except Exception as exc:
        logger.error("run_diagnosis failed: %s", exc, exc_info=True)
        return {"conditions": [], "question": None, "should_stop": False}

    if isinstance(result, dict):
        raw_conditions = result.get("conditions", [])
        raw_question = result.get("question")
        should_stop = result.get("should_stop", False)
    else:
        raw_conditions = getattr(result, "conditions", [])
        raw_question = getattr(result, "question", None)
        should_stop = getattr(result, "should_stop", False)

    conditions = []
    for c in raw_conditions:
        if isinstance(c, dict):
            conditions.append({
                "id": c.get("id"), "name": c.get("name"),
                "probability": c.get("probability", 0.0),
                "common_name": c.get("common_name", c.get("name")),
            })
        else:
            conditions.append({
                "id": getattr(c, "id", ""), "name": getattr(c, "name", ""),
                "probability": getattr(c, "probability", 0.0),
                "common_name": getattr(c, "common_name", getattr(c, "name", "")),
            })

    question = None
    if raw_question:
        if isinstance(raw_question, dict):
            question = {
                "type": raw_question.get("type", "single"),
                "text": raw_question.get("text", ""),
                "items": [
                    {"id": i.get("id"), "name": i.get("name", ""), "choices": i.get("choices", [])}
                    for i in raw_question.get("items", [])
                ],
            }
        else:
            question = {
                "type": getattr(raw_question, "type", "single"),
                "text": getattr(raw_question, "text", ""),
                "items": [
                    {
                        "id": getattr(i, "id", ""), "name": getattr(i, "name", ""),
                        "choices": [
                            {"id": getattr(ch, "id", ""), "label": getattr(ch, "label", "")}
                            for ch in getattr(i, "choices", [])
                        ],
                    }
                    for i in getattr(raw_question, "items", [])
                ],
            }

    logger.info("run_diagnosis -> %d conditions, question=%s, should_stop=%s",
                len(conditions), question is not None, should_stop)
    return {"conditions": conditions, "question": question, "should_stop": should_stop}


def run_triage(evidence: list[dict], age: int, sex: str) -> dict[str, Any]:
    api = _get_api()
    safe_evidence = _filter_valid_evidence(evidence)
    if not safe_evidence:
        logger.warning("run_triage: no valid evidence")
        return {"triage_level": "unknown", "label": "", "description": "", "serious": []}

    try:
        result = api.triage(evidence=safe_evidence, sex=sex, age=age)
    except Exception as exc:
        logger.error("run_triage failed: %s", exc, exc_info=True)
        return {"triage_level": "unknown", "label": "", "description": "", "serious": []}

    if isinstance(result, dict):
        triage_level = result.get("triage_level", "unknown")
        label = result.get("label", "")
        description = result.get("description", "")
        serious = result.get("serious", [])
    else:
        triage_level = getattr(result, "triage_level", "unknown")
        label = getattr(result, "label", "")
        description = getattr(result, "description", "")
        serious = getattr(result, "serious", [])

    logger.info("run_triage -> triage_level=%s", triage_level)
    return {
        "triage_level": triage_level, "label": label, "description": description,
        "serious": [
            {"id": s.get("id") if isinstance(s, dict) else getattr(s, "id", ""),
             "name": s.get("name") if isinstance(s, dict) else getattr(s, "name", "")}
            for s in serious
        ],
    }