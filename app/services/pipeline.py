from __future__ import annotations

from pathlib import Path
from typing import Optional

from app.config import Settings
from app.models import ConversationInsights, TranscriptSegment, TranscriptionResponse
from app.services.language import LanguageDetector
from app.services.nlp import ConversationAnalyzer
from app.services.transcription import TranscriptionService


class ConversationPipeline:
    """Coordinates speech-to-text, multilingual detection, and insights."""

    def __init__(self, settings: Settings):
        self.transcription = TranscriptionService(settings)
        self.language = LanguageDetector()
        self.analyzer = ConversationAnalyzer(settings)

    def process_file(self, audio_path: Path, language: Optional[str] = None) -> TranscriptionResponse:
        raw, fallback_used, warnings = self.transcription.transcribe(audio_path, language=language)
        return self._build_response(raw, fallback_used, warnings)

    def process_bytes(
        self,
        content: bytes,
        suffix: str = ".webm",
        language: Optional[str] = None,
    ) -> TranscriptionResponse:
        raw, fallback_used, warnings = self.transcription.transcribe_bytes(content, suffix, language)
        return self._build_response(raw, fallback_used, warnings)

    def analyze_text(self, text: str) -> ConversationInsights:
        language, _ = self.language.detect(text)
        languages = [language] if language else []
        return self.analyzer.analyze(text, languages)

    def _build_response(
        self,
        raw: dict,
        fallback_used: bool,
        warnings: list[str],
    ) -> TranscriptionResponse:
        text = raw.get("text", "")
        annotated_segments = self.language.annotate_segments(raw.get("segments", []))
        languages = self.language.unique_languages(text, annotated_segments)
        detected_language = raw.get("detected_language") or (languages[0] if languages else None)

        return TranscriptionResponse(
            text=text,
            detected_language=detected_language,
            segments=[TranscriptSegment(**segment) for segment in annotated_segments],
            insights=self.analyzer.analyze(text, languages),
            engine=raw.get("engine", "unknown"),
            fallback_used=fallback_used,
            warnings=warnings,
        )
