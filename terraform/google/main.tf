# Enabling the API that manages service accounts.
resource "google_project_service" "iam" {
  service            = "iam.googleapis.com"
  disable_on_destroy = false
}

# Enabling the API that allows Python to read spreadsheets.
resource "google_project_service" "sheets" {
  service            = "sheets.googleapis.com"
  disable_on_destroy = false
}

# Creating a separate account for our Google Sheets extractor.
resource "google_service_account" "sheets_extractor" {
  account_id   = "cdebite-sheets-extractor"
  display_name = "CDEBite Sheets Extractor"
  description  = "Reads CDEBite operational spreadsheets"

  # Enabling the IAM API before creating the account.
  depends_on = [google_project_service.iam]
}

