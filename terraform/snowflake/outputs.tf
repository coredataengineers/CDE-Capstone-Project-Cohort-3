output "database_name" {
  description = "CDEBite Snowflake database"
  value       = snowflake_database.cdebite.name
}

output "warehouse_name" {
  description = "CDEBite Snowflake compute warehouse"
  value       = snowflake_warehouse.cdebite.name
}

output "schema_names" {
  description = "Schemas provisioned for the CDEBite data platform"

  value = [
    for schema in snowflake_schema.cdebite : schema.name
  ]
}

output "storage_integration_name" {
  description = "Snowflake integration for the S3 raw data lake"
  value       = snowflake_storage_integration_aws.cdebite_raw.name
}