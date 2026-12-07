resource "aws_s3_bucket" "anchor" { bucket = "quest-bridge-anchor" }
resource "aws_s3_bucket" "span" {
  bucket     = "quest-bridge-next"
  depends_on = [aws_s3_bucket.anchor]
  lifecycle {
    prevent_destroy = true
    ignore_changes  = [bucket]
  }
}
