variable "bucket_name" { type = string }
locals { labels = { Guild = "Wayfinders", Place = "Square" } }
resource "aws_s3_bucket" "sign" {
  bucket = var.bucket_name
  tags   = { Guild = "Wayfinders", Place = "Square" }
}
output "bucket_name" { value = aws_s3_bucket.sign.bucket }
