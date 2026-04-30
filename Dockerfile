FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1

# Install system dependencies required by OpenCV/ultralytics and common packages
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       build-essential \
       gcc \
       ffmpeg \
       libgl1 \
       libglib2.0-0 \
       libsm6 \
       libxrender1 \
       libxext6 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy dependency manifest first to leverage Docker cache
COPY requirements.txt /app/requirements.txt

# Install Python dependencies
RUN pip install --upgrade pip setuptools wheel \
    && pip install -r /app/requirements.txt

# Copy application code
COPY . /app

# Ensure uploads directory exists
RUN mkdir -p /app/uploads

EXPOSE 8000

# Use Uvicorn as entrypoint. For production you may switch to Gunicorn+Uvicorn workers.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
