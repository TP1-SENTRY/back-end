# Terraform deployment (NO APLICAR AUTOMÁTICAMENTE)

Estos archivos Terraform describen una infraestructura sugerida en AWS para el backend:

- `ECR` para almacenar la imagen Docker
- `S3` para uploads
- `Secrets Manager` para credenciales
- `ECS Cluster` (placeholder) para correr servicios Fargate

IMPORTANTE:
- Estos archivos NO deben aplicarse automáticamente desde este repo. Ejecutar `terraform apply` creará recursos que pueden generar costos.
- Primero ejecutar `terraform init` y `terraform plan` para revisar los cambios.
- Revisa `variables.tf` y rellena los valores sensibles (o usa `terraform.tfvars`).

Comandos seguros de ejemplo:

```bash
cd deployment/terraform
terraform init
terraform plan -out plan.tfplan
terraform show plan.tfplan
```

Si decides aplicar, sigue las instrucciones en `apply.sh` (requiere confirmación manual).
