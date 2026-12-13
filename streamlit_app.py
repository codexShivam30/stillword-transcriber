from __future__ import annotations

import os
import tempfile
from pathlib import Path

# Use Whisper's multilingual base model on the hosted app. It is still small
# enough for CPU hosting and recognizes Hindi more reliably than tiny.
os.environ.setdefault("STILLWORD_MODEL_SIZE", "base")

import streamlit as st
from fastapi import HTTPException

from server import download_instagram, transcribe_local, validate_instagram_url


st.set_page_config(page_title="Stillword · Video transcription", page_icon="📝", layout="centered")

st.title("Stillword")
st.caption("Turn a video or a public Instagram Reel into text. No OpenAI API key needed.")

source_kind = st.radio("Video source", ["Upload a video", "Instagram link"], horizontal=True)
language_names = {
    "Auto-detect": None,
    "English": "en",
    "हिन्दी (Hindi)": "hi",
    "Spanish": "es",
    "French": "fr",
    "German": "de",
    "Portuguese": "pt",
    "Japanese": "ja",
    "Korean": "ko",
    "Chinese": "zh",
    "Arabic": "ar",
    "Italian": "it",
    "Russian": "ru",
}
language_name = st.selectbox("Language", list(language_names))
language = language_names[language_name]
if language == "hi":
    st.caption("Hindi uses a stronger multilingual model. Its first run downloads about 500 MB and may take longer.")

uploaded = None
instagram_url = ""
if source_kind == "Upload a video":
    uploaded = st.file_uploader(
        "Choose a video or audio file (up to 25 MB)",
        type=["mp4", "mov", "webm", "mkv", "m4v", "mp3", "m4a", "wav", "aac", "ogg"],
        max_upload_size=25,
    )
else:
    instagram_url = st.text_input(
        "Instagram Reel or video post link",
        placeholder="https://www.instagram.com/reel/...",
    ).strip()
    st.caption("The post must be public and accessible without logging in.")

if st.button("Transcribe video", type="primary", use_container_width=True):
    if source_kind == "Upload a video" and uploaded is None:
        st.error("Choose a video or audio file first.")
    elif source_kind == "Instagram link" and not instagram_url:
        st.error("Paste an Instagram Reel or video post link first.")
    else:
        try:
            with st.spinner("Fetching the video and transcribing with Whisper… The first run may take a few minutes."):
                with tempfile.TemporaryDirectory(prefix="stillword-") as temp:
                    folder = Path(temp)
                    if source_kind == "Instagram link":
                        source = download_instagram(validate_instagram_url(instagram_url), folder)
                    else:
                        suffix = Path(uploaded.name).suffix or ".mp4"
                        source = folder / f"source{suffix}"
                        source.write_bytes(uploaded.getbuffer())
                    transcript = transcribe_local(source, language)
            if not transcript:
                st.warning("No speech was detected in this video. Try another video or choose its language.")
            else:
                st.session_state["stillword_transcript"] = transcript
        except HTTPException as exc:
            st.error(str(exc.detail))
        except Exception as exc:
            st.error(f"Transcription failed: {exc}")

transcript = st.session_state.get("stillword_transcript", "")
if transcript:
    st.subheader("Transcript")
    st.text_area("Transcript text", value=transcript, height=280, label_visibility="collapsed")
    st.download_button(
        "Download transcript",
        data=transcript,
        file_name="stillword-transcript.txt",
        mime="text/plain",
        use_container_width=True,
    )

st.divider()
st.caption(
    "Hindi transcription uses the multilingual Whisper small model; other languages use base. "
    "Transcription runs on the server; "
    "uploaded files are temporary and removed after each request."
)
