# Add a separate HTTPS rule, an EC2 trust policy and one manifest permission.
resource "aws_vpc" "roads" {
  cidr_block = "10.42.0.0/16"
}

resource "aws_security_group" "gate" {
  name   = "gatehouse"
  vpc_id = aws_vpc.roads.id
}
