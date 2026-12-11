terraform {
  required_version = ">= 1.6"
  required_providers {
    # 6.23 is the first version that understands "aws login".
    aws    = { source = "hashicorp/aws", version = ">= 6.23, < 7.0" }
    random = { source = "hashicorp/random", version = "~> 3.6" }
  }
}

provider "aws" {
  region  = var.region
  profile = var.profile
  default_tags { tags = { Project = "docai" } }
}

resource "random_password" "api_key" {
  length  = 32
  special = false
}

resource "random_password" "db" {
  length  = 24
  special = false
}

# --- Storage, queue, logs ---------------------------------------------------

resource "aws_s3_bucket" "uploads" {
  bucket_prefix = "docai-uploads-"
  force_destroy = true # lets "destroy" remove a bucket that still has files
}

resource "aws_s3_bucket_public_access_block" "uploads" {
  bucket                  = aws_s3_bucket.uploads.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_sqs_queue" "dead" {
  name = "docai-jobs-dead"
}

resource "aws_sqs_queue" "jobs" {
  name                       = "docai-jobs"
  visibility_timeout_seconds = 3600
  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.dead.arn
    maxReceiveCount     = 5
  })
}

resource "aws_cloudwatch_log_group" "app" {
  name              = "/docai/app"
  retention_in_days = 7
}

# --- Permissions for the server ---------------------------------------------

resource "aws_iam_role" "app" {
  name_prefix = "docai-ec2-"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = "ec2.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role_policy" "app" {
  role = aws_iam_role.app.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["s3:GetObject", "s3:PutObject"]
        Resource = "${aws_s3_bucket.uploads.arn}/*"
      },
      {
        Effect = "Allow"
        Action = [
          "sqs:SendMessage", "sqs:ReceiveMessage", "sqs:DeleteMessage",
          "sqs:ChangeMessageVisibility", "sqs:GetQueueAttributes", "sqs:GetQueueUrl",
        ]
        Resource = aws_sqs_queue.jobs.arn
      },
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "${aws_cloudwatch_log_group.app.arn}:*"
      },
    ]
  })
}

# Shell access through Session Manager, so no SSH port or key pair is needed.
resource "aws_iam_role_policy_attachment" "ssm" {
  role       = aws_iam_role.app.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

resource "aws_iam_instance_profile" "app" {
  name_prefix = "docai-"
  role        = aws_iam_role.app.name
}

# --- Network and server ------------------------------------------------------

data "aws_vpc" "default" {
  default = true
}

resource "aws_security_group" "app" {
  name_prefix = "docai-"
  vpc_id      = data.aws_vpc.default.id
}

resource "aws_vpc_security_group_ingress_rule" "api" {
  security_group_id = aws_security_group.app.id
  cidr_ipv4         = "${var.my_ip}/32"
  ip_protocol       = "tcp"
  from_port         = 8000
  to_port           = 8000
}

resource "aws_vpc_security_group_egress_rule" "all" {
  security_group_id = aws_security_group.app.id
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "-1"
}

data "aws_ssm_parameter" "ami" {
  name = "/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64"
}

resource "aws_instance" "app" {
  ami                         = data.aws_ssm_parameter.ami.value
  instance_type               = var.instance_type
  vpc_security_group_ids      = [aws_security_group.app.id]
  iam_instance_profile        = aws_iam_instance_profile.app.name
  associate_public_ip_address = true

  user_data_replace_on_change = true
  user_data = templatefile("${path.module}/user_data.sh.tftpl", {
    repo_url    = var.repo_url
    region      = var.region
    bucket      = aws_s3_bucket.uploads.bucket
    queue_url   = aws_sqs_queue.jobs.url
    log_group   = aws_cloudwatch_log_group.app.name
    llm_model   = var.llm_model
    api_key     = random_password.api_key.result
    db_password = random_password.db.result
  })

  metadata_options {
    http_tokens                 = "required"
    http_put_response_hop_limit = 2 # lets containers use the IAM role
  }

  root_block_device {
    volume_size = 30
    volume_type = "gp3"
    encrypted   = true
  }

  tags = { Name = "docai" }

  lifecycle {
    ignore_changes = [ami] # a newer AMI should not replace a running server
  }

  depends_on = [aws_iam_role_policy.app]
}
