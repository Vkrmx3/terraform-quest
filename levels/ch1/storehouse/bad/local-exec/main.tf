resource "aws_s3_bucket" "storehouse" {
  bucket = "village-storehouse"

  provisioner "local-exec" {
    command = "echo example"
  }
}
