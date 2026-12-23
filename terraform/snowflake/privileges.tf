# Identify the roles that need to use our infrastructure.
locals {
  workload_roles = {
    pipeline = snowflake_account_role.pipeline.name
    dbt      = snowflake_account_role.dbt.name
  }
}

# Allow both roles to use our compute warehouse.
resource "snowflake_grant_privileges_to_account_role" "warehouse_usage" {
  for_each = local.workload_roles

  account_role_name = each.value
  privileges        = ["USAGE"]

  on_account_object {
    object_type = "WAREHOUSE"
    object_name = snowflake_warehouse.cdebite.name
  }
}

# Allow both roles to access our project database.
resource "snowflake_grant_privileges_to_account_role" "database_usage" {
  for_each = local.workload_roles

  account_role_name = each.value
  privileges        = ["USAGE"]

  on_account_object {
    object_type = "DATABASE"
    object_name = snowflake_database.cdebite.name
  }
}

# Allow the pipeline role to create and manage its loading tables.
resource "snowflake_grant_privileges_to_account_role" "pipeline_schemas" {
  for_each = toset(["RAW", "CONTROL"])

  account_role_name = snowflake_account_role.pipeline.name
  privileges        = ["USAGE", "CREATE TABLE"]

  on_schema {
    schema_name = snowflake_schema.cdebite[each.key].fully_qualified_name
  }
}

# Allow the pipeline role to use our three external stages.
resource "snowflake_grant_privileges_to_account_role" "pipeline_stages" {
  for_each = snowflake_stage_external_s3.raw

  account_role_name = snowflake_account_role.pipeline.name
  privileges        = ["USAGE"]

  on_schema_object {
    object_type = "STAGE"
    object_name = each.value.fully_qualified_name
  }
}

# Allow the pipeline role to interpret our Parquet files.
resource "snowflake_grant_privileges_to_account_role" "pipeline_file_format" {
  account_role_name = snowflake_account_role.pipeline.name
  privileges        = ["USAGE"]

  on_schema_object {
    object_type = "FILE FORMAT"
    object_name = snowflake_file_format_parquet.raw.fully_qualified_name
  }
}

# Allow dbt to access the RAW schema.
resource "snowflake_grant_privileges_to_account_role" "dbt_raw_usage" {
  account_role_name = snowflake_account_role.dbt.name
  privileges        = ["USAGE"]

  on_schema {
    schema_name = snowflake_schema.cdebite["RAW"].fully_qualified_name
  }
}

# Allow dbt to read tables subsequently created in RAW.
resource "snowflake_grant_privileges_to_account_role" "dbt_raw_future_tables" {
  account_role_name = snowflake_account_role.dbt.name
  privileges        = ["SELECT"]

  on_schema_object {
    future {
      object_type_plural = "TABLES"
      in_schema          = snowflake_schema.cdebite["RAW"].fully_qualified_name
    }
  }
}

# Allow dbt to build models in its transformation schemas.
resource "snowflake_grant_privileges_to_account_role" "dbt_transformation_schemas" {
  for_each = toset([
    "STAGING",
    "INTERMEDIATE",
    "MARTS",
    "SNAPSHOTS",
    "ELEMENTARY"
  ])

  account_role_name = snowflake_account_role.dbt.name

  privileges = [
    "USAGE",
    "CREATE TABLE",
    "CREATE VIEW"
  ]

  on_schema {
    schema_name = snowflake_schema.cdebite[each.key].fully_qualified_name
  }
}
