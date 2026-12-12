FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FLASK_ENV=production

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libjpeg62-turbo \
    zlib1g \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

COPY backend ./backend
COPY ml ./ml
COPY scripts ./scripts

RUN mkdir -p /app/instance/uploads

EXPOSE 5000

CMD ["sh", "-c", "cd backend && flask --app run.py db upgrade && exec gunicorn --bind 0.0.0.0:${PORT:-5000} --workers 2 --timeout 60 run:app"]
