FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080

RUN apt-get update && apt-get install -y --no-install-recommends \
      ffmpeg \
      fontconfig \
      fonts-noto-cjk \
      fonts-liberation \
      fonts-urw-base35 \
      fonts-dejavu-core \
      ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && fc-cache -fv

WORKDIR /app

COPY web_ui/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY video_eval/ /app/video_eval/
COPY agents/shuden_factory/ /app/agents/shuden_factory/
COPY pipeline/episodes/ /app/pipeline/episodes/
COPY web_ui/ /app/

EXPOSE 8080
CMD ["sh", "-c", "uvicorn app:app --host 0.0.0.0 --port ${PORT:-8080}"]
