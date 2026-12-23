# Define the S3 folders that Snowflake needs to access.
locals {
  external_stages = {
    POSTGRES_STAGE      = "postgres/"
    GOOGLE_SHEETS_STAGE = "google_sheets/"
    S3_STAGE            = "s3/"
  }
}

# Create an external stage for each source system.
resource "snowflake_stage_external_s3" "raw" {
  for_each = local.external_stages

  name     = each.key
  database = snowflake_database.cdebite.name
  schema   = snowflake_schema.cdebite["RAW"].name

  # Connect the stage to its corresponding S3 folder.
  url = "s3://${var.raw_bucket_name}/${each.value}"

  # Reuse our existing secure storage integration.
  storage_integration = snowflake_storage_integration_aws.cdebite_raw.name

  # Use our shared Parquet file format.
  file_format {
    format_name = snowflake_file_format_parquet.raw.fully_qualified_name
  }

  comment = "External stage for ${each.value} source data"
}