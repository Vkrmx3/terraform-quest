# The keeper supplies bucket_name. Add the tag map and the output.
variable "bucket_name" {
  type = string
}

resource "aws_s3_bucket" "sign" {
  bucket = var.bucket_name
}
