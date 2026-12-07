# These are existing objects. Replace their declarations, not the objects.
resource "aws_s3_bucket" "dev_hall" { bucket = "quest-hall-dev" }
resource "aws_s3_bucket" "prod_hall" { bucket = "quest-hall-prod" }
