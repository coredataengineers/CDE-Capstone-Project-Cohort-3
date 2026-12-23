from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


# Reads settings from the .env file
class CDEBiteBaseSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",  # skip settings we don't use
        str_strip_whitespace=True,  # trim spaces
        str_min_length=1,  # text can't be empty
        hide_input_in_errors=True,  # don't show secrets in errors
    )


class PipelineSettings(CDEBiteBaseSettings):
    app_env: Literal["development", "staging", "testing", "production"] = "development"
    log_level: Literal["INFO", "DEBUG", "ERROR", "WARNING", "CRITICAL"] = "INFO"
    extract_batch_size: int = Field(10000, gt=0)  # must be more than 0
    parquet_compression: Literal["snappy", "gzip", "zstd"] = "snappy"


class AWSSourceSettings(CDEBiteBaseSettings):
    aws_source_profile: str
    aws_source_region: str
    ssm_supabase_param_name: str
    source_s3_bucket: str


class AWSTargetSettings(CDEBiteBaseSettings):
    aws_target_profile: str
    aws_target_region: str
    raw_s3_bucket: str


class GoogleSettings(CDEBiteBaseSettings):
    """Configuration for Google Sheets extraction."""

    # Where Python will find the Google credentials.
    google_application_credentials: Path = Path("secrets/google-service-account.json")

    # The unique ID of each spreadsheet.
    google_restaurant_commission_contracts_id: str
    google_courier_shifts_incentives_id: str
    google_support_refunds_disputes_id: str
    google_marketing_campaigns_promos_id: str


class SnowflakeSettings(CDEBiteBaseSettings):
    snowflake_account: str
    snowflake_user: str
    snowflake_private_key_path: Path = Path("secrets/snowflake-key.p8")
    snowflake_private_key_passphrase: SecretStr
    snowflake_role: str
    snowflake_warehouse: str
    snowflake_database: str
    snowflake_raw_schema: str = "RAW"

    # The password can't be empty or just spaces
    @field_validator("snowflake_private_key_passphrase")
    @classmethod
    def check_passphrase(cls, value):
        if value.get_secret_value().strip() == "":
            raise ValueError("Passphrase cannot be empty")
        return value


class PostgresSettings(CDEBiteBaseSettings):
    """Configuration for the source PostgreSQL database."""

    # The name of the folder containing our business tables.
    postgres_source_schema: str

    # The location of the certificate used to verify Supabase.
    postgres_ssl_root_cert: Path = Path("secrets/prod-ca-2021.crt")
