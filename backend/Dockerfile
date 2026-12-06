FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    g++ \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir --timeout 120 --retries 10 --upgrade pip setuptools wheel

COPY requirements.txt .
RUN pip install --no-cache-dir --timeout 300 --retries 10 -r requirements.txt

# torch устанавливается отдельно с официального индекса PyTorch
RUN pip install --no-cache-dir --timeout 300 --retries 10 torch --index-url https://download.pytorch.org/whl/cpu

COPY . .

# Непривилегированный пользователь для production-запуска.
# В development контейнер стартует от root (удобно для bind-mount ./backend),
# в production docker-compose.prod.yml задаёт `user: "app"`.
RUN addgroup --system app && adduser --system --ingroup app app \
    && mkdir -p /app/uploads/avatars \
    && chown -R app:app /app

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
