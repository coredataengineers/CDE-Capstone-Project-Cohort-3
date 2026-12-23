output "service_account_email" {
  description = "Email of the Google Sheets extraction service account"
  value       = google_service_account.sheets_extractor.email
}

