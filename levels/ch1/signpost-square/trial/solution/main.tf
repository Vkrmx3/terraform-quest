variable "bucket_name" { type = string }

locals {
  markers = { Guild = "Wayfinders", Place = "Square" }
}

resource "aws_s3_bucket" "sign" {
  bucket = var.bucket_name
  tags   = local.markers
}

output "bucket_name" { value = aws_s3_bucket.sign.bucket }
output "legend" { value = aws_s3_bucket.sign.tags }
