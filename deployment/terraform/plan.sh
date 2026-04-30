#!/usr/bin/env bash
set -euo pipefail

echo "Inicializando Terraform (solo init + plan)."
cd "$(dirname "$0")"
terraform init
terraform plan -out plan.tfplan
echo "Plan guardado en plan.tfplan. Revisa con: terraform show plan.tfplan"
