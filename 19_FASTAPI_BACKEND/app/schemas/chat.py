from __future__ import annotations
from typing import Any, Literal
from pydantic import BaseModel, Field, ConfigDict

class ChatMessage(BaseModel):
    role: Literal["user", "assistant", "system"]
    content: str

    model_config = ConfigDict(extra="allow")

class ChatRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=1,
        max_length=10000,
        description="The user research question or prompt",
        examples=["What are the key yield findings in the 2023 report?", "What models are available for TLB prediction?"]
    )
    history: list[ChatMessage] | list[dict[str, Any]] | None = Field(
        default=None,
        description="Optional preceding conversation turns for conversational context",
        examples=[[
            {"role": "user", "content": "Hi assistant."},
            {"role": "assistant", "content": "Hello! How can I help you today?"}
        ]]
    )

    model_config = ConfigDict(extra="allow")

class SourceDetail(BaseModel):
    path: str
    page: int | None = None
    row: int | None = None
    source_type: str | None = None
    score: float | None = None
    rank: int | None = None
    label: str

    model_config = ConfigDict(extra="allow")

class ChatResponse(BaseModel):
    answer: str = Field(description="The generated research answer formatted in valid Markdown")
    sources: list[str] = Field(default_factory=list, description="Human-readable citation labels for retrieved evidence")
    source_details: list[SourceDetail] = Field(default_factory=list, description="Structured metadata for each source")
    tools_used: list[str] = Field(default_factory=list, description="Names of tools executed to retrieve verified facts")
    provider: str | None = Field(default=None, description="LLM provider name or local synthesizer")
    model: str | None = Field(default=None, description="Model identifier used for answer synthesis")
    status: str = Field(default="ok", description="Execution status ('ok' or 'error')")
    note: str | None = Field(default=None, description="Optional diagnostic notes if fallback occurred")

    model_config = ConfigDict(extra="allow")

class ChatStatusResponse(BaseModel):
    status: str
    llm_available: bool
    llm_configured: bool
    index_size: int
    indexed_chunks: int
    project_grounding: str
    provider: str | None = None
    model: str | None = None

    model_config = ConfigDict(extra="allow")
