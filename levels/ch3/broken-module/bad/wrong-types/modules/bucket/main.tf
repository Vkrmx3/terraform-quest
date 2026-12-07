# The callers are fixed. Read their contract before you mend this module.
variable "name" {
  type        = number
  description = "Bucket name printed on the kit."
}

variable "guild" {
  type = bool
}

resource "aws_s3_bucket" "kit" {
  bucket = var.name
  tags   = { Guild = var.guild }
}
