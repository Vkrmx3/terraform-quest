resource "aws_s3_bucket" "storehouse" {
  bucket = "village-storehouse"
}

resource "aws_s3_bucket" "extra" {
  bucket = "village-annex"
}
