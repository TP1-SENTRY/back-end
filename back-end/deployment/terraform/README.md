# Sentry TP2 — Infraestructura AWS (Terraform)

Este directorio contiene la configuración completa de Terraform para desplegar el
backend de Sentry TP2 en AWS usando ECS Fargate + RDS + ALB.

## Recursos que crea

| Recurso                  | Descripción                                       |
|--------------------------|---------------------------------------------------|
| ECR                      | Repositorio de imagen Docker                      |
| S3                       | Bucket para uploads (fotos, videos)               |
| Secrets Manager          | Credenciales de base de datos + secret_key        |
| CloudWatch Log Group     | Logs del contenedor (retención 7 días)            |
| IAM Roles                | `sentry-ecs-execution-role` y `sentry-ecs-task-role` |
| Security Groups          | ALB → ECS → RDS (3-tier)                         |
| RDS PostgreSQL           | db.t4g.micro, 20GB, en VPC default                |
| Application Load Balancer| HTTP en puerto 80, health check en `/health`      |
| ECS Cluster + Service    | Fargate 0.5vCPU/2GB, 1 tarea                      |

## Requisitos

- Terraform >= 1.0
- AWS CLI configurado con credenciales que tengan los permisos del `sentry-deployer-policy`
- Una imagen Docker subida a ECR (`make docker-push` o `docker_build_push.sh`)

## Uso

```powershell
cd deployment/terraform

# 1. Revisar el plan
.\plan.ps1

# 2. Aplicar (requiere confirmación manual "YES")
.\apply.ps1

# 3. Ver outputs
terraform output
```

## Variables principales

| Variable                | Default              | Descripción                              |
|-------------------------|----------------------|------------------------------------------|
| `aws_region`            | `us-east-1`          | Región AWS                               |
| `project_name`          | `sentry-tp2`         | Prefijo para naming de recursos          |
| `db_instance_class`     | `db.t4g.micro`       | Clase de instancia RDS                   |
| `db_allocated_storage`  | `20`                 | Almacenamiento RDS en GB                 |
| `task_cpu`              | `512`                | CPU de Fargate (512 = 0.5 vCPU)         |
| `task_memory`           | `2048`               | Memoria de Fargate en MB                 |
| `firebase_project_id`   | `sentry-mobile-57575`| Project ID para verificar tokens Firebase|

Se pueden sobreescribir en `terraform.tfvars` o vía `-var`.

## FCM Push (Firebase Cloud Messaging)

La verificación de tokens Firebase funciona sin service account (usa llaves públicas
de Google/JWKS). Sin embargo, el envío de push notifications (`messaging.send()`)
**sí requiere** un service account de Firebase.

Para activar los push:
1. Generar service account en Firebase Console → Project Settings → Service Accounts
2. Subir el JSON a Secrets Manager o codificarlo como variable de entorno
3. Actualizar el task definition para referenciar el secreto como `FIREBASE_SERVICE_ACCOUNT`

Sin esto, la API funciona correctamente pero los push no se enviarán (el error está
manejado internamente, no afecta al resto).

## Destruir

```bash
./destroy.sh
```

⚠️ Esto eliminará RDS, ALB, ECS service, roles, security groups, etc.
