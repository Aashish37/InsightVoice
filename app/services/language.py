from __future__ import annotations

from typing import Optional

from langdetect import DetectorFactory, LangDetectException, detect_langs

DetectorFactory.seed = 7


class LanguageDetector:
    """Best-effort language detection with conservative fallbacks."""

    def detect(self, text: str) -> tuple[Optional[str], Optional[float]]:
        cleaned = text.strip()
        if len(cleaned) < 12:
            return None, None

        try:
            candidates = detect_langs(cleaned)
        except LangDetectException:
            return None, None

        if not candidates:
            return None, None

        top = candidates[0]
        return top.lang, float(top.prob)

    def annotate_segments(self, segments: list[dict]) -> list[dict]:
        annotated: list[dict] = []
        for segment in segments:
            language, confidence = self.detect(segment.get("text", ""))
            enriched = dict(segment)
            enriched["language"] = language or segment.get("language")
            enriched["confidence"] = confidence
            annotated.append(enriched)
        return annotated

    def unique_languages(self, transcript: str, segments: list[dict]) -> list[str]:
        found = {segment.get("language") for segment in segments if segment.get("language")}
        document_language, _ = self.detect(transcript)
        if document_language:
            found.add(document_language)
        return sorted(found)
