/*
 Example ECS/Fargate task and service (commented) — review and enable when ready.

 - You will need to push an image to ECR and set the image URL in the task definition.
 - Configure VPC/subnets/security group for networking before enabling.
*/

# provider, cluster already defined in main.tf

# Example IAM role for task execution (uncomment to use)
# resource "aws_iam_role" "ecs_task_execution" {
#   name = "${var.project_name}-ecs-exec-role"
#   assume_role_policy = data.aws_iam_policy_document.ecs_task_assume_role.json
# }

# Example ECS Task Definition (replace image)
# resource "aws_ecs_task_definition" "backend_task" {
#   family                   = "${var.project_name}-task"
#   network_mode             = "awsvpc"
#   requires_compatibilities = ["FARGATE"]
#   cpu                      = "1024"
#   memory                   = "2048"
#   execution_role_arn       = aws_iam_role.ecs_task_execution.arn
#   container_definitions    = jsonencode([
#     {
#       name      = "backend"
#       image     = "${aws_ecr_repository.backend.repository_url}:latest"
#       cpu       = 512
#       memory    = 1024
#       essential = true
#       portMappings = [{ containerPort = 8000 protocol = "tcp" }]
#       environment = [
#         { name = "DATABASE_SECRET_ARN" value = aws_secretsmanager_secret.db_credentials.arn }
#       ]
#     }
#   ])
# }
