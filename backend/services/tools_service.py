"""
Tools service — web and YouTube search using duckduckgo-search (free, no API keys).
India-focused results. Strict English/trusted-domain filtering.
Install: pip install duckduckgo-search
"""
import logging
from typing import Any

logger = logging.getLogger(__name__)

# Trusted English-language medical domains only — no regional/Chinese sites
TRUSTED_MEDICAL_DOMAINS = {
    "mayoclinic.org",
    "webmd.com",
    "healthline.com",
    "medlineplus.gov",
    "nih.gov",
    "cdc.gov",
    "who.int",
    "nhs.uk",
    "clevelandclinic.org",
    "hopkinsmedicine.org",
    "medicalnewstoday.com",
    "verywellhealth.com",
    "drugs.com",
    # India-specific trusted sources
    "1mg.com",
    "practo.com",
    "apollohospitals.com",
    "manipalhospitals.com",
    "narayanahealth.org",
    "fortishealthcare.com",
    "nhp.gov.in",           # National Health Portal India
    "mohfw.gov.in",         # Ministry of Health India
}

# Blocked domains — known low-quality, foreign-language, or spam medical sites
BLOCKED_DOMAINS = {
    "zhihu.com", "baidu.com", "sina.com", "weibo.com", "qq.com",
    "163.com", "sohu.com", "alibaba.com", "taobao.com",
    "pinterest.com", "reddit.com", "quora.com",
}

# India-focused YouTube health channels (used to boost relevance in prompts)
INDIA_HEALTH_CHANNELS = [
    "Dr. Vivek Joshi", "Apollo Hospitals", "Fortis Healthcare",
    "Max Hospital", "AIIMS", "Narayana Health", "Practo",
]


def _is_trusted(url: str) -> bool:
    return any(domain in url for domain in TRUSTED_MEDICAL_DOMAINS)


def _is_blocked(url: str) -> bool:
    return any(domain in url for domain in BLOCKED_DOMAINS)


def _is_english_result(result: dict) -> bool:
    """Heuristic: skip results with non-ASCII heavy titles (Chinese, Arabic, etc.)."""
    title = result.get("title", "")
    non_ascii = sum(1 for c in title if ord(c) > 127)
    return non_ascii < len(title) * 0.3  # allow up to 30% non-ASCII (accented chars)


def web_search(query: str, max_results: int = 4) -> list[dict[str, Any]]:
    """
    DuckDuckGo text search, India-focused, trusted English medical sources only.
    """
    try:
        from duckduckgo_search import DDGS
        results = []

        with DDGS() as ddgs:
            # Try trusted domains first
            trusted_query = (
                f"{query} health India "
                "site:mayoclinic.org OR site:healthline.com OR site:webmd.com "
                "OR site:nih.gov OR site:practo.com OR site:1mg.com OR site:apollohospitals.com"
            )
            raw = list(ddgs.text(trusted_query, max_results=max_results + 3, region="in-en"))

            if len(raw) < 2:
                # Fallback — general English medical search, India region
                raw = list(ddgs.text(f"{query} symptoms treatment India", max_results=max_results + 3, region="in-en"))

        for r in raw:
            url = r.get("href") or r.get("url", "")
            if _is_blocked(url):
                continue
            if not _is_english_result(r):
                continue
            results.append({
                "title": r.get("title", ""),
                "url": url,
                "description": (r.get("body") or r.get("description", ""))[:200],
                "trusted": _is_trusted(url),
                "domain": _extract_domain(url),
            })

        # Trusted sources first
        results.sort(key=lambda x: not x["trusted"])
        logger.info("web_search('%s') -> %d results", query, len(results))
        return results[:max_results]

    except Exception as exc:
        logger.error("web_search failed: %s", exc, exc_info=True)
        return []


def youtube_search(query: str, max_results: int = 3) -> list[dict[str, Any]]:
    """
    YouTube search via DuckDuckGo videos — India-focused, English language.
    """
    try:
        from duckduckgo_search import DDGS
        results = []

        with DDGS() as ddgs:
            # India-focused medical YouTube query
            yt_query = f"{query} health explained english India doctor"
            raw = list(ddgs.videos(
                yt_query,
                max_results=max_results * 4,  # fetch extra to filter
                region="in-en",
            ))

        for r in raw:
            url = r.get("content") or r.get("url", "")
            if "youtube.com" not in url and "youtu.be" not in url:
                continue
            title = r.get("title", "")
            if not _is_english_result({"title": title}):
                continue
            images = r.get("images") or {}
            results.append({
                "title": title,
                "url": url,
                "description": (r.get("description") or "")[:150],
                "thumbnail": (
                    images.get("large") or
                    images.get("medium") or
                    images.get("small") or ""
                ),
                "duration": r.get("duration", ""),
                "channel": r.get("uploader", ""),
            })
            if len(results) >= max_results:
                break

        logger.info("youtube_search('%s') -> %d results", query, len(results))
        return results

    except Exception as exc:
        logger.error("youtube_search failed: %s", exc, exc_info=True)
        return []


def summarise_condition(condition_name: str, context: str = "") -> str:
    """Plain-English LLM explanation of a medical condition, India-aware."""
    from utils.groq_client import chat_completion
    prompt = [
        {
            "role": "system",
            "content": (
                "You are a medical educator explaining conditions to patients in plain English. "
                "Write 3-4 clear, warm sentences. Do not diagnose. "
                "Mention that consulting a doctor (in India you might visit a GP or specialist at a local hospital) is important. "
                "Respond in English only. No bullet points."
            ),
        },
        {
            "role": "user",
            "content": f"Explain: {condition_name}" + (f". Context: {context}" if context else ""),
        },
    ]
    from utils.groq_client import chat_completion
    return chat_completion(prompt, temperature=0.2, max_tokens=200)


def _extract_domain(url: str) -> str:
    try:
        from urllib.parse import urlparse
        return urlparse(url).netloc.replace("www.", "")
    except Exception:
        return ""