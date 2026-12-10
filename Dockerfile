FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/app/.model-cache \
    STILLWORD_MAX_UPLOAD_MB=25 \
    PORT=7860

WORKDIR /app
COPY requirements.txt ./requirements.txt
RUN python -m pip install --no-cache-dir -r requirements.txt

COPY . .

# Bake the lightweight multilingual model into the image so first requests do
# not wait for a model download after the Space starts.
RUN python -c "from faster_whisper.utils import download_model; download_model('base')"

EXPOSE 7860
CMD ["sh", "-c", "python -m uvicorn server:app --host 0.0.0.0 --port ${PORT:-7860}"]
