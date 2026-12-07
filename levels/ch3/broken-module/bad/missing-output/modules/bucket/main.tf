# The input types have been corrected; the signed callers still need the output.
variable "name" {
  type        = string
  description = "Bucket name printed on the kit."
}

variable "guild" {
  type = string
}

resource "aws_s3_bucket" "kit" {
  bucket = var.name
  tags   = { Guild = var.guild }
}
