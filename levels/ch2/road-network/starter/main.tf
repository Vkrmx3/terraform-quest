# Draw the subnet, a route table, and the links between them.
resource "aws_vpc" "roads" {
  cidr_block = "10.42.0.0/16"
}
