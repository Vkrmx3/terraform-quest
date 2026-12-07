variable "bucket_name" { type = string }
locals { labels = { Guild = "Wayfinders", Place = "Square" } }
resource "aws_s3_bucket" "sign" {
  bucket = "village-signposts"
  tags   = local.labels
}
output "bucket_name" { value = aws_s3_bucket.sign.bucket }
