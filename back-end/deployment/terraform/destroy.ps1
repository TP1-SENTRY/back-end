Write-Host "=========================================="
Write-Host "  Sentry TP2 — Terraform Destroy"
Write-Host "=========================================="
Write-Host "ATENCIÓN: Esto destruirá TODOS los recursos creados por Terraform."
Write-Host ""
$confirm = Read-Host "¿Estás seguro? Type 'DESTROY' to continue"
if ($confirm -ne "DESTROY") {
    Write-Host "Aborted by user."
    exit 1
}

Set-Location $PSScriptRoot
terraform init
if ($?) { terraform destroy -auto-approve }

Write-Host ""
Write-Host "Destroy completado."
