FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    SPACY_MODEL=en_core_web_md

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential pkg-config libcairo2-dev tesseract-ocr \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN python manage.py collectstatic --noinput

CMD ["sh", "-c", "python manage.py migrate --noinput && gunicorn FYP.wsgi --bind 0.0.0.0:${PORT:-10000} --workers 1 --threads 2 --timeout 120"]
