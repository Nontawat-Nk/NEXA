FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY apps/api/pyproject.toml ./apps/api/pyproject.toml
COPY apps/worker/pyproject.toml ./apps/worker/pyproject.toml
RUN pip install --no-cache-dir --upgrade pip \
  && pip install --no-cache-dir ./apps/api ./apps/worker

COPY apps/api ./apps/api
COPY apps/worker ./apps/worker

WORKDIR /app/apps/worker

CMD ["python", "-m", "worker_app.main"]

