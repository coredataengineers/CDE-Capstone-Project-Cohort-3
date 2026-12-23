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

variable "raw_bucket_name" {
  description = "Name of the Terraform raw bucket"
  type        = string
}

# The AWS identity that Snowflake uses.
variable "snowflake_iam_user_arn" {
  description = "AWS IAM user ARN provided by Snowflake"
  type        = string
}

# The identifier Snowflake uses when requesting the role.
variable "snowflake_external_id" {
  description = "External ID provided by the Snowflake storage integration"
  type        = string
  sensitive   = true
}

