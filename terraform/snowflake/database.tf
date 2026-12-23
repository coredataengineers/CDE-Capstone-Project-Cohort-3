# Create the central database for the CDEBite project.
resource "snowflake_database" "cdebite" {
  name                        = "CDEBITE_DB"
  comment                     = "Central analytical database for CDEBite"
  data_retention_time_in_days = 1

  # Protect the project database against accidental destruction.
  lifecycle {
    prevent_destroy = true
  }
}