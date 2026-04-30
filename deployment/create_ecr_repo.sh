#!/usr/bin/env bash
set -euo pipefail

echo "Script para crear un repositorio ECR. NO crea nada sin confirmación explícita."

REPO_NAME="${REPO_NAME:-sentry-tp2-backend}"
AWS_REGION="${AWS_REGION:-us-east-1}"

read -p "¿Crear el repo ECR '$REPO_NAME' en '$AWS_REGION'? Type 'YES' to continue: " CONFIRM
if [ "$CONFIRM" != "YES" ]; then
  echo "Aborted by user."
  exit 1
fi

echo "Creando repositorio ECR: $REPO_NAME en $AWS_REGION"
REPO_URI=$(aws ecr create-repository \
  --repository-name "$REPO_NAME" \
  --region "$AWS_REGION" \
  --query 'repository.repositoryUri' \
  --output text)

echo "✓ Repo creado exitosamente"
echo "ECR Repository URI: $REPO_URI"
echo "Guarda este URI para usarlo en docker_build_push.sh"
