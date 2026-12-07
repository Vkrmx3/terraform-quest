resource "aws_vpc" "roads" {
  cidr_block = "10.42.0.0/16"
}

resource "aws_security_group" "east" {
  name        = "east-gate"
  description = aws_security_group.west.id
  vpc_id      = aws_vpc.roads.id
}

resource "aws_security_group" "west" {
  name        = "west-gate"
  description = aws_security_group.east.id
  vpc_id      = aws_vpc.roads.id
}

resource "aws_security_group_rule" "east_receives" {
  type                     = "ingress"
  from_port                = 443
  to_port                  = 443
  protocol                 = "tcp"
  security_group_id        = aws_security_group.east.id
  source_security_group_id = aws_security_group.west.id
}

resource "aws_security_group_rule" "west_receives" {
  type                     = "ingress"
  from_port                = 443
  to_port                  = 443
  protocol                 = "tcp"
  security_group_id        = aws_security_group.west.id
  source_security_group_id = aws_security_group.east.id
}
