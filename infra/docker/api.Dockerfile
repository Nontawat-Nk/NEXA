FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY apps/api/pyproject.toml ./apps/api/pyproject.toml
RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir ./apps/api

COPY apps/api ./apps/api
COPY infra/sql ./infra/sql

WORKDIR /app/apps/api

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

