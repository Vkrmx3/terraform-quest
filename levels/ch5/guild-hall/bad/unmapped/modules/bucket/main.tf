variable "hall" { type = string }
resource "aws_s3_bucket" "hall" { bucket = var.hall }
