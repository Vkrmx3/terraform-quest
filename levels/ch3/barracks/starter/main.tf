# The quartermaster supplies var.guilds. Replace this sample with a kit for every guild.
variable "guilds" {
  type = map(string)
}

resource "aws_s3_bucket" "kit" {
  bucket = var.guilds["amber"]
}
