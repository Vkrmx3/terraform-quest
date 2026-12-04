provider "random" {}

resource "aws_s3_bucket" "storehouse" {
  bucket = "village-storehouse"
}
