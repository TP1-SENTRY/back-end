resource "aws_db_subnet_group" "default" {
  name        = "${var.project_name}-db-subnet"
  description = "Subnet group for Sentry RDS in default VPC"
  subnet_ids  = data.aws_subnets.default.ids
}

resource "aws_db_parameter_group" "postgres" {
  name   = "${var.project_name}-pg15"
  family = "postgres15"

  parameter {
    name  = "log_statement"
    value = "ddl"
  }
}

resource "aws_db_instance" "postgres" {
  identifier     = "${var.project_name}-db"
  engine         = "postgres"
  engine_version = "15.7"
  instance_class = var.db_instance_class

  allocated_storage     = var.db_allocated_storage
  storage_type          = "gp2"
  max_allocated_storage = 0

  db_name  = var.db_name
  username = var.db_username
  password = random_password.db_password.result

  db_subnet_group_name   = aws_db_subnet_group.default.name
  parameter_group_name   = aws_db_parameter_group.postgres.name
  vpc_security_group_ids = [aws_security_group.rds.id]

  backup_retention_period = var.db_backup_retention
  backup_window           = "03:00-04:00"
  maintenance_window      = "sun:04:00-sun:05:00"

  auto_minor_version_upgrade = true
  skip_final_snapshot        = var.db_skip_final_snapshot
  deletion_protection        = false

  tags = {
    Name    = "${var.project_name}-db"
    Project = var.project_name
  }
}
