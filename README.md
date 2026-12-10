---
title: Stillword Video Transcription
emoji: 📝
colorFrom: green
colorTo: gray
sdk: docker
app_port: 7860
---

# Stillword

A local video transcription app. Upload a video/audio file or provide a public Instagram Reel/video post URL. Transcription runs on your computer with Whisper; no OpenAI API key or transcription service account is required. Transcripts can be copied or downloaded as a text file.

## Deploy online for free with Streamlit Community Cloud

This repository includes `streamlit_app.py` as a hosted version. It uses the smaller Whisper `tiny` model to fit free-host memory limits; the local Windows app continues to use `base` by default.

1. Sign in or create an account at [Streamlit Community Cloud](https://share.streamlit.io/) and connect your GitHub account.
2. Choose **Create app**, select `codexShivam30/stillword-transcriber`, branch `main`, and entrypoint `streamlit_app.py`.
3. Choose Python 3.11 if the setup page asks for a Python version, then deploy. Set the app visibility to public so anyone with its link can use it.

Community Cloud is free and can sleep after 12 hours without traffic. Its available CPU and memory vary by app, so transcription may be slow or hit resource limits on long videos. The hosted uploader accepts files up to 25 MB. Instagram links work only when Instagram allows the hosted server to retrieve the public post. See [Community Cloud limits](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app#app-resources-and-limits).

## Requirements

- Python 3.10 or later
- Internet access on the first transcription so the Whisper model can download (about 150 MB)
- Internet access when transcribing Instagram links

## Start on Windows

Double-click `start.bat`. It creates the Python environment, installs the app requirements the first time, starts the local server, and opens the app in your browser. Keep the terminal window open while you use Stillword.

If you prefer PowerShell, use:

```powershell
cd path\to\transcribe-studio
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn server:app --reload
```

The app must be opened at [http://127.0.0.1:8000](http://127.0.0.1:8000); opening `index.html` directly will not connect to the transcription server. The first transcription downloads the Whisper `base` model into `.model-cache` beside the app and may take a few minutes. Later transcriptions reuse it. The lighter `base` model uses less memory than the previous setting. Transcription itself runs locally and has no per-minute API charge.

## Notes

- Uploads are limited to 200 MB. The local Whisper model runs on CPU and can take longer than a cloud transcription, especially on long videos.
- Instagram links must point to a public Reel or video post. Instagram changes its access rules often, so some links may fail; downloading and uploading a video you can access is the fallback.
- Private, login-gated, and age-restricted posts are not supported by this app.
- Uploaded and downloaded video files are held in a temporary folder and deleted when the request finishes. Instagram URLs still require internet access to fetch the public video.

## Deploy online with Hugging Face Spaces

This repository includes a Dockerfile and Space metadata for a Docker Space. Create a new Space with the Docker SDK, then push this repository to the Space or connect it to GitHub. The Docker build downloads the Whisper `base` model into the image, so visitors do not need an API key and the first request does not have to download the model. Instagram access still depends on Instagram allowing the hosted server to fetch the public post.

Hugging Face currently lists CPU Basic as 2 vCPU / 16 GB with no hourly compute charge, but creating/running a Docker Space on that hardware requires a paid personal plan. See [Spaces hardware and plan requirements](https://huggingface.co/docs/hub/spaces-overview#hardware-resources). A public Space can be used by anyone and its compute can be consumed by visitors; use private visibility if you want access limited to your account.

## Deploy online with Google Cloud Run

For a pay-per-use public URL without a Hugging Face plan, install the [Google Cloud CLI](https://cloud.google.com/sdk/docs/install), create/select a Google Cloud project with billing enabled, and run `./deploy-cloudrun.ps1` in PowerShell. It builds this Dockerfile, deploys to Cloud Run in `asia-south1` by default, scales to zero when idle, and limits the service to one instance and one request at a time. The first deployment includes a roughly 150 MB Whisper model download during the image build.

The Cloud Run free tier includes monthly compute and request allowances, but requires a billing account; usage beyond allowances and some outbound internet traffic may incur charges. Check the [current Cloud Run pricing](https://cloud.google.com/run/pricing) before deploying. The public URL is unauthenticated, so anyone can use the app. Hosted uploads are capped at 25 MB to stay below Cloud Run's request-size limit; Instagram links remain supported when the post is public and Instagram allows the server to fetch it.
