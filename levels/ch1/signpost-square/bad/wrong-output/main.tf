variable "bucket_name" { type = string }
locals { labels = { Guild = "Wayfinders", Place = "Square" } }
resource "aws_s3_bucket" "sign" {
  bucket = var.bucket_name
  tags   = local.labels
}
output "bucket_name" { value = "road-shed" }
