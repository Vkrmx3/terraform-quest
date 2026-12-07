resource "aws_s3_bucket" "anchor" { bucket = "quest-bridge-anchor" }
resource "aws_s3_bucket" "span" {
  bucket = "quest-bridge-live"
  lifecycle {
    prevent_destroy = true
  }
}
