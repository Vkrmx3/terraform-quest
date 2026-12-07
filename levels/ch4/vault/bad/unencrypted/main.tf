terraform {
  backend "s3" {
    bucket         = "quest-vault-state"
    key            = "village/terraform.tfstate"
    region         = "us-east-1"
    encrypt        = false
    dynamodb_table = "quest-vault-locks"
  }
}
