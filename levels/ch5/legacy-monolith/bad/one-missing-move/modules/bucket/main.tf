variable "records" { type = string }
variable "assets" { type = string }

resource "aws_s3_bucket" "records" { bucket = var.records }
resource "aws_s3_bucket" "assets" { bucket = var.assets }
