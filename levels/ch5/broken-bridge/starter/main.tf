# The span still in service is named quest-bridge-live. Read the replacement plan.
resource "aws_s3_bucket" "anchor" { bucket = "quest-bridge-anchor" }
resource "aws_s3_bucket" "span" { bucket = "quest-bridge-next" }
