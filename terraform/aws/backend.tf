terraform {
  backend "s3" {
    bucket       = "cdebite-prod-tfstate-sallie"
    key          = "aws/terraform.tfstate"
    region       = "eu-north-1"
    profile      = "personal-target"
    encrypt      = true
    use_lockfile = true
  }
}