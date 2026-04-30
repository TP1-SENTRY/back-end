# Multi-stage build to reduce image size (~1-2 GB instead of 8-10 GB)
# Stage 1: Builder
FROM python:3.11-slim as builder

ENV PYTHONUNBUFFERED=1

# Install build dependencies (minimal set)
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       build-essential \
       gcc \
       g++ \
       libssl-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /build

# Copy requirements and install wheels
COPY requirements.txt .
RUN pip install --upgrade pip setuptools wheel \
    && pip wheel --no-cache-dir --no-deps --wheel-dir /build/wheels -r requirements.txt

# Stage 2: Runtime (minimal, no build tools)
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV YOLO_CONFIG_DIR=/tmp/Ultralytics

# Install only runtime dependencies (no build tools, no CUDA)
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       ffmpeg \
       libgl1 \
       libglib2.0-0 \
       libsm6 \
       libxrender1 \
       libxext6 \
       libgomp1 \
    && rm -rf /var/lib/apt/lists/* /tmp/* /var/tmp/*

WORKDIR /app

# Copy wheels from builder
COPY --from=builder /build/wheels /wheels

# Install from wheels (faster, no compilation in runtime)
COPY requirements.txt .
RUN pip install --upgrade pip setuptools \
    && pip install --no-cache /wheels/* \
    && rm -rf /wheels

# Copy application code
COPY . /app

# Ensure uploads directory exists
RUN mkdir -p /app/uploads

EXPOSE 8000

# Use a single Gunicorn worker to keep memory usage low on Railway
CMD ["gunicorn", "-w", "1", "-k", "uvicorn.workers.UvicornWorker", "app.main:app", "--bind", "0.0.0.0:8000", "--timeout", "60"]
