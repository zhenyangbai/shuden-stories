FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    WORKDIR=/app

RUN apt-get update && apt-get install -y --no-install-recommends \
      ffmpeg \
      fontconfig \
      fonts-noto-cjk \
      fonts-liberation \
      fonts-urw-base35 \
      fonts-dejavu-core \
      ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /etc/fonts \
    && printf '%s\n' \
      '<?xml version="1.0"?>' \
      '<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">' \
      '<fontconfig>' \
      '  <alias>' \
      '    <family>sans-serif</family>' \
      '    <prefer>' \
      '      <family>Liberation Sans</family>' \
      '      <family>Noto Sans CJK HK</family>' \
      '      <family>Noto Sans CJK TC</family>' \
      '      <family>Noto Sans CJK JP</family>' \
      '      <family>Noto Sans CJK SC</family>' \
      '    </prefer>' \
      '  </alias>' \
      '  <alias>' \
      '    <family>Arial</family>' \
      '    <prefer>' \
      '      <family>Liberation Sans</family>' \
      '      <family>Noto Sans CJK HK</family>' \
      '      <family>Noto Sans CJK TC</family>' \
      '      <family>Noto Sans CJK JP</family>' \
      '      <family>Noto Sans CJK SC</family>' \
      '    </prefer>' \
      '  </alias>' \
      '  <alias>' \
      '    <family>Hiragino Sans</family>' \
      '    <prefer>' \
      '      <family>Noto Sans CJK JP</family>' \
      '      <family>Noto Sans CJK HK</family>' \
      '      <family>Noto Sans CJK TC</family>' \
      '      <family>Noto Sans CJK SC</family>' \
      '    </prefer>' \
      '  </alias>' \
      '</fontconfig>' > /etc/fonts/local.conf \
    && fc-cache -fv

WORKDIR /app

COPY pipeline/requirements.txt /app/pipeline/requirements.txt
COPY worker/requirements.txt /app/worker/requirements.txt

RUN pip install --no-cache-dir -r /app/pipeline/requirements.txt -r /app/worker/requirements.txt

COPY pipeline/ /app/pipeline/
COPY video_eval/ /app/video_eval/
COPY agents/shuden_factory/ /app/agents/shuden_factory/
COPY worker/ /app/worker/

ENV PYTHONPATH=/app:/app/agents

ENTRYPOINT ["python", "/app/worker/entrypoint.py"]
