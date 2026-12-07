variable "bucket_name" {
  type = string
}

locals {
  marks = { Ward = "Road" }
}

resource "aws_s3_bucket" "well" {
  bucket = var.bucket_name
  tags   = local.marks
}

output "bucket_name" {
  value = aws_s3_bucket.well.bucket
}
