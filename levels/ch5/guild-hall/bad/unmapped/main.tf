module "dev" {
  source = "./modules/bucket"
  hall   = "quest-hall-dev"
}
module "prod" {
  source = "./modules/bucket"
  hall   = "quest-hall-prod"
}
