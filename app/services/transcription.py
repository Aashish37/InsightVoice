from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Optional

from app.config import Settings

TEXT_TRANSCRIPT_SUFFIXES = {".txt", ".md", ".vtt", ".srt"}


class TranscriptionError(RuntimeError):
    pass


class TranscriptionEngine(ABC):
    name: str

    @abstractmethod
    def transcribe(self, audio_path: Path, language: Optional[str] = None) -> dict:
        raise NotImplementedError


class FasterWhisperTranscriber(TranscriptionEngine):
    name = "faster-whisper"

    def __init__(self, settings: Settings):
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise TranscriptionError("faster-whisper is not installed.") from exc

        self.model = WhisperModel(
            settings.whisper_model_size,
            device=settings.whisper_device,
            compute_type=settings.whisper_compute_type,
        )

    def transcribe(self, audio_path: Path, language: Optional[str] = None) -> dict:
        segments_iter, info = self.model.transcribe(
            str(audio_path),
            language=language,
            vad_filter=True,
            beam_size=5,
        )
        segments = [
            {
                "start": float(segment.start),
                "end": float(segment.end),
                "text": segment.text.strip(),
                "language": getattr(info, "language", None),
                "confidence": getattr(info, "language_probability", None),
            }
            for segment in segments_iter
            if segment.text.strip()
        ]
        return {
            "text": " ".join(segment["text"] for segment in segments),
            "segments": segments,
            "detected_language": getattr(info, "language", None),
            "engine": self.name,
        }


class SpeechRecognitionTranscriber(TranscriptionEngine):
    """Secondary baseline for small files when faster-whisper is unavailable."""

    name = "speech-recognition"

    def __init__(self) -> None:
        try:
            import speech_recognition as sr
        except ImportError as exc:
            raise TranscriptionError("SpeechRecognition is not installed.") from exc

        self.sr = sr
        self.recognizer = sr.Recognizer()

    def transcribe(self, audio_path: Path, language: Optional[str] = None) -> dict:
        with self.sr.AudioFile(str(audio_path)) as source:
            audio = self.recognizer.record(source)
        locale = language or "en-US"
        text = self.recognizer.recognize_google(audio, language=locale)
        return {
            "text": text,
            "segments": [{"start": 0.0, "end": 0.0, "text": text, "language": language}],
            "detected_language": language,
            "engine": self.name,
        }


class BaselineFileTranscriber(TranscriptionEngine):
    """Developer-friendly fallback that accepts plain text transcripts."""

    name = "baseline-text"

    def transcribe(self, audio_path: Path, language: Optional[str] = None) -> dict:
        if audio_path.suffix.lower() not in TEXT_TRANSCRIPT_SUFFIXES:
            raise TranscriptionError(
                "No speech model is available. Install faster-whisper or upload a text transcript."
            )
        text = audio_path.read_text(encoding="utf-8")
        return {
            "text": text.strip(),
            "segments": [{"start": 0.0, "end": 0.0, "text": text.strip(), "language": language}],
            "detected_language": language,
            "engine": self.name,
        }


class TranscriptionService:
    """Tries the strongest configured engine first, then degrades gracefully."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self._engines: Optional[list[TranscriptionEngine]] = None

    @property
    def engines(self) -> list[TranscriptionEngine]:
        if self._engines is None:
            self._engines = self._build_engines()
        return self._engines

    def transcribe(self, audio_path: Path, language: Optional[str] = None) -> tuple[dict, bool, list[str]]:
        if audio_path.suffix.lower() in TEXT_TRANSCRIPT_SUFFIXES:
            return BaselineFileTranscriber().transcribe(audio_path, language=language), True, [
                "Using text transcript baseline; no audio model was needed."
            ]

        warnings: list[str] = []
        for index, engine in enumerate(self.engines):
            try:
                result = engine.transcribe(audio_path, language=language)
                return result, index > 0, warnings
            except Exception as exc:
                warnings.append(f"{engine.name} failed: {exc}")
        raise TranscriptionError("; ".join(warnings))

    def transcribe_bytes(
        self,
        content: bytes,
        suffix: str = ".webm",
        language: Optional[str] = None,
    ) -> tuple[dict, bool, list[str]]:
        with NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
            temp_file.write(content)
            temp_path = Path(temp_file.name)
        try:
            return self.transcribe(temp_path, language=language)
        finally:
            temp_path.unlink(missing_ok=True)

    def _build_engines(self) -> list[TranscriptionEngine]:
        engines: list[TranscriptionEngine] = []
        for factory in (
            lambda: FasterWhisperTranscriber(self.settings),
            SpeechRecognitionTranscriber,
            BaselineFileTranscriber,
        ):
            try:
                engines.append(factory())
            except TranscriptionError:
                continue
        if not engines:
            engines.append(BaselineFileTranscriber())
        return engines
