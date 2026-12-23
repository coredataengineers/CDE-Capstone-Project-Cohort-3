# Define the schemas required by our data platform.
locals {
  cdebite_schemas = {
    RAW          = "Raw unprocessed data from source systems"
    STAGING      = "Cleaned and standardized source data"
    INTERMEDIATE = "Integrated business logic"
    MARTS        = "Analytical fact and dimension tables"
    CONTROL      = "Pipeline metadata and ingestion tracking"
    SNAPSHOTS    = "Historical records and SCD Type 2 snapshots"
    ELEMENTARY   = "Data quality monitoring and observability"
  }
}

# Create each schema inside the CDEBite database.
resource "snowflake_schema" "cdebite" {
  for_each = local.cdebite_schemas

  database = snowflake_database.cdebite.name
  name     = each.key
  comment  = each.value
}