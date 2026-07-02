# Multi-stage build, CPU-only (Fargate has no GPU) to keep the image ~1.5-2 GB
# instead of ~7 GB with the default CUDA-enabled torch wheels.

# Stage 1: Builder — install everything into an isolated venv
FROM python:3.11-slim AS builder

ENV PYTHONUNBUFFERED=1

# Build deps for any packages that need compilation
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       build-essential \
       gcc \
       g++ \
       libssl-dev \
    && rm -rf /var/lib/apt/lists/*

# Isolated virtualenv we can copy wholesale into the runtime stage
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

WORKDIR /build
COPY requirements.txt .

RUN pip install --upgrade pip setuptools wheel \
    # CPU-only torch/torchvision FIRST, from the PyTorch CPU index, so that
    # ultralytics (installed next) reuses it instead of pulling CUDA builds.
    && pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch torchvision \
    && pip install --no-cache-dir -r requirements.txt

# Stage 2: Runtime — clean image, no build tools, just the venv + app
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV YOLO_CONFIG_DIR=/tmp/Ultralytics
ENV PATH="/opt/venv/bin:$PATH"

# Only runtime system libs needed by opencv/ffmpeg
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

# Copy the ready-to-run virtualenv from the builder
COPY --from=builder /opt/venv /opt/venv

WORKDIR /app

# Copy application code (model.pt is baked in via the .dockerignore exception)
COPY . /app

# Ensure uploads directory exists (used only when S3 is not configured)
RUN mkdir -p /app/uploads

EXPOSE 8000

# Single Gunicorn worker to keep memory low; longer timeout for model load
CMD ["gunicorn", "-w", "1", "-k", "uvicorn.workers.UvicornWorker", "app.main:app", "--bind", "0.0.0.0:8000", "--timeout", "120"]
