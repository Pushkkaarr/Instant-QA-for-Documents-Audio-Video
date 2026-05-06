from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class DocumentChunkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    chunk_index: int
    text: str
    start_seconds: float | None = None
    end_seconds: float | None = None
    score: float | None = None


class DocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    filename: str
    content_type: str
    document_type: str
    storage_path: str
    extracted_text: str
    summary: str | None = None
    status: str
    created_at: datetime
    updated_at: datetime
    chunks: list[DocumentChunkRead] = Field(default_factory=list)


class UploadResponse(BaseModel):
    document: DocumentRead


class SummaryResponse(BaseModel):
    document_id: str
    summary: str


class TimestampMatch(BaseModel):
    chunk_index: int
    start_seconds: float | None = None
    end_seconds: float | None = None
    text: str
    score: float | None = None


class TimestampResponse(BaseModel):
    document_id: str
    query: str
    matches: list[TimestampMatch]


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


class ChatResponse(BaseModel):
    document_id: str
    question: str
    answer: str
    summary: str | None = None
    matches: list[TimestampMatch] = Field(default_factory=list)
    media_url: str | None = None


class HealthResponse(BaseModel):
    status: str
