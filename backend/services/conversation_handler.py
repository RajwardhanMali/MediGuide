"""
Conversation handler — general chat module.
Fixes:
- medical_context injected into all LLM calls so the bot remembers the diagnosis
- _extract_search_query now uses conversation history to resolve "this", "it", "the disease"
- web results auto-attached as source citations on health answers
- India-aware, warm tone
"""
import logging
from typing import Any
from utils.groq_client import chat_completion
from services.tools_service import web_search, youtube_search, summarise_condition

logger = logging.getLogger(__name__)

BASE_SYSTEM = """You are MediGuide, a warm and knowledgeable medical assistant for Indian users.

Personality:
- Caring and empathetic — like a trusted family doctor
- Plain English, no jargon
- Reassuring but honest
- Reference Indian hospitals/schemes when relevant (AIIMS, Apollo, Fortis, Ayushman Bharat)

Rules:
- 2-4 sentences, concise and warm
- Never diagnose or prescribe specific medicines
- Always recommend consulting a qualified doctor
- Respond in English only
- No bullet points or headers — plain prose
"""


def _system_with_context(medical_context: str) -> str:
    """Append diagnosed condition context to the system prompt."""
    if not medical_context:
        return BASE_SYSTEM
    return (
        BASE_SYSTEM
        + f"\n\nIMPORTANT CONTEXT FROM THIS SESSION:\n{medical_context}\n"
        + "Use this context to give relevant, specific answers. "
        + "When the user says 'this', 'it', 'the condition', 'the disease', they are referring to the above."
    )


def _extract_search_query(message: str, history: list[dict], medical_context: str) -> str:
    """
    Extract a concrete search query, using conversation history and medical context
    to resolve vague references like 'this', 'it', 'the disease', 'tell me more'.
    """
    # Build a context summary for the LLM
    context_lines = []
    if medical_context:
        context_lines.append(f"Medical context: {medical_context}")
    # Last 4 exchanges to resolve pronouns
    recent = history[-8:] if len(history) > 8 else history
    for h in recent:
        role = "User" if h["role"] == "user" else "Bot"
        context_lines.append(f"{role}: {h['content'][:120]}")

    context_str = "\n".join(context_lines) if context_lines else "No prior context."

    prompt = [
        {
            "role": "system",
            "content": (
                "You are a search query extractor for a medical chatbot. "
                "Given the conversation context and the user's latest message, "
                "extract a specific medical search query (3-7 words). "
                "If the user says 'this', 'it', 'the disease', 'tell me more', resolve it "
                "to the actual condition from context. "
                "Return ONLY the search query, no punctuation, no explanation."
            ),
        },
        {
            "role": "user",
            "content": f"Context:\n{context_str}\n\nUser's message: {message}",
        },
    ]
    result = chat_completion(prompt, temperature=0.0, max_tokens=25).strip().strip('"').strip("'")
    logger.info("_extract_search_query: '%s' -> '%s'", message[:60], result)
    return result if result else message[:50]


def handle_chitchat(message: str, history: list[dict], medical_context: str = "") -> list[dict]:
    msgs = [{"role": "system", "content": _system_with_context(medical_context)}]
    for h in history[-6:]:
        msgs.append({"role": h["role"], "content": h["content"]})
    msgs.append({"role": "user", "content": message})
    reply = chat_completion(msgs, temperature=0.5, max_tokens=120)
    return [{"type": "text", "content": reply}]


def handle_health_query(message: str, history: list[dict], medical_context: str = "") -> list[dict]:
    """
    Answer health query with LLM using full context.
    Always attach web search results as source citations.
    """
    msgs = [{"role": "system", "content": _system_with_context(medical_context)}]
    for h in history[-8:]:
        msgs.append({"role": h["role"], "content": h["content"]})
    msgs.append({"role": "user", "content": message})

    answer = chat_completion(msgs, temperature=0.3, max_tokens=220)
    blocks: list[dict] = [{"type": "text", "content": answer}]

    # Extract context-aware search query for source citations
    query = _extract_search_query(message, history, medical_context)
    if query:
        web_results = web_search(query, max_results=3)
        if web_results:
            blocks.append({
                "type": "tool_result",
                "tool": "web_search",
                "query": query,
                "results": web_results,
                # Flag as citations — frontend can label these as "Sources"
                "is_citation": True,
            })

    return blocks


def handle_search_request(message: str, history: list[dict], medical_context: str = "") -> list[dict]:
    """Handle explicit video/article search with context-aware query."""
    query = _extract_search_query(message, history, medical_context)
    blocks: list[dict] = []
    msg_lower = message.lower()

    wants_video = any(w in msg_lower for w in ["video", "youtube", "watch", "show", "visual", "explain"])
    wants_web = any(w in msg_lower for w in ["article", "website", "read", "search", "find", "link", "source", "info"])

    serve_video = wants_video or not wants_web
    serve_web = wants_web or not wants_video

    if serve_video:
        yt = youtube_search(query, max_results=3)
        if yt:
            blocks.append({"type": "tool_result", "tool": "youtube", "query": query, "results": yt})
        else:
            blocks.append({"type": "text", "content": f"I couldn't find YouTube videos for '{query}' right now. Try searching directly on YouTube."})

    if serve_web:
        web = web_search(query, max_results=4)
        if web:
            blocks.append({"type": "tool_result", "tool": "web_search", "query": query, "results": web})
        else:
            blocks.append({"type": "text", "content": f"I couldn't find articles for '{query}' right now. Try Practo or Google for more information."})

    if not blocks:
        blocks.append({"type": "text", "content": "I wasn't able to find results right now. Could you rephrase your search?"})

    return blocks


def handle_off_topic(message: str, medical_context: str = "") -> list[dict]:
    return [{"type": "text", "content": "I'm MediGuide, your health assistant! I'm best at helping with symptoms, health questions, and finding medical information. What health concern can I help you with today?"}]


def handle_emergency() -> list[dict]:
    return [{"type": "text", "content": "⚠️ This sounds like a medical emergency. Please call 112 (India's emergency number) or go to the nearest hospital emergency room immediately. Don't wait — your safety comes first."}]


def build_symptom_check_prompt(health_query: str) -> dict:
    return {
        "type": "symptom_check_prompt",
        "content": "Are you experiencing these symptoms yourself? I can run a personalised symptom check for you — just say 'yes, check my symptoms' to get started.",
    }