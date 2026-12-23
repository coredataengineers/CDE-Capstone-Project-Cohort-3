# Manage the existing Snowflake integration for AWS S3.
resource "snowflake_storage_integration_aws" "cdebite_raw" {
  name             = "CDEBITE_S3_INTEGRATION"
  enabled          = true
  storage_provider = "S3"

  # Reference the IAM role provisioned through AWS Terraform.
  storage_aws_role_arn = var.snowflake_s3_role_arn

  # Preserve the existing AWS trust relationship.
  storage_aws_external_id = var.snowflake_external_id

  # Authorize our raw business data directories.
  storage_allowed_locations = [
    "s3://${var.raw_bucket_name}/postgres/",
    "s3://${var.raw_bucket_name}/google_sheets/",
    "s3://${var.raw_bucket_name}/s3/",
    "s3://${var.raw_bucket_name}/_checks/s3_loader/"
  ]

  use_privatelink_endpoint = "false"

  # Protect our integration against accidental destruction.
  lifecycle {
    prevent_destroy = true
  }
}