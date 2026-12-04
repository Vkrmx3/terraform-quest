# The quest supplies the AWS provider. Give this bucket the name on the key.
resource "aws_s3_bucket" "storehouse" {
  bucket = "change-me"
}
