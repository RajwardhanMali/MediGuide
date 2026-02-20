"""
Conversation handler — general chat, health queries, search, chitchat.

Changes:
- handle_chitchat: web search for factual/general knowledge questions, not just medical ones
- handle_health_query: proactively suggests YouTube videos when topic is visual/educational
- handle_triage_complete: auto-attaches YouTube videos after symptom assessment finishes
- _should_suggest_video: decides autonomously whether to add a YouTube suggestion
- Full translation coverage: tool_result blocks now fully translated (titles + descriptions)
"""
import logging
from typing import Any
from utils.groq_client import chat_completion
from services.tools_service import web_search, youtube_search

logger = logging.getLogger(__name__)

BASE_SYSTEM = """You are MediGuide, a warm and knowledgeable health assistant.

Personality:
- Caring and conversational — like a trusted friend who happens to know medicine
- Plain language, no jargon
- Reassuring but honest
- For Indian users: reference AIIMS, Apollo, Fortis, Ayushman Bharat when relevant

Rules:
- 2-4 sentences max, concise and warm
- Never diagnose or prescribe specific medicines
- Always recommend consulting a qualified doctor for medical matters
- Respond in English only (translation handled separately)
- No bullet points — plain prose only
"""

CHITCHAT_SYSTEM = """You are MediGuide, a friendly and knowledgeable assistant.
You can talk about anything — health, general knowledge, science, lifestyle, current events.
Be warm, conversational, and helpful. 2-4 sentences. No bullet points.
If you don't know something factual, say so honestly.
Respond in English only."""


def _system_with_context(medical_context: str) -> str:
    if not medical_context:
        return BASE_SYSTEM
    return (
        BASE_SYSTEM
        + f"\n\nSESSION CONTEXT:\n{medical_context}\n"
        + "Use this context when the user references 'this', 'it', 'the condition', 'the disease'."
    )


def _extract_search_query(message: str, history: list[dict], medical_context: str = "") -> str:
    context_lines = []
    if medical_context:
        context_lines.append(f"Medical context: {medical_context}")
    for h in (history[-8:] if len(history) > 8 else history):
        role = "User" if h["role"] == "user" else "Bot"
        context_lines.append(f"{role}: {h['content'][:120]}")
    context_str = "\n".join(context_lines) or "No prior context."

    prompt = [
        {
            "role": "system",
            "content": (
                "Extract a precise search query (3-7 words) from the user's message and conversation context. "
                "If the user says 'this', 'it', 'the disease', resolve to the actual topic from context. "
                "Return ONLY the query — no punctuation, no explanation."
            ),
        },
        {"role": "user", "content": f"Context:\n{context_str}\n\nUser: {message}"},
    ]
    result = chat_completion(prompt, temperature=0.0, max_tokens=25).strip().strip('"').strip("'")
    logger.info("search query: '%s' -> '%s'", message[:60], result)
    return result if result else message[:50]


def _should_suggest_video(message: str, answer: str) -> bool:
    """
    Autonomously decide if a YouTube video would add value.
    Uses LLM to judge — returns True if yes.
    Topics that benefit: exercises, procedures, how-to, visual anatomy,
    condition explanations, yoga/diet, first aid.
    """
    prompt = [
        {
            "role": "system",
            "content": (
                "You decide if a YouTube video would genuinely help the user understand the topic better. "
                "Say YES if the topic involves: physical exercises, yoga, diet/nutrition, first aid, "
                "how a medical procedure works, visual anatomy, 'how to' health tasks, "
                "understanding a diagnosis, or any topic better shown than explained. "
                "Say NO for simple yes/no facts, short answers, emergency advice, or basic greetings. "
                "Reply with ONLY 'YES' or 'NO'."
            ),
        },
        {"role": "user", "content": f"User asked: {message}\nBot answered: {answer[:200]}"},
    ]
    result = chat_completion(prompt, temperature=0.0, max_tokens=5).strip().upper()
    return result == "YES"


def _is_factual_question(message: str) -> bool:
    """Decide if the chitchat message needs a web search to answer accurately."""
    prompt = [
        {
            "role": "system",
            "content": (
                "Does this message require up-to-date facts, statistics, news, or specific "
                "factual information that an AI might not reliably know? "
                "YES for: news, current events, specific statistics, recent developments, "
                "prices, schedules, specific product/place info, anything time-sensitive. "
                "NO for: general knowledge, opinions, simple conversation, greetings, 'how are you'. "
                "Reply with ONLY 'YES' or 'NO'."
            ),
        },
        {"role": "user", "content": message},
    ]
    result = chat_completion(prompt, temperature=0.0, max_tokens=5).strip().upper()
    return result == "YES"


def handle_chitchat(message: str, history: list[dict], medical_context: str = "") -> list[dict]:
    """
    Handles greetings, small talk, and general knowledge questions.
    Does web search for factual questions. Proactively suggests videos when relevant.
    """
    blocks: list[dict] = []

    # Build LLM reply with full context
    msgs = [{"role": "system", "content": CHITCHAT_SYSTEM}]
    if medical_context:
        msgs[0]["content"] += f"\n\nSession health context: {medical_context}"
    for h in history[-6:]:
        msgs.append({"role": h["role"], "content": h["content"]})
    msgs.append({"role": "user", "content": message})
    reply = chat_completion(msgs, temperature=0.5, max_tokens=150)
    blocks.append({"type": "text", "content": reply})

    # Web search for factual questions
    if _is_factual_question(message):
        query = _extract_search_query(message, history, medical_context)
        results = web_search(query, max_results=3)
        if results:
            blocks.append({
                "type": "tool_result",
                "tool": "web_search",
                "query": query,
                "results": results,
                "is_citation": True,
            })

    # Proactive YouTube suggestion
    if _should_suggest_video(message, reply):
        query = _extract_search_query(message, history, medical_context)
        yt = youtube_search(query, max_results=2)
        if yt:
            blocks.append({
                "type": "tool_result",
                "tool": "youtube",
                "query": query,
                "results": yt,
                "suggested": True,  # flag: bot suggested this, user didn't ask
                "suggestion_note": "Here are some videos that might help:",
            })

    return blocks


def handle_health_query(message: str, history: list[dict], medical_context: str = "") -> list[dict]:
    """
    Answers health/medical information questions.
    Always attaches web citations.
    Proactively suggests YouTube videos when topic benefits from visual learning.
    """
    msgs = [{"role": "system", "content": _system_with_context(medical_context)}]
    for h in history[-8:]:
        msgs.append({"role": h["role"], "content": h["content"]})
    msgs.append({"role": "user", "content": message})
    answer = chat_completion(msgs, temperature=0.3, max_tokens=220)
    blocks: list[dict] = [{"type": "text", "content": answer}]

    query = _extract_search_query(message, history, medical_context)

    # Always attach web sources for health queries
    web_results = web_search(query, max_results=3)
    if web_results:
        blocks.append({
            "type": "tool_result",
            "tool": "web_search",
            "query": query,
            "results": web_results,
            "is_citation": True,
        })

    # Proactive YouTube suggestion
    if _should_suggest_video(message, answer):
        yt = youtube_search(query, max_results=2)
        if yt:
            blocks.append({
                "type": "tool_result",
                "tool": "youtube",
                "query": query,
                "results": yt,
                "suggested": True,
                "suggestion_note": "These videos might help you understand this better:",
            })

    return blocks


def handle_triage_complete(conditions: list[dict], triage: dict | None, language: str = "en") -> list[dict]:
    """
    Called right after triage completes. Proactively suggests YouTube videos
    for the top diagnosed condition so the user can learn more.
    """
    if not conditions:
        return []

    top_condition = conditions[0].get("common_name") or conditions[0].get("name", "")
    if not top_condition:
        return []

    query = f"{top_condition} explained symptoms treatment"
    yt = youtube_search(query, max_results=2)
    if not yt:
        return []

    return [{
        "type": "tool_result",
        "tool": "youtube",
        "query": query,
        "results": yt,
        "suggested": True,
        "suggestion_note": f"Here are some videos about {top_condition} that you might find useful:",
    }]


def handle_search_request(message: str, history: list[dict], medical_context: str = "") -> list[dict]:
    """Handles explicit search/video requests."""
    query = _extract_search_query(message, history, medical_context)
    blocks: list[dict] = []
    msg_lower = message.lower()

    wants_video = any(w in msg_lower for w in ["video", "youtube", "watch", "show", "visual", "explain", "see"])
    wants_web = any(w in msg_lower for w in ["article", "website", "read", "search", "find", "link", "source", "info"])

    serve_video = wants_video or not wants_web
    serve_web = wants_web or not wants_video

    if serve_video:
        yt = youtube_search(query, max_results=3)
        if yt:
            blocks.append({"type": "tool_result", "tool": "youtube", "query": query, "results": yt})
        else:
            blocks.append({"type": "text", "content": f"I couldn't find YouTube videos for '{query}' right now."})

    if serve_web:
        web = web_search(query, max_results=4)
        if web:
            blocks.append({"type": "tool_result", "tool": "web_search", "query": query, "results": web})
        else:
            blocks.append({"type": "text", "content": f"I couldn't find articles for '{query}' right now."})

    if not blocks:
        blocks.append({"type": "text", "content": "I wasn't able to find results right now. Could you rephrase your search?"})

    return blocks


def handle_off_topic(message: str, medical_context: str = "") -> list[dict]:
    """
    For truly off-topic messages, still try to be helpful with a web search.
    """
    msgs = [
        {"role": "system", "content": CHITCHAT_SYSTEM},
        {"role": "user", "content": message},
    ]
    reply = chat_completion(msgs, temperature=0.4, max_tokens=120)
    blocks: list[dict] = [{"type": "text", "content": reply}]

    if _is_factual_question(message):
        results = web_search(message[:60], max_results=2)
        if results:
            blocks.append({
                "type": "tool_result",
                "tool": "web_search",
                "query": message[:60],
                "results": results,
                "is_citation": True,
            })

    return blocks


def handle_emergency() -> list[dict]:
    return [{
        "type": "text",
        "content": (
            "⚠️ This sounds like a medical emergency. "
            "Please call 112 (India's emergency number) or go to the nearest hospital immediately. "
            "Don't wait — your safety comes first."
        ),
    }]


def build_symptom_check_prompt(health_query: str) -> dict:
    return {
        "type": "symptom_check_prompt",
        "content": "Are you experiencing these symptoms yourself? I can run a personalised symptom check — just say 'yes, check my symptoms'.",
    }