# Restore the two missing protections. The game never opens this backend.
terraform {
  backend "s3" {
    bucket  = "quest-vault-state"
    key     = "village/terraform.tfstate"
    region  = "us-east-1"
    encrypt = false
  }
}
