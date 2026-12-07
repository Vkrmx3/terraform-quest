resource "aws_vpc" "roads" {
  cidr_block = "10.42.0.0/16"
}

resource "aws_security_group" "east" {
  name   = "east-gate"
  vpc_id = aws_vpc.roads.id
  ingress {
    protocol        = "tcp"
    from_port       = 443
    to_port         = 443
    security_groups = [aws_security_group.west.id]
  }
}

resource "aws_security_group" "west" {
  name   = "west-gate"
  vpc_id = aws_vpc.roads.id
  ingress {
    protocol        = "tcp"
    from_port       = 443
    to_port         = 443
    security_groups = [aws_security_group.east.id]
  }
}
