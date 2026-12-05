FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app:/app/backend

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

COPY backend /app/backend
COPY ai_engine /app/ai_engine
COPY demo /app/demo

RUN mkdir -p /app/ai_engine/ml/artifacts /app/generated_reports

EXPOSE 8000

CMD ["sh", "-c", "python /app/demo/bootstrap.py && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
