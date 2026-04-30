# InsightVoice

InsightVoice is an AI-powered speech-to-text and conversation intelligence system. It accepts uploaded recordings, live browser microphone recordings, or transcript files, then produces a transcript, language signals, keywords, summaries, and action-item style highlights.

## Why This Exists

Modern meetings often include mixed audio quality, multiple languages, and long discussions where the important points are easy to lose. InsightVoice was built as a modular baseline for turning those conversations into useful text and structured insights while still degrading gracefully when advanced features are unavailable or unreliable.

## What It Does

- Transcribes recordings with `faster-whisper` when available.
- Detects languages at transcript and segment level with a conservative language detector.
- Supports multilingual meeting scenarios by allowing automatic language detection plus optional language hints.
- Extracts keywords and key phrases with lightweight frequency scoring.
- Generates a lightweight extractive summary from the most informative sentences.
- Flags likely action items from meeting language.
- Falls back to simpler engines, including text transcript uploads, when the primary ASR path is unavailable.
- Provides a FastAPI API and a simple starter web interface for uploading or recording audio.

## Architecture

The system is intentionally modular:

- `app/services/transcription.py` contains transcription engines and fallback ordering.
- `app/services/language.py` handles multilingual detection and segment annotation.
- `app/services/nlp.py` handles keywords, summaries, and action items.
- `app/services/pipeline.py` coordinates transcription, language detection, and insights.
- `app/main.py` exposes REST and WebSocket API endpoints.
- `static/index.html` provides a small starter upload and browser recording interface.

If the advanced multilingual or ASR path fails, the pipeline records warnings and tries the next available baseline engine instead of crashing immediately.

## Setup

Install Python 3.9 or newer, then create a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

For full local speech-to-text, install the optional ASR dependencies:

```powershell
pip install -r requirements-asr.txt
```

`faster-whisper` uses FFmpeg-compatible decoding through its dependencies. If audio decoding fails, install FFmpeg and make sure it is available on your `PATH`. Without the optional ASR dependencies, the API still runs and can process uploaded text transcripts through the baseline pipeline.

## Run

```powershell
uvicorn app.main:app --reload
```

Open:

```text
http://127.0.0.1:8000
```

The first transcription can take longer because the Whisper model may need to download.

## Configuration

Settings can be provided through environment variables:

```powershell
$env:INSIGHTVOICE_WHISPER_MODEL_SIZE="base"
$env:INSIGHTVOICE_WHISPER_DEVICE="cpu"
$env:INSIGHTVOICE_WHISPER_COMPUTE_TYPE="int8"
$env:INSIGHTVOICE_MAX_KEYWORDS="12"
$env:INSIGHTVOICE_SUMMARY_SENTENCES="5"
```

For better accuracy, use a larger model such as `small`, `medium`, or `large-v3` if your machine can handle it.

## API Usage

Upload an audio file:

```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/transcribe" `
  -F "file=@meeting.wav" `
  -F "language="
```

Analyze existing text:

```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/analyze" `
  -H "Content-Type: application/json" `
  -d "{\"text\":\"We need to finalize the launch plan. Please follow up with design by Friday.\"}"
```

Health check:

```powershell
curl.exe "http://127.0.0.1:8000/health"
```

## Live Microphone Input

The web interface uses the browser `MediaRecorder` API. It records audio locally in the browser, uploads the resulting audio blob, and then displays the transcript and insights. The backend also exposes `/ws/transcribe` for applications that want to send buffered audio chunks and finalize the transcription over a WebSocket.

## Frontend Status

The current frontend is intentionally simple and exists mainly to demonstrate the API workflow. More work is still needed on the frontend side before this feels like a polished meeting assistant. Future frontend improvements should include better loading and error states, a richer transcript viewer with segment timestamps, clearer language indicators, responsive meeting-history views, improved recording controls, export actions, and a more complete dashboard for summaries, keywords, and action items.

## Fallback Behavior

InsightVoice attempts transcription in this order:

1. `faster-whisper` for local automatic speech recognition.
2. `SpeechRecognition` if installed separately and compatible with the audio source.
3. Plain text transcript upload as a development and demonstration baseline.

The response includes:

- `engine`: the engine that produced the result.
- `fallback_used`: whether the primary engine failed and another path was used.
- `warnings`: failure details from earlier engines.

## Limitations

- Segment-level language detection is based on transcribed text, so it depends on transcription quality.
- The current summary is extractive and local; it does not reason deeply about long meetings.
- Speaker identification is not implemented yet.
- Real-time streaming currently buffers chunks before final transcription rather than producing low-latency partial transcripts.
- The frontend is a functional prototype and still needs product-level UI/UX refinement.

## Future Goals

- Improve multilingual accuracy with language-aware segmentation and stronger code-switching support.
- Add speaker identification and diarization.
- Enhance real-time processing with partial transcripts and rolling summaries.
- Add domain-specific keyword extraction for sales, support, healthcare, education, and engineering meetings.
- Introduce richer action item detection with owners, deadlines, and confidence scores.
- Support persistent meeting workspaces with searchable transcripts and analytics.
- Build a more complete frontend experience with transcript navigation, meeting history, exports, richer recording states, and polished responsive layouts.
- Evolve InsightVoice into a full-fledged intelligent meeting assistant capable of understanding, summarizing, and retrieving conversations at scale.
