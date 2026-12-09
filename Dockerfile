# ── Бэкенд (FastAPI) образы ──
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Алдымен тек requirements.txt көшіреміз — қабат кэштеледі, код өзгерсе pip install қайта орындалмайды
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Бэкенд коды
COPY app/ ./app/

# Дерекқор файлы сақталатын қалта (docker-compose-та том ретінде қосылады)
RUN mkdir -p /data
ENV DATABASE_URL=sqlite:////data/hotel.db

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
