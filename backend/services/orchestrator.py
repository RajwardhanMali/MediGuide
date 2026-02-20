import logging
from typing import Any
from services.translation_service import detect_language, translate_to_english, translate_from_english
from services.conversation_handler import (
    handle_chitchat,
    handle_health_query,
    handle_search_request,
    handle_off_topic,
    handle_emergency,
    handle_triage_complete,
    build_symptom_check_prompt,
)
from agents.interview_agent import interview_graph

logger = logging.getLogger(__name__)


def _build_plain_reply(blocks: list[dict]) -> str:
    parts = []
    for b in blocks:
        t = b.get("type")
        if t in ("text", "question", "symptom_check_prompt", "summary"):
            parts.append(b.get("content", ""))
        elif t == "tool_result":
            note = b.get("suggestion_note", "")
            if note:
                parts.append(note)
            results = b.get("results", [])
            for r in results[:2]:
                parts.append(f"  • {r.get('title', '')} — {r.get('url', '')}")
    return "\n".join(p for p in parts if p)


def _get_history(state: dict) -> list[dict]:
    return state.get("conversation_history", [])


def _append_history(state: dict, role: str, content: str) -> dict:
    updated = dict(state)
    history = list(updated.get("conversation_history", []))
    history.append({"role": role, "content": content})
    if len(history) > 40:
        history = history[-40:]
    updated["conversation_history"] = history
    return updated


def _resolve_language(message: str, interview_state: dict, requested_lang: str) -> str:
    stored = interview_state.get("language")
    if stored and interview_state.get("initial_symptoms"):
        return stored
    if len(message.strip().split()) <= 2:
        return requested_lang
    detected = detect_language(message)
    return detected if detected != "en" else requested_lang


def _is_interview_active(interview_state: dict) -> bool:
    return bool(interview_state.get("initial_symptoms")) and not interview_state.get("interview_complete", False)


def _build_medical_context(interview_state: dict) -> str:
    parts = []
    conditions = interview_state.get("conditions", [])
    triage = interview_state.get("triage", {}) or {}
    if conditions:
        names = [c.get("common_name") or c.get("name", "") for c in conditions[:3]]
        parts.append(f"Previously assessed conditions: {', '.join(names)}.")
    if triage.get("triage_level"):
        parts.append(f"Triage level: {triage.get('label', triage.get('triage_level'))}.")
    return " ".join(parts)


def _translate_blocks(blocks: list[dict], target_lang: str) -> list[dict]:
    """
    Translate ALL human-readable text in every block type.
    Fixes partial-translation bug where tool_result titles/descriptions stayed in English.
    """
    if target_lang == "en":
        return blocks

    translated = []
    for block in blocks:
        b = dict(block)
        btype = b.get("type")

        # Text-content blocks
        if btype in ("text", "question", "symptom_check_prompt"):
            b["content"] = translate_from_english(b.get("content", ""), target_lang)

        elif btype == "summary":
            b["content"] = translate_from_english(b.get("content", ""), target_lang)

        elif btype == "tool_result":
            # Translate the suggestion note if present
            if b.get("suggestion_note"):
                b["suggestion_note"] = translate_from_english(b["suggestion_note"], target_lang)

            # Translate each result's title and description
            translated_results = []
            for r in b.get("results", []):
                tr = dict(r)
                if tr.get("title"):
                    tr["title"] = translate_from_english(tr["title"], target_lang)
                if tr.get("description"):
                    tr["description"] = translate_from_english(tr["description"], target_lang)
                # channel name and URL are kept as-is (proper nouns / links)
                translated_results.append(tr)
            b["results"] = translated_results

        translated.append(b)

    return translated


def run_chat(
    message: str,
    interview_state: dict[str, Any],
    age: int,
    sex: str,
    language: str,
) -> dict[str, Any]:

    # ── Language resolution ────────────────────────────────────────────────────
    effective_lang = _resolve_language(message, interview_state, language)
    english_message = translate_to_english(message, effective_lang)

    interview_active = _is_interview_active(interview_state)
    post_interview = interview_state.get("interview_complete", False)
    history = _get_history(interview_state)
    medical_context = _build_medical_context(interview_state)

    # ── Run interview agent ────────────────────────────────────────────────────
    agent_input = {
        "message": english_message,
        "age": age,
        "sex": sex,
        "language": effective_lang,
        "interview_state": interview_state,
        "intent": "",
        "new_evidence": [],
        "diagnosis_result": {},
        "triage_result": None,
        "blocks": [],
        "interview_complete": False,
        "conditions": [],
        "triage": None,
    }

    agent_result = interview_graph.invoke(agent_input)
    intent = agent_result.get("intent", "HEALTH_QUERY")
    agent_blocks: list[dict] = agent_result.get("blocks", [])
    updated_interview_state: dict = agent_result.get("interview_state", interview_state)
    interview_just_completed: bool = agent_result.get("interview_complete", False)

    conditions: list = agent_result.get("conditions") or interview_state.get("conditions", [])
    triage: dict | None = agent_result.get("triage") or interview_state.get("triage")

    # Persist results when interview completes
    if interview_just_completed:
        updated_interview_state["conditions"] = agent_result.get("conditions", [])
        updated_interview_state["triage"] = agent_result.get("triage")

    # ── Conversation module ────────────────────────────────────────────────────
    conv_blocks: list[dict] = []

    if intent == "EMERGENCY":
        conv_blocks = handle_emergency()
        agent_blocks = []

    elif post_interview:
        agent_blocks = []
        if intent == "CHITCHAT":
            conv_blocks = handle_chitchat(english_message, history, medical_context)
        elif intent == "OFF_TOPIC":
            conv_blocks = handle_off_topic(english_message, medical_context)
        elif intent == "SEARCH_REQUEST":
            conv_blocks = handle_search_request(english_message, history, medical_context)
        else:
            conv_blocks = handle_health_query(english_message, history, medical_context)
            conv_blocks.append({
                "type": "symptom_check_prompt",
                "content": "Would you like to start a new symptom assessment?",
            })

    else:
        if intent == "CHITCHAT":
            conv_blocks = handle_chitchat(english_message, history, medical_context)
        elif intent == "OFF_TOPIC":
            conv_blocks = handle_off_topic(english_message, medical_context)
        elif intent == "HEALTH_QUERY":
            conv_blocks = handle_health_query(english_message, history, medical_context)
            if not interview_active:
                conv_blocks.append(build_symptom_check_prompt(english_message))
        elif intent == "SEARCH_REQUEST":
            conv_blocks = handle_search_request(english_message, history, medical_context)
        elif intent in ("REPORT_SYMPTOM", "ANSWER_QUESTION"):
            if not interview_active and agent_blocks:
                conv_blocks = [{
                    "type": "text",
                    "content": "I'll help you assess those symptoms. Let me ask you a few questions.",
                }]

    # ── Auto-attach YouTube videos when triage just completed ─────────────────
    if interview_just_completed:
        yt_blocks = handle_triage_complete(conditions, triage, effective_lang)
        agent_blocks = agent_blocks + yt_blocks

    # ── Merge all blocks ───────────────────────────────────────────────────────
    all_blocks = conv_blocks + agent_blocks

    # ── Translate every block fully ───────────────────────────────────────────
    all_blocks = _translate_blocks(all_blocks, effective_lang)

    plain_reply = _build_plain_reply(all_blocks)

    # ── Persist conversation history ───────────────────────────────────────────
    updated_interview_state = _append_history(updated_interview_state, "user", english_message)
    updated_interview_state = _append_history(updated_interview_state, "assistant", plain_reply)

    return {
        "blocks": all_blocks,
        "reply": plain_reply,
        "updated_interview_state": updated_interview_state,
        "interview_complete": interview_just_completed,
        "conditions": conditions,
        "triage": triage,
    }