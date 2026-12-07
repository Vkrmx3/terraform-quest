resource "aws_s3_bucket" "records" {
  bucket = "quest-archive-records-old"
}
import {
  to = aws_s3_bucket.records
  id = "quest-archive-records"
}
