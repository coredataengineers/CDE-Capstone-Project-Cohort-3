variable "aws_region" {
  description = "AWS region for infrastructure provisioning"
  type        = string
  default     = "eu-north-1"
}

variable "aws_profile" {
  description = "AWS CLI profile for authentication"
  type        = string
  default     = "personal-target"
}

variable "state_bucket_name" {
  description = "Name of the Terraform state bucket"
  type        = string
}