# Create a dedicated compute warehouse for CDEBite.
resource "snowflake_warehouse" "cdebite" {
  name           = "CDEBITE_WH"
  comment        = "Compute warehouse for CDEBite data processing"
  warehouse_type = "STANDARD"
  warehouse_size = "XSMALL"

  # Suspend compute after one minute of inactivity.
  auto_suspend = 60

  # Resume automatically when a query is submitted.
  auto_resume = "true"

  # Do not start consuming compute when initially provisioned.
  initially_suspended = true

  # Disable additional serverless query acceleration.
  enable_query_acceleration = "false"
}