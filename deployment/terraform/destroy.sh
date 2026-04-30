#!/usr/bin/env bash
set -euo pipefail

echo "Este script ejecuta 'terraform destroy' SOLO si confirmas. No hay ejecución automática."
cd "$(dirname "$0")"

read -p "¿Estás seguro de que quieres destruir los recursos en AWS? Type 'DESTROY' to continue: " CONFIRM
if [ "$CONFIRM" != "DESTROY" ]; then
  echo "Aborted by user."
  exit 1
fi

terraform init
terraform destroy
