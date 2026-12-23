"""Investigate the schemas and tables inside PostgreSQL."""

import logging

from cdebite.config.settings import AWSSourceSettings
from cdebite.utils.postgres_connection import get_postgres_connection

# Set up logging so we can see what our program is doing.
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def inspect_database() -> None:
    """Find the database, schemas and available tables."""

    # Load the AWS source settings from our environment.
    settings = AWSSourceSettings()

    # Connect to PostgreSQL using our reusable connection function.
    with get_postgres_connection(settings) as connection, connection.cursor() as cursor:
            # Find out which database we are connected to.
            cursor.execute("SELECT current_database()")
            database = cursor.fetchone()

            logger.info("Connected database: %s", database)

            # Find all available schemas.
            cursor.execute("""
                SELECT schema_name
                FROM information_schema.schemata
                ORDER BY schema_name
            """)

            for schema in cursor.fetchall():
                logger.info("Schema: %s", schema[0])

            # Find tables without assuming they belong to public.
            cursor.execute("""
                SELECT
                    table_schema,
                    table_name,
                    table_type
                FROM information_schema.tables
                WHERE table_schema NOT IN (
                    'pg_catalog',
                    'information_schema'
                )
                ORDER BY table_schema, table_name
            """)

            tables = cursor.fetchall()

            # Show how many tables and views we found.
            logger.info("Total objects found: %d", len(tables))

            # Display each object's schema, name and type.
            for schema, table, table_type in tables:
                logger.info(
                    "%s.%s | %s",
                    schema,
                    table,
                    table_type,
                )


if __name__ == "__main__":
    inspect_database()