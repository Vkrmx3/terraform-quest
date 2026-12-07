module "dev" {
  source = "./modules/bucket"
  hall   = "quest-hall-dev"
}
module "prod" {
  source = "./modules/bucket"
  hall   = "quest-hall-prod"
}

moved {
  from = aws_s3_bucket.dev_hall
  to   = module.dev.aws_s3_bucket.hall
}
moved {
  from = aws_s3_bucket.prod_hall
  to   = module.prod.aws_s3_bucket.hall
}
