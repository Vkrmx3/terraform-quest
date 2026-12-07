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

output "dispatch" {
  value = [module.amber.bucket_name, module.moss.bucket_name]
}
