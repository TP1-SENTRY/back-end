Write-Host "=========================================="
Write-Host "  Sentry TP2 — Terraform Apply"
Write-Host "=========================================="
Write-Host ""
$confirm = Read-Host "¿Estás seguro de que quieres aplicar y crear recursos en AWS? Type 'YES' to continue"
if ($confirm -ne "YES") {
    Write-Host "Aborted by user."
    exit 1
}

Set-Location $PSScriptRoot
terraform init
if ($?) { terraform apply -auto-approve }

if ($?) {
    Write-Host ""
    Write-Host "=========================================="
    Write-Host "  Apply completado. Outputs:"
    Write-Host "=========================================="
    terraform output
}
