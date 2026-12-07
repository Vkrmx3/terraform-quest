variable "bucket_name" {
  type        = string
  description = "Destination supplied by the road keeper."
  default     = "fallback-signpost"
}

locals {
  markers = {
    Guild = "Wayfinders"
    Place = "Square"
  }
}

resource "aws_s3_bucket" "sign" {
  bucket = var.bucket_name
  tags   = local.markers
}

output "bucket_name" {
  value = aws_s3_bucket.sign.bucket
}
