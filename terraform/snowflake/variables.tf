variable "raw_bucket_name" {
  description = "Name of the CDEBite raw S3 data bucket"
  type        = string
}

variable "snowflake_s3_role_arn" {
  description = "AWS IAM role used by Snowflake to read S3 files"
  type        = string
}

variable "snowflake_external_id" {
  description = "Existing external ID used by the Snowflake storage integration"
  type        = string
  sensitive   = true
}