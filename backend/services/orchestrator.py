"""
Orchestrator — dual-module architecture:
  Module A: Infermedica interview (LangGraph agent)
  Module B: General conversation handler

Key rules:
- If interview_state.interview_complete is True, skip Infermedica entirely
- Language is locked after turn 1 using interview_state.language
- Both modules can produce blocks in the same response
- Conversation history is stored in interview_state.conversation_history (capped at 40 msgs)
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
    summarise_conditions_for_user,
)
from agents.interview_agent import interview_graph

logger = logging.getLogger(__name__)

CONV_ONLY_INTENTS = {"CHITCHAT", "OFF_TOPIC", "HEALTH_QUERY", "SEARCH_REQUEST"}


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
    """Return the effective language, locking it on the first real turn."""
    # If already locked in state, always use that
    stored = interview_state.get("language")
    if stored and interview_state.get("initial_symptoms"):
        return stored
    # First turn — detect only for longer messages
    if len(message.strip().split()) <= 2:
        return requested_lang
    detected = detect_language(message)
    return detected if detected != "en" else requested_lang


def _is_interview_active(interview_state: dict) -> bool:
    """True only if an interview has started AND is not yet complete."""
    started = bool(interview_state.get("initial_symptoms"))
    completed = interview_state.get("interview_complete", False)
    return started and not completed


def run_chat(
    message: str,
    interview_state: dict[str, Any],
    age: int,
    sex: str,
    language: str,
) -> dict[str, Any]:

    # ── Language ───────────────────────────────────────────────────────────────
    effective_lang = _resolve_language(message, interview_state, language)
    if not interview_state.get("initial_symptoms"):
        logger.info("Language locked to: %s", effective_lang)
    else:
        logger.info("Continuing in language: %s", effective_lang)

    english_message = translate_to_english(message, effective_lang)

    # ── Determine mode ─────────────────────────────────────────────────────────
    interview_active = _is_interview_active(interview_state)
    history = _get_history(interview_state)

    # ── Run intent classification (always needed) ──────────────────────────────
    # We run the agent regardless, but guard it from re-running Infermedica post-completion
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
    conditions: list = agent_result.get("conditions", [])
    triage: dict | None = agent_result.get("triage")

    # ── Conversation module ────────────────────────────────────────────────────
    conv_blocks: list[dict] = []

    # Post-interview: treat ALL intents as conversation (Infermedica is done)
    post_interview = interview_state.get("interview_complete", False)

    if intent == "EMERGENCY":
        conv_blocks = handle_emergency()
        agent_blocks = []  # emergency overrides everything

    elif post_interview:
        # Interview already complete — route everything to conversation module
        if intent == "CHITCHAT":
            conv_blocks = handle_chitchat(english_message, history)
        elif intent == "OFF_TOPIC":
            conv_blocks = handle_off_topic(english_message)
        elif intent == "SEARCH_REQUEST":
            conv_blocks = handle_search_request(english_message, history)
        else:
            # HEALTH_QUERY, REPORT_SYMPTOM, ANSWER_QUESTION — all become health queries post-interview
            conv_blocks = handle_health_query(english_message, history)
            conv_blocks.append({
                "type": "symptom_check_prompt",
                "content": "Would you like to start a new symptom assessment?",
            })
        # Never show Infermedica blocks after completion
        agent_blocks = []

    else:
        # Interview active or not started yet
        if intent == "CHITCHAT":
            conv_blocks = handle_chitchat(english_message, history)

        elif intent == "OFF_TOPIC":
            conv_blocks = handle_off_topic(english_message)

        elif intent == "HEALTH_QUERY":
            conv_blocks = handle_health_query(english_message, history)
            if not interview_active:
                conv_blocks.append(build_symptom_check_prompt(english_message))

        elif intent == "SEARCH_REQUEST":
            conv_blocks = handle_search_request(english_message, history)

        elif intent in ("REPORT_SYMPTOM", "ANSWER_QUESTION"):
            # Infermedica module handles this — agent_blocks already set
            # Add a brief conversational acknowledgement if interview just started
            if not interview_active and agent_blocks:
                conv_blocks = [{
                    "type": "text",
                    "content": "I'll help you assess those symptoms. Let me ask you a few questions.",
                }]

    # ── Merge: conv first, then Infermedica ────────────────────────────────────
    all_blocks = conv_blocks + agent_blocks

    # NOTE: The summary block from generate_completion_blocks is self-contained.
    # Do NOT add extra condition summary blocks — one unified card is cleaner.

    # ── Translate non-English responses ───────────────────────────────────────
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