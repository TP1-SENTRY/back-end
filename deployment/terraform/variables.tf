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
