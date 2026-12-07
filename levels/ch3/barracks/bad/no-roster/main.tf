variable "guilds" {
  type = map(string)
}

resource "aws_s3_bucket" "kit" {
  for_each = var.guilds
  bucket   = each.value
}
