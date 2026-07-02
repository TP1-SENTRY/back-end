variable "aws_region" {
  description = "AWS region to deploy into"
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Project name prefix for resources"
  type        = string
  default     = "sentry-tp2"
}

variable "db_username" {
  description = "DB username (will be stored in Secrets Manager)"
  type        = string
  default     = "sentry_user"
}

variable "db_name" {
  description = "Database name"
  type        = string
  default     = "sentrydb"
}

variable "db_engine" {
  description = "DB engine"
  type        = string
  default     = "postgres"
}

variable "db_instance_class" {
  description = "RDS instance class"
  type        = string
  default     = "db.t4g.micro"
}

variable "db_allocated_storage" {
  description = "RDS allocated storage in GB"
  type        = number
  default     = 20
}

variable "db_backup_retention" {
  description = "RDS backup retention period in days"
  type        = number
  default     = 0
}

variable "db_skip_final_snapshot" {
  description = "Skip final snapshot on RDS destroy (dev only)"
  type        = bool
  default     = true
}

variable "task_cpu" {
  description = "ECS Fargate task CPU units (512 = 0.5 vCPU)"
  type        = string
  default     = "512"
}

variable "task_memory" {
  description = "ECS Fargate task memory in MB (2048 = 2 GB)"
  type        = string
  default     = "2048"
}

variable "firebase_project_id" {
  description = "Firebase project ID for token verification"
  type        = string
  default     = "sentry-mobile-57575"
}

variable "secret_key" {
  description = "Django/FastAPI secret key (auto-generated if empty)"
  type        = string
  sensitive   = true
  default     = ""
}

variable "asg_min" {
  description = "Minimum ECS tasks for auto-scaling"
  type        = number
  default     = 1
}

variable "asg_max" {
  description = "Maximum ECS tasks for auto-scaling"
  type        = number
  default     = 3
}
