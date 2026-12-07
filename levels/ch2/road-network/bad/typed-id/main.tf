resource "aws_vpc" "roads" {
  cidr_block = "10.42.0.0/16"
}

resource "aws_subnet" "lane" {
  vpc_id     = "vpc-0123456789abcdef0"
  cidr_block = "10.42.1.0/24"
}

resource "aws_route_table" "signs" {
  vpc_id = aws_vpc.roads.id
}

resource "aws_route_table_association" "junction" {
  subnet_id      = aws_subnet.lane.id
  route_table_id = aws_route_table.signs.id
}
