"""
Conversation handler — general chat module (non-Infermedica).
Warm, empathetic, India-aware responses.
"""
import logging
from typing import Any
from utils.groq_client import chat_completion
from services.tools_service import web_search, youtube_search, summarise_condition

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are MediGuide, a warm, friendly, and knowledgeable medical assistant chatbot designed for Indian users.

Personality:
- Caring and empathetic — like a trusted family doctor
- Clear and simple language — avoid jargon
- Reassuring but honest — don't downplay serious symptoms
- Culturally aware — mention Indian hospitals, government health schemes, or local context where relevant

Rules:
- 2-4 sentences for general answers — concise but warm
- Never diagnose conditions or prescribe specific medicines
- Always recommend consulting a qualified doctor for personal health concerns
- Respond in English only
- Plain prose — no bullet points, no markdown headers
- Reference Indian healthcare context when appropriate (AIIMS, Apollo, Fortis, government hospitals, Ayushman Bharat, etc.)
"""


def _extract_search_query(message: str) -> str:
    prompt = [
        {"role": "system", "content": "Extract the core medical topic from this message as a short search query (3-6 words, no punctuation). Return ONLY the query."},
        {"role": "user", "content": message},
    ]
    result = chat_completion(prompt, temperature=0.0, max_tokens=20).strip().strip('"').strip("'")
    return result if result else message[:50]


def handle_chitchat(message: str, history: list[dict]) -> list[dict]:
    msgs = [{"role": "system", "content": SYSTEM_PROMPT}]
    for h in history[-6:]:
        msgs.append({"role": h["role"], "content": h["content"]})
    msgs.append({"role": "user", "content": message})
    reply = chat_completion(msgs, temperature=0.5, max_tokens=120)
    return [{"type": "text", "content": reply}]


def handle_health_query(message: str, history: list[dict]) -> list[dict]:
    """Answer health query with LLM + auto web results."""
    msgs = [{"role": "system", "content": SYSTEM_PROMPT}]
    for h in history[-8:]:
        msgs.append({"role": h["role"], "content": h["content"]})
    msgs.append({"role": "user", "content": message})

    answer = chat_completion(msgs, temperature=0.3, max_tokens=200)
    blocks: list[dict] = [{"type": "text", "content": answer}]

    query = _extract_search_query(message)
    if query:
        web_results = web_search(query, max_results=3)
        if web_results:
            blocks.append({
                "type": "tool_result",
                "tool": "web_search",
                "query": query,
                "results": web_results,
            })

    return blocks


def handle_search_request(message: str, history: list[dict]) -> list[dict]:
    query = _extract_search_query(message)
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
            blocks.append({"type": "text", "content": f"I couldn't find videos for '{query}' right now. Try searching directly on YouTube."})

    if serve_web:
        web = web_search(query, max_results=4)
        if web:
            blocks.append({"type": "tool_result", "tool": "web_search", "query": query, "results": web})
        else:
            blocks.append({"type": "text", "content": f"I couldn't find articles for '{query}' right now. Try Google or Practo for more information."})

    if not blocks:
        blocks.append({"type": "text", "content": "I wasn't able to find results right now. Could you try rephrasing your search?"})

    return blocks


def handle_off_topic(message: str) -> list[dict]:
    return [{"type": "text", "content": "I'm MediGuide, your health assistant! I'm best at helping with symptoms, health questions, and finding medical information. What health concern can I help you with today?"}]


def handle_emergency() -> list[dict]:
    return [{"type": "text", "content": "⚠️ This sounds like it could be a medical emergency. Please call 112 (India's emergency number) or go to the nearest hospital emergency room immediately. Don't wait — your safety comes first."}]


def build_symptom_check_prompt(health_query: str) -> dict:
    return {
        "type": "symptom_check_prompt",
        "content": "Are you experiencing these symptoms yourself? I can run a personalised symptom check for you — just say 'yes, check my symptoms' to get started.",
    }


def summarise_conditions_for_user(conditions: list[dict]) -> list[dict]:
    """Plain-English summary blocks for top conditions after interview completion."""
    blocks = []
    for c in conditions[:2]:
        name = c.get("common_name") or c.get("name", "")
        if not name:
            continue
        summary = summarise_condition(name)
        blocks.append({
            "type": "summary",
            "content": summary,
            "conditions": [c],
            "triage_level": None,
            "urgency": None,
            "action": None,
            "label": None,
        })
    return blocks