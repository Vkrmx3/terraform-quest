resource "aws_s3_bucket" "storehouse" {
  bucket = file("../name.txt")
}
