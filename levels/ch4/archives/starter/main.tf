# Read the ledger, then add the missing import instructions.
resource "aws_s3_bucket" "records" {
  bucket = "quest-archive-records"
}
