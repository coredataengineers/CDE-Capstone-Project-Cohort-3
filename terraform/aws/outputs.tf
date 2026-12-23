output "raw_bucket_name" {
  description = "Name of the raw data bucket"
  value       = aws_s3_bucket.raw_data.id
}

output "raw_bucket_arn" {
  description = "ARN of the raw data bucket"
  value       = aws_s3_bucket.raw_data.arn
}

# Display the IAM role ARN that Snowflake will need.
output "snowflake_s3_role_arn" {
  description = "ARN of the AWS IAM role for Snowflake"
  value       = aws_iam_role.snowflake_s3.arn
}

