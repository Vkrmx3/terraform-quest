resource "aws_vpc" "roads" {
  cidr_block = "10.42.0.0/16"
}

resource "aws_security_group" "gate" {
  name   = "gatehouse"
  vpc_id = aws_vpc.roads.id
}

resource "aws_security_group_rule" "https" {
  type              = "ingress"
  from_port         = 443
  to_port           = 443
  protocol          = "tcp"
  cidr_blocks       = ["10.42.1.0/24"]
  security_group_id = aws_security_group.gate.id
}

resource "aws_iam_role" "keeper" {
  name = "gate-keeper"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = "lambda.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role_policy" "manifest" {
  name = "read-manifest"
  role = aws_iam_role.keeper.name
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = "s3:GetObject"
      Resource = "arn:aws:s3:::village-gate/manifest.json"
    }]
  })
}
