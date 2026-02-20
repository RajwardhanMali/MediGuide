import os
from dotenv import load_dotenv

# groq is an optional dependency; some environments (test/CI) may not install it.
# import inside a try/except so the module can still be imported for CLI or unit tests.
try:
    from groq import Groq
except ImportError:  # pragma: no cover - dependency may be missing
    Groq = None

load_dotenv()
_client: "Groq | None" = None


def get_groq_client() -> Groq:
    global _client
    if _client is None:
        _client = Groq(api_key=os.environ["GROQ_API_KEY"])
    return _client


def chat_completion(
    messages: list[dict],
    model: str = "llama-3.3-70b-versatile",
    temperature: float = 0.2,
    max_tokens: int = 512,
) -> str:
    client = get_groq_client()
    response = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    return response.choices[0].message.content.strip()
