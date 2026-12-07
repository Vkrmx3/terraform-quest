variable "guilds" {
  type = map(string)
}

resource "aws_s3_bucket" "kit" {
  for_each = var.guilds
  bucket   = each.value
}

data "aws_iam_policy_document" "roster" {
  count = length(var.guilds)
  statement {
    actions   = ["s3:ListBucket"]
    resources = ["arn:aws:s3:::${values(var.guilds)[count.index]}"]
  }
}

output "roster" {
  value = data.aws_iam_policy_document.roster[*].json
}
