FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

COPY shared ./shared
COPY database ./database
COPY rag ./rag
COPY agents ./agents
COPY backend ./backend
COPY tests/evaluation ./tests/evaluation
COPY dataset/CargoMind_Sample_Dataset ./dataset/CargoMind_Sample_Dataset

EXPOSE 8000

CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
