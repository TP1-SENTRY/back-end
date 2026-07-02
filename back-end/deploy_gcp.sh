#!/usr/bin/env bash
set -euo pipefail

echo "Script para desplegar el backend en Google Cloud Run (GRATIS)"

PROJECT_ID="${PROJECT_ID:-}"
SERVICE_NAME="${SERVICE_NAME:-sentry-backend}"
REGION="${REGION:-us-central1}"
DATABASE_URL="${DATABASE_URL:-}"

if [ -z "$PROJECT_ID" ]; then
  echo "ERROR: Define PROJECT_ID (tu Google Cloud Project ID)"
  echo "Ejemplo: export PROJECT_ID=mi-proyecto-123456"
  exit 1
fi

if [ -z "$DATABASE_URL" ]; then
  echo "ERROR: Define DATABASE_URL (PostgreSQL connection string)"
  echo "Ejemplo: export DATABASE_URL=postgresql://user:pass@host:5432/db"
  exit 1
fi

echo "Desplegando a Google Cloud Run..."
echo "Proyecto: $PROJECT_ID"
echo "Servicio: $SERVICE_NAME"
echo "Región: $REGION"

gcloud run deploy "$SERVICE_NAME" \
  --source . \
  --platform managed \
  --region "$REGION" \
  --project "$PROJECT_ID" \
  --allow-unauthenticated \
  --set-env-vars="DATABASE_URL=$DATABASE_URL,ENV=production" \
  --memory 512Mi \
  --cpu 1 \
  --timeout 3600 \
  --max-instances 10

echo "✓ Deploy completado"
echo "URL del servicio:"
gcloud run services describe "$SERVICE_NAME" \
  --platform managed \
  --region "$REGION" \
  --project "$PROJECT_ID" \
  --format 'value(status.url)'
