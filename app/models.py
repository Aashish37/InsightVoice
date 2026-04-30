from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class TranscriptSegment(BaseModel):
    start: float = Field(..., description="Segment start time in seconds.")
    end: float = Field(..., description="Segment end time in seconds.")
    text: str
    language: Optional[str] = None
    confidence: Optional[float] = None


class Keyword(BaseModel):
    text: str
    score: float


class ConversationInsights(BaseModel):
    keywords: list[Keyword]
    summary: str
    action_items: list[str] = []
    languages: list[str] = []


class TranscriptionResponse(BaseModel):
    text: str
    detected_language: Optional[str] = None
    segments: list[TranscriptSegment]
    insights: ConversationInsights
    engine: str
    fallback_used: bool = False
    warnings: list[str] = []


class TextAnalysisRequest(BaseModel):
    text: str


class HealthResponse(BaseModel):
    status: str
    app: str
