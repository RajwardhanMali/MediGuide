from fastapi import APIRouter, HTTPException
from models.schemas import ChatRequest, ChatResponse
from services.orchestrator import run_chat

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    try:
        result = run_chat(
            message=request.message,
            interview_state=request.interview_state,
            age=request.user_profile.age,
            sex=request.user_profile.sex,
            language=request.language,
        )
        return ChatResponse(
            blocks=result["blocks"],
            reply=result["reply"],
            updated_interview_state=result["updated_interview_state"],
            interview_complete=result["interview_complete"],
            conditions=result["conditions"],
            triage=result["triage"],
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc