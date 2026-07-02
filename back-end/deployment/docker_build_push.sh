#!/usr/bin/env bash
set -euo pipefail

echo "Script seguro para construir y subir imagen Docker a ECR. NO ejecuta nada automáticamente sin vars."

# Configura la variable ECR_REPO_URI (ej: 123456789012.dkr.ecr.us-east-1.amazonaws.com/sentry-tp2-backend)
ECR_REPO_URI="${ECR_REPO_URI:-}"
IMAGE_TAG="${IMAGE_TAG:-latest}"
AWS_REGION="${AWS_REGION:-us-east-1}"

if [ -z "$ECR_REPO_URI" ]; then
  echo "ERROR: Define la variable de entorno ECR_REPO_URI con el repo ECR (no se modifica nada)."
  echo "Ejemplo: export ECR_REPO_URI=123456789012.dkr.ecr.us-east-1.amazonaws.com/sentry-tp2-backend"
  exit 1
fi

echo "Construyendo imagen: $ECR_REPO_URI:$IMAGE_TAG"
docker build -t "$ECR_REPO_URI:$IMAGE_TAG" ..

echo "Iniciando login en ECR (requiere AWS CLI configurado con credenciales)."
aws ecr get-login-password --region "$AWS_REGION" | docker login --username AWS --password-stdin "$(echo $ECR_REPO_URI | cut -d'/' -f1)"

echo "Pusheando imagen a ECR"
docker push "$ECR_REPO_URI:$IMAGE_TAG"

echo "Listo: $ECR_REPO_URI:$IMAGE_TAG"
