#!/usr/bin/env bash
set -euo pipefail

echo "Este script ejecuta 'terraform apply' SOLO si confirmas. No hay ejecución automática."
cd "$(dirname "$0")"

read -p "¿Estás seguro de que quieres aplicar y crear recursos en AWS? Type 'YES' to continue: " CONFIRM
if [ "$CONFIRM" != "YES" ]; then
  echo "Aborted by user."
  exit 1
fi

terraform init
terraform apply
