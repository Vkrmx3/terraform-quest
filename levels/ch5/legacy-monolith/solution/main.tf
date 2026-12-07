module "dev" {
  source  = "./modules/bucket"
  records = "quest-dev-records"
  assets  = "quest-dev-assets"
}
module "prod" {
  source  = "./modules/bucket"
  records = "quest-prod-records"
  assets  = "quest-prod-assets"
}

moved {
  from = aws_s3_bucket.dev_records
  to   = module.dev.aws_s3_bucket.records
}
moved {
  from = aws_s3_bucket.dev_assets
  to   = module.dev.aws_s3_bucket.assets
}
moved {
  from = aws_s3_bucket.prod_records
  to   = module.prod.aws_s3_bucket.records
}
moved {
  from = aws_s3_bucket.prod_assets
  to   = module.prod.aws_s3_bucket.assets
}
