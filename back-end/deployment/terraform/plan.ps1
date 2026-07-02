Write-Host "=========================================="
Write-Host "  Sentry TP2 — Terraform Plan"
Write-Host "=========================================="
Write-Host ""

Set-Location $PSScriptRoot
terraform init
if ($?) { terraform plan -out plan.tfplan }

Write-Host ""
Write-Host "Plan guardado en plan.tfplan."
Write-Host "Revisa con: terraform show plan.tfplan"
