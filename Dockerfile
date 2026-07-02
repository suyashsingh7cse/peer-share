FROM python:3.12-slim AS base

WORKDIR /app

# System deps kept minimal; no libmagic or IPFS binaries required since the
# default storage backend and file validation are pure-Python.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt eventlet gunicorn

COPY src/ src/
COPY templates/ templates/
COPY static/ static/
COPY run.py .

RUN useradd --create-home --uid 1000 peershare \
    && mkdir -p /app/data \
    && chown -R peershare:peershare /app
USER peershare

ENV PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    PEERSHARE_DATA_DIR=/app/data \
    HOST=0.0.0.0 \
    PORT=5111

EXPOSE 5111 5113

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ.get('PORT','5111') + '/health')" || exit 1

CMD ["sh", "-c", "gunicorn --worker-class eventlet -w 1 -b 0.0.0.0:${PORT} 'peershare.app:create_app()'"]
