# Create a role responsible for loading data into Snowflake.
resource "snowflake_account_role" "pipeline" {
  name    = "CDEBITE_PIPELINE_ROLE"
  comment = "Role responsible for raw data ingestion and loading"
}

# Create a role responsible for data transformation.
resource "snowflake_account_role" "dbt" {
  name    = "CDEBITE_DBT_ROLE"
  comment = "Role responsible for dbt transformations"
}

