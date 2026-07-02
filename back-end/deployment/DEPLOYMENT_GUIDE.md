# Guía de despliegue completo: Backend Sentry a AWS

Este documento centraliza todos los pasos para desplegar el backend a AWS sin incurrir en costos accidentales.

## Arquitectura propuesta

- **ECR**: almacena la imagen Docker del backend
- **S3**: almacena uploads
- **Secrets Manager**: guarda credenciales de BD
- **ECS Fargate**: corre el servicio backend (sin servidores)
- **RDS (Postgres)**: base de datos (opcional, comentada en Terraform)
- **ALB**: load balancer para exponer el servicio

## Flujo de despliegue (paso a paso)

### Fase 0: Preparar credenciales AWS (solo hacer una vez)

```bash
# Instala AWS CLI si no lo tienes
# https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html

# Configura tus credenciales de AWS (pide a tu cuenta de AWS las access key ID / secret)
aws configure
# Te pedirá: 
# - AWS Access Key ID: [pega aquí]
# - AWS Secret Access Key: [pega aquí]
# - Default region: us-east-1
# - Default output format: json
```

### Fase 1: Revisar el plan de infraestructura (solo lectura, sin costos)

```bash
cd deployment/terraform

# Inicializa Terraform (sin crear nada)
terraform init

# Revisa qué recursos se crearían (solo lectura)
terraform plan -out plan.tfplan

# Visualiza el plan
terraform show plan.tfplan
```

Si está todo bien, continúa con la Fase 2. Si algo no te gusta, edita `variables.tf` o archivos `.tf` y repite `terraform plan`.

### Fase 2: Crear infraestructura base (ECR, S3, Secrets, ECS cluster)

**ADVERTENCIA**: Este paso crea recursos en AWS y puede generar costos pequeños (principalmente por ECR y S3). Revisa los cargos en la consola de AWS.

```bash
cd deployment/terraform

# Aplicar Terraform (esto SÍ crea los recursos)
./apply.sh
# O manualmente:
terraform apply

# Al terminar, obtén los outputs (URLs necesarias)
terraform output
# Guarda especialmente: ecr_repository_url
```

### Fase 3: Crear repositorio ECR (si no lo hizo Terraform)

Si prefieres crear el repo manualmente:

```bash
cd deployment

# Script seguro (pide confirmación)
export REPO_NAME=sentry-tp2-backend
export AWS_REGION=us-east-1
./create_ecr_repo.sh
```

### Fase 4: Construir y subir imagen Docker a ECR

```bash
cd deployment

# Define el URI del repo ECR (obtenido en Fase 2 o 3)
export ECR_REPO_URI=123456789012.dkr.ecr.us-east-1.amazonaws.com/sentry-tp2-backend
export IMAGE_TAG=latest
export AWS_REGION=us-east-1

# Construye y sube (requiere Docker corriendo)
./docker_build_push.sh
```

### Fase 5: Registrar definición de tarea ECS

```bash
cd deployment

# Edita ecs_task_def_example.json:
# - Reemplaza REPLACE_WITH_ECR_REPO_URI con tu ECR URI
# - Reemplaza REPLACE_WITH_ECS_TASK_EXECUTION_ROLE_ARN con tu rol ARN

# Luego registra la tarea:
./register_ecs_task.sh
```

### Fase 6: Crear servicio ECS y exponerlo con ALB (manual o Terraform)

Actualmente esto no está automatizado. Pasos básicos:

1. Crea un ALB (Application Load Balancer) en la consola o con `aws elbv2`
2. Crea un target group que apunte al puerto 8000
3. Crea el servicio ECS con `aws ecs create-service` o consola:
   - Cluster: `sentry-tp2-cluster` (creado en Fase 2)
   - Task Definition: `sentry-tp2-backend-task` (registrada en Fase 5)
   - Launch type: FARGATE
   - VPC / Subnets: tu VPC
   - Security group: permite puerto 8000 (inbound) desde ALB

### Fase 7: Obtener URL del backend

Una vez el servicio esté en RUNNING:

```bash
# Obtén la IP o DNS del ALB
aws elbv2 describe-load-balancers --names sentry-tp2-alb --region us-east-1 --query 'LoadBalancers[0].DNSName'

# O ve a AWS Console > EC2 > Load Balancers
```

La URL será: `http://<DNS_DEL_ALB>:8000`

## Cómo destruir todo (y evitar costos)

**Si terminas de probar y quieres destruir los recursos:**

```bash
cd deployment/terraform

# Destroy con confirmación
./destroy.sh
# O manualmente:
terraform destroy
```

## Notas de costos y Free Tier

- **ECR**: primeros 500 MB/mes gratis en Free Tier (después ~$0.10/GB)
- **ECS Fargate**: primeros 20 millones de vCPU-segundos/mes gratis (después ~$0.04365 por vCPU-hora)
- **S3**: primeros 5 GB gratis (después ~$0.023/GB)
- **RDS**: 750 horas/mes de db.t3.micro gratis (si creas RDS)

**Recomendación**: primero haz el `plan` y revisa; luego haz `apply` solo cuando estés seguro. Si no usas los recursos, destruyelos con `destroy.sh`.

## Configurar Flutter para usar el backend

Ver [../../../Sentry_mobile/lib/services/api_service.dart](../../../Sentry_mobile/lib/services/api_service.dart) y actualizar la URL del backend.

---

Si algo falla, revisa los logs:

```bash
# Logs de ECS
aws ecs describe-tasks --cluster sentry-tp2-cluster --tasks <task-arn> --region us-east-1

# Logs de ECR push
docker push <repo-uri>

# Logs de Terraform
terraform show plan.tfplan
```
