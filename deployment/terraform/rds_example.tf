/*
 Example RDS (Postgres) resource — commented to avoid accidental cost generation.

 To enable:
  - provide a VPC and subnet_group
  - set appropriate `instance_class` and storage
  - consider using `aws_db_instance` or `aws_rds_cluster` for Aurora
*/

# resource "aws_db_subnet_group" "db_subnet_group" {
#   name       = "${var.project_name}-db-subnet"
#   subnet_ids = ["subnet-xxxx", "subnet-yyyy"]
# }

# resource "aws_db_instance" "postgres" {
#   allocated_storage    = 20
#   engine               = "postgres"
#   engine_version       = "15"
#   instance_class       = "db.t3.micro"
#   name                 = var.db_name
#   username             = var.db_username
#   password             = random_password.db_password.result
#   db_subnet_group_name = aws_db_subnet_group.db_subnet_group.name
#   skip_final_snapshot  = true
# }
