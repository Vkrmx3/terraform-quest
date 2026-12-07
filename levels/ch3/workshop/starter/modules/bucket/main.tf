# This prototype makes a bucket but doesn't yet mark the guild or return the bucket name.
variable "name" {
  type = string
}

variable "guild" {
  type = string
}

resource "aws_s3_bucket" "kit" {
  bucket = var.name
}
