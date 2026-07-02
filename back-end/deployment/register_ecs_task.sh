#!/usr/bin/env bash
set -euo pipefail

echo "Script para registrar la definición de tarea ECS. NO ejecuta nada sin confirmación."

TASK_DEF_FILE="${TASK_DEF_FILE:-ecs_task_def_example.json}"
AWS_REGION="${AWS_REGION:-us-east-1}"

if [ ! -f "$TASK_DEF_FILE" ]; then
  echo "ERROR: Archivo $TASK_DEF_FILE no encontrado."
  echo "Edita ecs_task_def_example.json con tu ECR_REPO_URI y ECS_TASK_EXECUTION_ROLE_ARN antes de ejecutar este script."
  exit 1
fi

echo "Archivo encontrado: $TASK_DEF_FILE"
echo "Revisa el contenido y asegúrate de que REPLACE_WITH_* esté reemplazado antes de continuar."
read -p "¿Registrar la definición de tarea? Type 'YES' to continue: " CONFIRM
if [ "$CONFIRM" != "YES" ]; then
  echo "Aborted by user."
  exit 1
fi

echo "Registrando definición de tarea en ECS..."
aws ecs register-task-definition \
  --cli-input-json file://"$TASK_DEF_FILE" \
  --region "$AWS_REGION"

echo "✓ Tarea registrada exitosamente"
