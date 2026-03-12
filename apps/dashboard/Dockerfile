FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY apps/dashboard/pyproject.toml /app/pyproject.toml
COPY apps/dashboard/README.md /app/README.md
COPY apps/dashboard/dashboard_app /app/dashboard_app

RUN python -m pip install --upgrade pip && \
    pip install --no-cache-dir -e .

EXPOSE 8501

CMD ["streamlit", "run", "dashboard_app/Home.py", "--server.address=0.0.0.0", "--server.port=8501"]
