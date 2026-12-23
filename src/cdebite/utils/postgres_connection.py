"""Connect to the CDEBite PostgreSQL database."""

import json
import logging

import boto3
import psycopg

from cdebite.config.settings import AWSSourceSettings, PostgresSettings

logger = logging.getLogger(__name__)


def get_postgres_connection(
    settings: AWSSourceSettings,
) -> psycopg.Connection:

    # Load our PostgreSQL configuration.
    postgres_settings = PostgresSettings()

    """Get database credentials from SSM and connect to PostgreSQL."""

    # Use the source AWS profile.
    session = boto3.Session(
        profile_name=settings.aws_source_profile,
        region_name=settings.aws_source_region,
    )

    # Create a client that can communicate with Parameter Store.
    ssm_client = session.client("ssm")

    # Ask Parameter Store for the database credentials.
    response = ssm_client.get_parameter(
        Name=settings.ssm_supabase_param_name,
        WithDecryption=True,
    )

    # Convert the returned JSON string into a Python dictionary.
    credentials = json.loads(response["Parameter"]["Value"])

    logger.info("Database credentials retrieved successfully")

    # Use the credentials to connect to PostgreSQL.
    connection = psycopg.connect(
        host=credentials["host"],
        port=5432,
        dbname=credentials["database_name"],
        user=credentials["username"],
        password=credentials["password"],
        # Check that we are connecting to the real Supabase server.
        sslmode="verify-full",
        # Use the official Supabase certificate to confirm its identity.
        # Get the certificate location from our PostgreSQL settings.
        sslrootcert=str(postgres_settings.postgres_ssl_root_cert),
        connect_timeout=15,
    )

    # Allow reading from the database, but not changing its data.
    connection.read_only = True

    logger.info("PostgreSQL connection established successfully")

    # Give the connection to whichever script needs it.
    return connection
