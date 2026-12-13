variable "aws_region" {
  description = "AWS region to deploy resources"
  type        = string
  default     = "ap-south-1"
}

variable "project_name" {
  description = "Project prefix for resource naming"
  type        = string
  default     = "anon-group-chat"
}

variable "instance_type" {
  description = "EC2 instance type for Docker backend"
  type        = string
  default     = "t3.micro"
}

variable "github_repo_url" {
  description = "GitHub repository URL cloned by EC2 user_data"
  type        = string
  default     = "https://github.com/SahilKhaire2006/anon_chat.git"
}

variable "enable_cloudfront" {
  description = "Set true if the IAM user has CloudFront permissions"
  type        = bool
  default     = false
}
