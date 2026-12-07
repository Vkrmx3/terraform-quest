module "amber" {
  source = "./modules/bucket"
  name   = "quest-amber-kit"
  guild  = "amber"
}

module "moss" {
  source = "./modules/bucket"
  name   = "quest-moss-kit"
  guild  = "moss"
}

output "amber_kit" { value = module.amber.bucket_name }
output "moss_kit" { value = module.moss.bucket_name }
