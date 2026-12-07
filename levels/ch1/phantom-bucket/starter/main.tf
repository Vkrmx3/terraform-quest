# The well keeper found this unfinished repair in the old pump house.
variable "bucket_name" {
  type = string
}

locals {
  marks = ["Well", var.bucket_nam]
}

resource "aws_s3_bucket" "well" {
  buckte = var.bucket_name
  tags   = local.marks
}

output "bucket_name" {
  description = "The name on the well."
}
