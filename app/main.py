from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Optional
from uuid import uuid4

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.config import Settings, get_settings
from app.models import HealthResponse, TextAnalysisRequest, TranscriptionResponse
from app.services.pipeline import ConversationPipeline
from app.services.transcription import TranscriptionError


@lru_cache
def get_pipeline() -> ConversationPipeline:
    return ConversationPipeline(get_settings())


app = FastAPI(
    title="InsightVoice",
    description="AI-powered speech-to-text and conversation intelligence API.",
    version="0.1.0",
)
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.on_event("startup")
def ensure_storage() -> None:
    get_settings().upload_dir.mkdir(parents=True, exist_ok=True)


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return Path("static/index.html").read_text(encoding="utf-8")


@app.get("/health", response_model=HealthResponse)
def health(settings: Settings = Depends(get_settings)) -> HealthResponse:
    return HealthResponse(status="ok", app=settings.app_name)


@app.post("/api/transcribe", response_model=TranscriptionResponse)
async def transcribe_upload(
    file: UploadFile = File(...),
    language: Optional[str] = Form(default=None),
    settings: Settings = Depends(get_settings),
    pipeline: ConversationPipeline = Depends(get_pipeline),
) -> TranscriptionResponse:
    suffix = Path(file.filename or "audio.webm").suffix or ".webm"
    destination = settings.upload_dir / f"{uuid4().hex}{suffix}"
    content = await file.read()
    destination.write_bytes(content)

    try:
        return pipeline.process_file(destination, language=language)
    except TranscriptionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/analyze")
def analyze_text(
    request: TextAnalysisRequest,
    pipeline: ConversationPipeline = Depends(get_pipeline),
):
    return pipeline.analyze_text(request.text)


@app.websocket("/ws/transcribe")
async def transcribe_stream(websocket: WebSocket, pipeline: ConversationPipeline = Depends(get_pipeline)) -> None:
    await websocket.accept()
    chunks = bytearray()
    suffix = websocket.query_params.get("suffix", ".webm")
    language = websocket.query_params.get("language")
    try:
        while True:
            message = await websocket.receive()
            if "bytes" in message and message["bytes"]:
                chunks.extend(message["bytes"])
                await websocket.send_json({"status": "buffered", "bytes": len(chunks)})
            elif message.get("text") == "finalize":
                result = pipeline.process_bytes(bytes(chunks), suffix=suffix, language=language)
                await websocket.send_json(result.model_dump())
                chunks.clear()
    except WebSocketDisconnect:
        return
    except Exception as exc:
        await websocket.send_json({"status": "error", "detail": str(exc)})
