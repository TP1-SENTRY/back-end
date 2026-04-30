Construir y subir imagen Docker a ECR (instrucciones)

Este README explica cómo construir y subir la imagen del backend a ECR usando el script `docker_build_push.sh`.

1) Prerrequisitos
- AWS CLI instalado y configurado con `aws configure` (credenciales que tengan permisos para ECR).
- Docker instalado y corriendo.
- Tener el repo ECR creado o usar el provisto por Terraform (ver `deployment/terraform` outputs).

2) Obtener el ECR repository URI
- Si usaste Terraform, puedes obtenerlo con:

```bash
cd deployment/terraform
terraform output ecr_repository_url
```

- Alternativamente crea un repo en la consola AWS o con `aws ecr create-repository`.

3) Usar el script (ejemplo seguro)

```bash
# en mac/linux
export ECR_REPO_URI=123456789012.dkr.ecr.us-east-1.amazonaws.com/sentry-tp2-backend
export IMAGE_TAG=latest
export AWS_REGION=us-east-1
cd back-end/deployment
./docker_build_push.sh
```

Notas de seguridad y costos:
- El script no crea recursos AWS; asume que el repo ECR existe y que tus credenciales pueden push.
- No ejecutes `apply.sh` de Terraform salvo que estés listo para crear recursos en AWS.

Si quieres, genero también un script para crear el repo ECR (solo crear, no ejecutar).
