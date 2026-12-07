variable "bucket_name" { type = string }
locals {
  name   = "village-signposts"
  labels = { Guild = "Wayfinders", Place = "Square" }
}
resource "aws_s3_bucket" "sign" {
  bucket = local.name
  tags   = local.labels
}
output "bucket_name" { value = aws_s3_bucket.sign.bucket }
