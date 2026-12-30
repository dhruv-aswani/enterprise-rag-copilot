from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class QueryRequest(BaseModel):
    question: str = Field(min_length=2, max_length=500, examples=["How long are audit logs retained?"])
    top_k: int | None = Field(default=None, ge=1, le=10)

    @field_validator("question")
    @classmethod
    def question_must_contain_text(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("question must contain at least 2 non-whitespace characters")
        return value


class Citation(BaseModel):
    doc_id: str
    title: str
    chunk_id: str
    heading: str
    score: float
    coverage: float
    snippet: str


class QueryResponse(BaseModel):
    answer: str
    refused: bool
    decision: str
    threshold: float
    citations: list[Citation]
    retrieved: list[Citation]
    mode: str
    latency_ms: float


class DocumentSummary(BaseModel):
    doc_id: str
    title: str
    chunks: int


class HealthResponse(BaseModel):
    status: str
    mode: str
    documents: int
    chunks: int
    version: str
