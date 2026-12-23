"""Connect to the CDEBite Snowflake data warehouse."""

import logging

import snowflake.connector
from snowflake.connector import SnowflakeConnection

from cdebite.config.settings import SnowflakeSettings

logger = logging.getLogger(__name__)


def get_snowflake_connection(
    settings: SnowflakeSettings,
) -> SnowflakeConnection:
    """Establish a secure connection to Snowflake."""

    # Locate our encrypted RSA private key.
    private_key_path = settings.snowflake_private_key_path.expanduser()

    # Check that the private key exists.
    if not private_key_path.is_file():
        raise FileNotFoundError(
            f"Snowflake private key not found: {private_key_path}"
        )

    # Connect to Snowflake using our pipeline service account.
    connection = snowflake.connector.connect(
        account=settings.snowflake_account,
        user=settings.snowflake_user,
        role=settings.snowflake_role,
        authenticator="SNOWFLAKE_JWT",
        private_key_file=str(private_key_path),
        private_key_password=(
            settings.snowflake_private_key_passphrase.get_secret_value()
        ),
        warehouse=settings.snowflake_warehouse,
        database=settings.snowflake_database,
        schema=settings.snowflake_raw_schema,
    )

    try:
        # Use only the permissions of our assigned pipeline role.
        with connection.cursor() as cursor:
            cursor.execute("USE SECONDARY ROLES NONE")

    except Exception:
        connection.close()
        raise

    logger.info("Snowflake connection established successfully")

    return connection