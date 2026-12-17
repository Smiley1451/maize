from __future__ import annotations
from typing import Any
from fastapi import APIRouter, HTTPException, Body
from app.services.chat.assistant import ResearchAssistant
from app.schemas.chat import ChatRequest, ChatResponse, ChatStatusResponse

router = APIRouter(tags=["AI Research Assistant"])

# Singleton assistant instance for the integrated backend
_assistant: ResearchAssistant | None = None

def get_assistant() -> ResearchAssistant:
    global _assistant
    if _assistant is None:
        _assistant = ResearchAssistant()
    return _assistant

@router.post(
    "/chat",
    response_model=ChatResponse,
    summary="Grounded AI Chat",
    description="Integrated AI Research Assistant. Uses Groq AI for synthesis and local vector storage for grounding. Supports conversation history."
)
async def chat(payload: ChatRequest = Body(...)) -> ChatResponse:
    question = (payload.question or "").strip()
    if not question:
        raise HTTPException(status_code=400, detail="Missing 'question' in request body")

    history_data = payload.history
    history_dicts: list[dict[str, Any]] | None = None
    if history_data and isinstance(history_data, list):
        history_dicts = [
            h.model_dump() if hasattr(h, "model_dump") else dict(h)
            for h in history_data
            if isinstance(h, (dict, object))
        ]

    try:
        assistant = get_assistant()
        result = assistant.ask(question, history=history_dicts)
        return ChatResponse(**result)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Assistant Error: {exc}")

@router.post(
    "/assistant/chat",
    response_model=ChatResponse,
    summary="Grounded AI Chat (Compatibility Endpoint)",
    description="Drop-in alias for frontend/clients calling /api/v1/assistant/chat."
)
async def assistant_chat(payload: ChatRequest = Body(...)) -> ChatResponse:
    """Drop-in compatibility route for /api/v1/assistant/chat."""
    return await chat(payload)

@router.get(
    "/chat/status",
    response_model=ChatStatusResponse,
    summary="AI Assistant Status",
    description="Checks the status of the integrated AI Assistant."
)
async def chat_status() -> ChatStatusResponse:
    try:
        assistant = get_assistant()
        return ChatStatusResponse(**assistant.get_status())
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Assistant Error: {exc}")

@router.get(
    "/assistant/status",
    response_model=ChatStatusResponse,
    summary="AI Assistant Status (Frontend Compatibility)",
    description="Compatibility endpoint for frontend expecting /api/v1/assistant/status."
)
async def assistant_status() -> ChatStatusResponse:
    return await chat_status()
