# One prototype order is ready. Make a second call using the same local blueprint.
module "amber" {
  source = "./modules/bucket"
  name   = "quest-amber-kit"
  guild  = "amber"
}
