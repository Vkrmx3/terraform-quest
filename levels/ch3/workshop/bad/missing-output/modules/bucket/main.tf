variable "name" {
  type = string
}

variable "guild" {
  type = string
}

resource "aws_s3_bucket" "kit" {
  bucket = var.name
  tags   = { Guild = var.guild }
}
