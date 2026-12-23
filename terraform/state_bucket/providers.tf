provider "aws" {
  region  = var.aws_region
  profile = var.aws_profile

  default_tags {
    tags = {
      Project     = "CDEBite"
      Environment = "production"
      ManagedBy   = "Terraform"
      Team        = "DataEngineering"
    }
  }
}