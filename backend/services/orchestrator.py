"""
Orchestrator — dual-module architecture.
Fixes:
- triage undefined: persist triage/conditions into interview_state so they survive post-interview turns
- lost context: inject diagnosed conditions + conversation summary into health query context
- search context loss: pass full conversation history to _extract_search_query
- source citations: web results auto-attached to health answers
"""
import logging
from typing import Any
from services.translation_service import detect_language, translate_to_english, translate_from_english
from services.conversation_handler import (
    handle_chitchat,
    handle_health_query,
    handle_search_request,
    handle_off_topic,
    handle_emergency,
    build_symptom_check_prompt,
)
from agents.interview_agent import interview_graph

logger = logging.getLogger(__name__)


def _build_plain_reply(blocks: list[dict]) -> str:
    parts = []
    for b in blocks:
        t = b.get("type")
        if t in ("text", "question", "symptom_check_prompt"):
            parts.append(b.get("content", ""))
        elif t == "summary":
            parts.append(b.get("content", ""))
        elif t == "tool_result":
            results = b.get("results", [])
            if results:
                parts.append(f"[{b.get('tool','')} results for '{b.get('query','')}']")
                for r in results[:2]:
                    parts.append(f"  • {r.get('title','')} — {r.get('url','')}")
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
    started = bool(interview_state.get("initial_symptoms"))
    completed = interview_state.get("interview_complete", False)
    return started and not completed


def _build_medical_context(interview_state: dict) -> str:
    """
    Build a context string from completed interview results.
    Injected into conversation module prompts so the LLM knows what was diagnosed.
    """
    parts = []
    conditions = interview_state.get("conditions", [])
    triage = interview_state.get("triage", {}) or {}
    if conditions:
        names = [c.get("common_name") or c.get("name", "") for c in conditions[:3]]
        parts.append(f"Previously assessed conditions: {', '.join(names)}.")
    if triage.get("triage_level"):
        parts.append(f"Triage level: {triage.get('label', triage.get('triage_level'))}.")
    return " ".join(parts)


def run_chat(
    message: str,
    interview_state: dict[str, Any],
    age: int,
    sex: str,
    language: str,
) -> dict[str, Any]:

    # ── Language ───────────────────────────────────────────────────────────────
    effective_lang = _resolve_language(message, interview_state, language)
    english_message = translate_to_english(message, effective_lang)

    interview_active = _is_interview_active(interview_state)
    post_interview = interview_state.get("interview_complete", False)
    history = _get_history(interview_state)
    medical_context = _build_medical_context(interview_state)

    # ── Run agent (always — for intent classification) ─────────────────────────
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

    # ── Triage/conditions: prefer from agent result, fall back to state ────────
    # This fixes "triage: undefined" — when post-interview turns come in, the agent
    # returns empty conditions/triage, but the data lives in interview_state already.
    conditions: list = agent_result.get("conditions") or interview_state.get("conditions", [])
    triage: dict | None = agent_result.get("triage") or interview_state.get("triage")

    # When interview just completed, persist results into state for future turns
    if interview_just_completed:
        updated_interview_state["conditions"] = agent_result.get("conditions", [])
        updated_interview_state["triage"] = agent_result.get("triage")

    # ── Conversation module ────────────────────────────────────────────────────
    conv_blocks: list[dict] = []

    if intent == "EMERGENCY":
        conv_blocks = handle_emergency()
        agent_blocks = []

    elif post_interview:
        agent_blocks = []  # never re-show Infermedica blocks post-interview

        if intent == "CHITCHAT":
            conv_blocks = handle_chitchat(english_message, history)
        elif intent == "OFF_TOPIC":
            conv_blocks = handle_off_topic(english_message)
        elif intent == "SEARCH_REQUEST":
            # Pass history so the query extractor knows "this" refers to what was discussed
            conv_blocks = handle_search_request(english_message, history, medical_context)
        else:
            # HEALTH_QUERY / REPORT_SYMPTOM / ANSWER_QUESTION post-interview
            # Inject diagnosed conditions as context so the LLM gives relevant answers
            conv_blocks = handle_health_query(english_message, history, medical_context)
            conv_blocks.append({
                "type": "symptom_check_prompt",
                "content": "Would you like to start a new symptom assessment?",
            })

    else:
        if intent == "CHITCHAT":
            conv_blocks = handle_chitchat(english_message, history)
        elif intent == "OFF_TOPIC":
            conv_blocks = handle_off_topic(english_message)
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

    # ── Merge ──────────────────────────────────────────────────────────────────
    all_blocks = conv_blocks + agent_blocks

    # ── Translate ──────────────────────────────────────────────────────────────
    if effective_lang != "en":
        translated = []
        for block in all_blocks:
            b = dict(block)
            if b.get("type") in ("text", "question", "symptom_check_prompt", "summary"):
                b["content"] = translate_from_english(b.get("content", ""), effective_lang)
            translated.append(b)
        all_blocks = translated

    plain_reply = _build_plain_reply(all_blocks)

    # ── Persist history ────────────────────────────────────────────────────────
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