# Read and format our public keys for Snowflake.
locals {
  pipeline_public_key = replace(
    file(pathexpand("~/.config/cdebite/keys/cdebite_pipeline_key.pub")),
    "/-----BEGIN PUBLIC KEY-----|-----END PUBLIC KEY-----|\\s/",
    ""
  )

  dbt_public_key = replace(
    file(pathexpand("~/.config/cdebite/keys/cdebite_dbt_key.pub")),
    "/-----BEGIN PUBLIC KEY-----|-----END PUBLIC KEY-----|\\s/",
    ""
  )
}

# Create a dedicated user for data loading.
resource "snowflake_service_user" "pipeline" {
  name              = "CDEBITE_PIPELINE_USER"
  comment           = "Dedicated service user for loading CDEBite raw data"
  default_role      = snowflake_account_role.pipeline.name
  default_warehouse = snowflake_warehouse.cdebite.name
  rsa_public_key    = local.pipeline_public_key
}

# Create a dedicated user for dbt transformations.
resource "snowflake_service_user" "dbt" {
  name              = "CDEBITE_DBT_USER"
  comment           = "Dedicated service user for CDEBite transformations"
  default_role      = snowflake_account_role.dbt.name
  default_warehouse = snowflake_warehouse.cdebite.name
  rsa_public_key    = local.dbt_public_key
}