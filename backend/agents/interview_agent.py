"""
Interview agent — LangGraph state machine for the Infermedica diagnostic module.
Produces structured block lists. Hard-stops when interview_state.interview_complete is True.
"""
import logging
from typing import Any, TypedDict
from langgraph.graph import StateGraph, END

from services.intent_router import classify_intent
from services.evidence_extractor import extract_evidence, answer_to_evidence
from services.interview_manager import (
    start_new_interview,
    continue_interview,
    detect_context_switch,
    complete_interview,
    set_current_question,
    record_question_asked,
    should_force_stop,
    is_repeated_question,
)
from services.infermedica_service import run_diagnosis, run_triage
from services.question_simplifier import simplify_question
from services.response_generator import (
    generate_question_block,
    generate_completion_blocks,
    generate_no_evidence_block,
    generate_acknowledgement_block,
)

logger = logging.getLogger(__name__)


class AgentState(TypedDict):
    message: str
    age: int
    sex: str
    language: str
    interview_state: dict[str, Any]
    intent: str
    new_evidence: list[dict]
    diagnosis_result: dict[str, Any]
    triage_result: dict[str, Any] | None
    blocks: list[dict]
    interview_complete: bool
    conditions: list[dict]
    triage: dict[str, Any] | None


def intent_node(state: AgentState) -> AgentState:
    """Always classify intent — even post-interview, so orchestrator knows what to route."""
    # Post-interview: don't pass current_question, user is in free chat mode
    interview_state = state["interview_state"]
    if interview_state.get("interview_complete", False):
        current_question = None
    else:
        current_question = interview_state.get("current_question") or None
        if current_question and not current_question.get("text"):
            current_question = None

    intent = classify_intent(state["message"], current_question)
    logger.info("intent_node: '%s' -> %s (interview_complete=%s)",
                state["message"][:60], intent, interview_state.get("interview_complete", False))
    return {**state, "intent": intent}


def lifecycle_node(state: AgentState) -> AgentState:
    intent = state["intent"]
    message = state["message"]
    age = state["age"]
    sex = state["sex"]
    interview_state = state["interview_state"]
    language = state.get("language", "en")

    if intent == "EMERGENCY":
        return {**state, "new_evidence": []}

    # Non-symptom intents — skip to "skip" node
    if intent in ("OFF_TOPIC", "CHITCHAT", "HEALTH_QUERY", "SEARCH_REQUEST"):
        return {**state, "new_evidence": []}

    current_question = interview_state.get("current_question") or {}
    has_pending_question = bool(current_question.get("text"))
    is_new_interview = not interview_state.get("initial_symptoms")

    if has_pending_question:
        # Pass already_asked=True if this question ID was previously asked
        # so that 'unknown' answers get resolved to 'absent' and break loops
        asked_ids = set(interview_state.get("asked_question_ids", []))
        q_item_ids = {item.get("id") for item in current_question.get("items", []) if item.get("id")}
        already_asked = bool(q_item_ids & asked_ids)
        new_evidence = answer_to_evidence(current_question, message, age, sex, already_asked=already_asked)
        logger.info("lifecycle: answered pending question (already_asked=%s) -> %s", already_asked, new_evidence)
        updated_state = continue_interview(interview_state, new_evidence)
        return {**state, "new_evidence": new_evidence, "interview_state": updated_state}

    new_evidence = extract_evidence(message, age, sex)
    logger.info("lifecycle: extracted %d evidence items", len(new_evidence))

    if is_new_interview and new_evidence:
        new_state = start_new_interview(new_evidence, language)
        return {**state, "new_evidence": new_evidence, "interview_state": new_state}

    if not is_new_interview and new_evidence:
        if detect_context_switch(interview_state, new_evidence):
            logger.info("lifecycle: context switch — starting fresh interview")
            new_state = start_new_interview(new_evidence, language)
            return {**state, "new_evidence": new_evidence, "interview_state": new_state}

    updated_state = continue_interview(interview_state, new_evidence)
    return {**state, "new_evidence": new_evidence, "interview_state": updated_state}


def infermedica_node(state: AgentState) -> AgentState:
    intent = state["intent"]
    interview_state = state["interview_state"]
    evidence = interview_state.get("evidence", [])
    age = state["age"]
    sex = state["sex"]

    if not evidence:
        return {**state, "diagnosis_result": {}, "triage_result": None}

    if should_force_stop(interview_state):
        logger.info("infermedica_node: max questions reached — forcing triage")
        diag = run_diagnosis(evidence, age, sex)
        triage = run_triage(evidence, age, sex)
        forced = {"conditions": diag.get("conditions", []), "question": None, "should_stop": True}
        return {**state, "diagnosis_result": forced, "triage_result": triage}

    diagnosis_result = run_diagnosis(evidence, age, sex)
    triage_result = None

    question = diagnosis_result.get("question")
    if question and is_repeated_question(interview_state, question):
        logger.warning("infermedica_node: repeated question — forcing triage")
        diagnosis_result = {**diagnosis_result, "question": None, "should_stop": True}

    if diagnosis_result.get("should_stop") or not diagnosis_result.get("question"):
        triage_result = run_triage(evidence, age, sex)

    return {**state, "diagnosis_result": diagnosis_result, "triage_result": triage_result}


def question_node(state: AgentState) -> AgentState:
    diagnosis_result = state.get("diagnosis_result", {})
    question = diagnosis_result.get("question")
    interview_state = state["interview_state"]
    had_pending = bool((interview_state.get("current_question") or {}).get("text"))

    if question:
        simplified = simplify_question(question)
        q_type = question.get("type", "single")
        updated_state = set_current_question(interview_state, question)
        updated_state = record_question_asked(updated_state, question)

        blocks: list[dict] = []
        if had_pending:
            ack = generate_acknowledgement_block(state["message"])
            if ack.get("content"):
                blocks.append(ack)
        blocks.append(generate_question_block(simplified, q_type))

        return {
            **state,
            "interview_state": updated_state,
            "blocks": blocks,
            "interview_complete": False,
        }
    return state


def triage_node(state: AgentState) -> AgentState:
    diagnosis_result = state.get("diagnosis_result", {})
    triage_result = state.get("triage_result")
    should_stop = diagnosis_result.get("should_stop", False)
    has_question = bool(diagnosis_result.get("question"))

    if (should_stop or not has_question) and triage_result is not None:
        conditions = diagnosis_result.get("conditions", [])
        updated_state = complete_interview(state["interview_state"], conditions, triage_result)
        blocks = generate_completion_blocks(conditions, triage_result)
        logger.info("triage_node: interview complete, triage=%s", triage_result.get("triage_level"))
        return {
            **state,
            "interview_state": updated_state,
            "interview_complete": True,
            "conditions": conditions,
            "triage": triage_result,
            "blocks": blocks,
        }
    return state


def response_node(state: AgentState) -> AgentState:
    if state.get("blocks"):
        return state
    intent = state["intent"]
    if intent == "EMERGENCY":
        return {**state, "blocks": [{"type": "text", "content": "⚠️ This sounds like a medical emergency. Call 911 or go to the nearest emergency room immediately."}], "interview_complete": False}
    evidence = state["interview_state"].get("evidence", [])
    if not evidence:
        return {**state, "blocks": [generate_no_evidence_block()], "interview_complete": False}
    return {**state, "blocks": [], "interview_complete": False}


# ── Routing ────────────────────────────────────────────────────────────────────

def _route_after_intent(state: AgentState) -> str:
    intent = state.get("intent", "HEALTH_QUERY")
    interview_state = state.get("interview_state", {})

    # Post-interview: skip all Infermedica processing
    if interview_state.get("interview_complete", False):
        return "skip"

    if intent == "EMERGENCY":
        return "response"
    if intent in ("OFF_TOPIC", "CHITCHAT", "HEALTH_QUERY", "SEARCH_REQUEST"):
        return "skip"
    return "lifecycle"


def _route_after_infermedica(state: AgentState) -> str:
    diagnosis_result = state.get("diagnosis_result") or {}
    if not any([diagnosis_result.get("conditions"), diagnosis_result.get("question"), diagnosis_result.get("should_stop")]):
        return "response"
    if diagnosis_result.get("question"):
        return "question"
    return "triage"


def build_interview_graph() -> Any:
    workflow = StateGraph(AgentState)
    workflow.add_node("intent", intent_node)
    workflow.add_node("lifecycle", lifecycle_node)
    workflow.add_node("infermedica", infermedica_node)
    workflow.add_node("question", question_node)
    workflow.add_node("triage", triage_node)
    workflow.add_node("response", response_node)
    workflow.add_node("skip", lambda s: {**s, "blocks": [], "interview_complete": False})

    workflow.set_entry_point("intent")
    workflow.add_conditional_edges(
        "intent", _route_after_intent,
        {"response": "response", "lifecycle": "lifecycle", "skip": "skip"},
    )
    workflow.add_edge("lifecycle", "infermedica")
    workflow.add_conditional_edges(
        "infermedica", _route_after_infermedica,
        {"question": "question", "triage": "triage", "response": "response"},
    )
    workflow.add_edge("question", END)
    workflow.add_edge("triage", END)
    workflow.add_edge("response", END)
    workflow.add_edge("skip", END)

    return workflow.compile()


interview_graph = build_interview_graph()