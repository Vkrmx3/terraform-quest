variable "name" {
  type        = string
  description = "Bucket name printed on the kit."
}

variable "guild" {
  type        = string
  description = "Guild that owns this kit."
}

resource "aws_s3_bucket" "kit" {
  bucket = var.name
  tags   = { Guild = var.guild }
}

output "bucket_name" {
  value = aws_s3_bucket.kit.bucket
}
