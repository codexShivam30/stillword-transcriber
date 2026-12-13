
from __future__ import annotations

import asyncio
import logging
import os
import re
import tempfile
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

# Store the model with the app instead of writing to the user profile.
ROOT = Path(__file__).resolve().parent
os.environ.setdefault("HF_HOME", str(ROOT / ".model-cache"))

import yt_dlp
import av
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from faster_whisper import WhisperModel

# faster-whisper 1.2.1 passes metadata_errors to av.open(), but PyAV 19
# removed that keyword. Ignore it for compatibility until upstream releases
# a version with the updated call.
_original_av_open = av.open


def _compatible_av_open(*args, **kwargs):
    kwargs.pop("metadata_errors", None)
    return _original_av_open(*args, **kwargs)


av.open = _compatible_av_open

MAX_UPLOAD_MB = max(1, int(os.getenv("STILLWORD_MAX_UPLOAD_MB", "200")))
MAX_UPLOAD = MAX_UPLOAD_MB * 1024 * 1024
ALLOWED_LANGUAGES = {"en", "hi", "es", "fr", "de", "pt", "ja", "ko", "zh", "ar", "it", "ru"}
MODEL_SIZE = os.getenv("STILLWORD_MODEL_SIZE", "base")
logger = logging.getLogger("stillword")
app = FastAPI(title="Stillword Transcription")


def validate_instagram_url(value: str) -> str:
    parsed = urlparse(value.strip())
    if parsed.scheme not in {"http", "https"} or parsed.hostname not in {
        "instagram.com", "www.instagram.com", "m.instagram.com"
    }:
        raise HTTPException(400, "Paste a valid Instagram video link.")
    if not re.match(r"^/(reel|reels|p|tv)/", parsed.path):
        raise HTTPException(400, "Use a link to a Reel or video post.")
    return value.strip()


def download_instagram(url: str, destination: Path) -> Path:
    options = {
        "outtmpl": str(destination / "source.%(ext)s"),
        "format": "best[ext=mp4]/best",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "socket_timeout": 25,
        "retries": 1,
    }
    try:
        with yt_dlp.YoutubeDL(options) as downloader:
            downloader.download([url])
    except Exception as exc:
        raise HTTPException(422, "Instagram could not provide this video. It may be private, login-gated, or temporarily unavailable. Try uploading the video file instead.") from exc
    candidates = list(destination.glob("source.*"))
    if not candidates:
        raise HTTPException(422, "No video file was returned by Instagram.")
    return candidates[0]


@lru_cache(maxsize=1)
def get_model(model_size: str | None = None) -> WhisperModel:
    # Cache only one model at a time to keep the hosted app within its memory limit.
    model_size = model_size or MODEL_SIZE
    try:
        return WhisperModel(model_size, device="cpu", compute_type="int8", cpu_threads=2, num_workers=1)
    except Exception as exc:
        if "mkl_malloc" in str(exc).lower() or "allocate memory" in str(exc).lower():
            raise RuntimeError("Whisper ran out of memory while loading. Close other apps and try again.") from exc
        raise RuntimeError(f"Could not load the Whisper {model_size} model. Check your internet connection and retry; the first use downloads the model.") from exc


def transcribe_local(source: Path, language: str | None) -> str:
    options = {}
    model_size = "small" if language == "hi" else MODEL_SIZE
    if language == "hi":
        # Guide Whisper to render Hindi speech in its native Devanagari script.
        options["initial_prompt"] = "हिंदी भाषा में देवनागरी लिपि का उपयोग करें।"
    try:
        model = get_model(model_size)
    except RuntimeError:
        if model_size == MODEL_SIZE:
            raise
        logger.exception("Could not load the Whisper small model for Hindi; falling back to base")
        model = get_model(MODEL_SIZE)
    segments, _info = model.transcribe(
        str(source), language=language, vad_filter=True, beam_size=5, **options
    )
    return " ".join(segment.text.strip() for segment in segments).strip()


@app.post("/api/transcribe")
async def transcribe(file: UploadFile | None = File(default=None), url: str | None = Form(default=None), language: str | None = Form(default=None)):
    if (file is None) == (url is None):
        raise HTTPException(400, "Choose one video source.")
    if language and language not in ALLOWED_LANGUAGES:
        raise HTTPException(400, "That language option is not supported.")

    with tempfile.TemporaryDirectory(prefix="stillword-") as temp:
        folder = Path(temp)
        if file:
            safe_name = Path(file.filename or "video").name
            source = folder / safe_name
            size = 0
            with source.open("wb") as output:
                while chunk := await file.read(1024 * 1024):
                    size += len(chunk)
                    if size > MAX_UPLOAD:
                        raise HTTPException(413, "Files can be up to 200 MB.")
                    output.write(chunk)
            if not size:
                raise HTTPException(400, "The selected file is empty.")
        else:
            source = download_instagram(validate_instagram_url(url or ""), folder)
        try:
            text = await asyncio.to_thread(transcribe_local, source, language)
        except HTTPException:
            raise
        except Exception as exc:
            logger.exception("Stillword local transcription failed")
            raise HTTPException(502, str(exc) or "Local transcription failed. Check the server terminal for details.") from exc
        return {"text": text}


@app.get("/api/config")
async def app_config():
    return {"max_upload_mb": MAX_UPLOAD_MB}


@app.get("/{path:path}")
async def static_fallback(path: str):
    candidate = (ROOT / path).resolve()
    if candidate.is_file() and ROOT in candidate.parents:
        return FileResponse(candidate)
    return FileResponse(ROOT / "index.html")
