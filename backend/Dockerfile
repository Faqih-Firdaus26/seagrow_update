# SeaGrow API — production image (Gunicorn + Flask factory via wsgi.py).
# Build from repo root: docker compose build backend
# Context must be ./backend (see docker-compose.yml).

FROM python:3.12-slim-bookworm

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt gunicorn==22.0.0

COPY app.py wsgi.py extensions.py models.py ./
COPY api ./api
COPY services ./services
COPY ml ./ml

EXPOSE 5001

# Logs ke stdout/stderr agar `docker compose logs -f backend` berguna.
# --workers 2: cukup untuk beban ringan; naikkan jika perlu.
CMD ["gunicorn", "--bind", "0.0.0.0:5001", "--workers", "2", "--access-logfile", "-", "--error-logfile", "-", "--capture-output", "wsgi:app"]
