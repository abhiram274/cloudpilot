variable "aws_region" {
  description = "AWS region for provisioning Free Tier infrastructure"
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Project identifier used for resource naming and tags"
  type        = string
  default     = "cloudpilot"
}

variable "environment" {
  description = "Deployment environment (dev, staging, prod)"
  type        = string
  default     = "prod"
}

variable "vpc_cidr" {
  description = "CIDR block for the CloudPilot VPC"
  type        = string
  default     = "10.0.0.0/16"
}

variable "public_subnet_cidr" {
  description = "CIDR block for the public subnet"
  type        = string
  default     = "10.0.1.0/24"
}

variable "instance_type" {
  description = "EC2 instance type ('auto' selects a Free Tier eligible x86_64 type in your region/account)"
  type        = string
  default     = "auto"
}

variable "root_volume_size" {
  description = "Root EBS volume size in GiB (Free Tier allows up to 30 GiB)"
  type        = number
  default     = 20
}

variable "ssh_public_key" {
  description = "Raw SSH public key string (preferred for CI/CD; overrides ssh_public_key_path when set)"
  type        = string
  default     = ""
}

variable "ssh_public_key_path" {
  description = "Path to the SSH public key for EC2 access"
  type        = string
  default     = "~/.ssh/id_rsa.pub"
}

variable "ssh_private_key_path" {
  description = "Path to the SSH private key written into generated Ansible inventory"
  type        = string
  default     = "~/.ssh/id_rsa"
}

variable "allowed_ssh_cidrs" {
  description = "CIDR blocks allowed to SSH into the EC2 instance (restrict to your IP/32 in production)"
  type        = list(string)
  default     = ["0.0.0.0/0"]
}

variable "allowed_monitoring_cidrs" {
  description = "CIDR blocks allowed to access Prometheus (9090) and Grafana (3000)"
  type        = list(string)
  default     = ["0.0.0.0/0"]
}
