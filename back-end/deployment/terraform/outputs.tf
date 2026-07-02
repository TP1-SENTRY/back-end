output "ecr_repository_url" {
  description = "ECR repository URL for backend image"
  value       = aws_ecr_repository.backend.repository_url
}

output "s3_uploads_bucket" {
  description = "S3 bucket name for uploads"
  value       = aws_s3_bucket.uploads.bucket
}

output "secrets_db_arn" {
  description = "Secrets Manager ARN storing DB credentials"
  value       = aws_secretsmanager_secret.db_credentials.arn
}

output "ecs_cluster_name" {
  description = "ECS cluster name"
  value       = aws_ecs_cluster.cluster.name
}

output "alb_dns_name" {
  description = "ALB DNS name (HTTP endpoint)"
  value       = aws_lb.backend.dns_name
}

output "alb_zone_id" {
  description = "ALB Route53 hosted zone ID (for CNAME/Alias records)"
  value       = aws_lb.backend.zone_id
}

output "rds_endpoint" {
  description = "RDS PostgreSQL endpoint (host:port)"
  value       = aws_db_instance.postgres.address
}

output "rds_port" {
  description = "RDS PostgreSQL port"
  value       = aws_db_instance.postgres.port
}

output "rds_database_name" {
  description = "RDS database name"
  value       = aws_db_instance.postgres.db_name
}

output "ecs_execution_role_arn" {
  description = "ECS execution role ARN"
  value       = aws_iam_role.ecs_execution.arn
}

output "ecs_task_role_arn" {
  description = "ECS task role ARN"
  value       = aws_iam_role.ecs_task.arn
}

output "security_group_alb_id" {
  description = "ALB security group ID"
  value       = aws_security_group.alb.id
}

output "security_group_ecs_id" {
  description = "ECS security group ID"
  value       = aws_security_group.ecs.id
}

output "security_group_rds_id" {
  description = "RDS security group ID"
  value       = aws_security_group.rds.id
}

output "endpoint_url" {
  description = "Application HTTP endpoint"
  value       = "http://${aws_lb.backend.dns_name}"
}

output "monitoring_dashboard" {
  description = "CloudWatch dashboard name"
  value       = aws_cloudwatch_dashboard.main.dashboard_name
}

output "auto_scaling_min" {
  description = "Auto-scaling minimum tasks"
  value       = var.asg_min
}

output "auto_scaling_max" {
  description = "Auto-scaling maximum tasks"
  value       = var.asg_max
}
