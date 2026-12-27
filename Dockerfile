# Stage 1: Build React Frontend
FROM node:22-alpine AS frontend-build
WORKDIR /frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# Stage 2: FastAPI Backend + Tesseract OCR + Built Frontend
FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    poppler-utils \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY api/ ./api/
COPY ocr/ ./ocr/
COPY ner/ ./ner/
COPY utils/ ./utils/
COPY pipeline/ ./pipeline/
COPY models/ ./models/
COPY samples/ ./samples/
COPY --from=frontend-build /frontend/dist ./frontend/dist

ENV APP_ENV=production
ENV DATABASE_PATH=/app/storage/vericlause.db
RUN mkdir -p /app/storage

EXPOSE 8000

CMD ["uvicorn", "api.app:app", "--host", "0.0.0.0", "--port", "8000"]
