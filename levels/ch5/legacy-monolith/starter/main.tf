# Four working buckets. Replace the copy-paste while preserving their bindings.
resource "aws_s3_bucket" "dev_records" { bucket = "quest-dev-records" }
resource "aws_s3_bucket" "dev_assets" { bucket = "quest-dev-assets" }
resource "aws_s3_bucket" "prod_records" { bucket = "quest-prod-records" }
resource "aws_s3_bucket" "prod_assets" { bucket = "quest-prod-assets" }
