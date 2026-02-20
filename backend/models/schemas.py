from pydantic import BaseModel, Field
from typing import Any, Optional, Literal


class UserProfile(BaseModel):
    age: int
    sex: str
    medical_history: list[str] = []


# ── Structured response message blocks ────────────────────────────────────────

class TextBlock(BaseModel):
    type: Literal["text"] = "text"
    content: str


class QuestionBlock(BaseModel):
    type: Literal["question"] = "question"
    content: str
    question_type: str = "single"   # single | group_single


class SummaryBlock(BaseModel):
    type: Literal["summary"] = "summary"
    content: str
    conditions: list[dict[str, Any]] = []
    triage_level: Optional[str] = None
    urgency: Optional[str] = None
    action: Optional[str] = None


class ToolResultBlock(BaseModel):
    type: Literal["tool_result"] = "tool_result"
    tool: str                        # "youtube" | "web_search" | "summarise"
    query: str
    results: list[dict[str, Any]]   # list of {title, url, description, thumbnail?}


class SymptomCheckPromptBlock(BaseModel):
    type: Literal["symptom_check_prompt"] = "symptom_check_prompt"
    content: str                     # "Are you experiencing these symptoms yourself?"


ResponseBlock = (
    TextBlock | QuestionBlock | SummaryBlock | ToolResultBlock | SymptomCheckPromptBlock
)


# ── API request / response ─────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    user_id: str
    message: str
    interview_state: dict[str, Any] = {}
    user_profile: UserProfile
    language: str = "en"


class ChatResponse(BaseModel):
    blocks: list[dict[str, Any]]           # serialised ResponseBlock list
    updated_interview_state: dict[str, Any]
    interview_complete: bool
    conditions: list[dict[str, Any]] = []
    triage: Optional[dict[str, Any]] = None
    # Convenience plain-text reply (join of all text/question blocks) for CLI
    reply: str = ""