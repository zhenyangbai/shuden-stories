FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    WORKDIR=/app

RUN apt-get update && apt-get install -y --no-install-recommends \
      ffmpeg \
      ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY pipeline/requirements.txt /app/pipeline/requirements.txt
COPY worker/requirements.txt /app/worker/requirements.txt

RUN pip install --no-cache-dir -r /app/pipeline/requirements.txt -r /app/worker/requirements.txt

COPY pipeline/ /app/pipeline/
COPY video_eval/ /app/video_eval/
COPY worker/ /app/worker/

ENV PYTHONPATH=/app

ENTRYPOINT ["python", "/app/worker/entrypoint.py"]
