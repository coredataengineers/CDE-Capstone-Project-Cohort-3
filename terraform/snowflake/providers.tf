# Configure the connection to our existing Snowflake account.
provider "snowflake" {
  organization_name = "QINLUGS"
  account_name      = "HM11960"

  # Dedicated infrastructure provisioning identity.
  user = "CDEBITE_TERRAFORM_USER"
  role = "ACCOUNTADMIN"

  # Authenticate using RSA key-pair authentication.
  authenticator = "SNOWFLAKE_JWT"

  # Read the encrypted private key from outside the repository.
  private_key = file(
    pathexpand("~/.config/cdebite/keys/cdebite_terraform_key.p8")
  )
}