# Tell Snowflake how to interpret our Parquet files.
resource "snowflake_file_format_parquet" "raw" {
  name     = "PARQUET_FORMAT"
  database = snowflake_database.cdebite.name
  schema   = snowflake_schema.cdebite["RAW"].name

  # Automatically detect the compression method.
  compression = "AUTO"

  # Preserve Parquet logical data types.
  use_logical_type = "true"

  comment = "Shared Parquet file format for CDEBite raw data"
}
