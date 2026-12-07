variable "bucket_name" {
  type = string
}

resource "aws_s3_bucket" "well" {
  bucket = var.bucket_nam
}
