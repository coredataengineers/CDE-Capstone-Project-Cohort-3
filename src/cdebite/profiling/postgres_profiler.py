"""Inspect the structure of the CDEBite PostgreSQL tables."""

import logging

from psycopg import sql

from cdebite.config.settings import AWSSourceSettings, PostgresSettings
from cdebite.utils.postgres_connection import get_postgres_connection

logger = logging.getLogger(__name__)


# These are the six tables listed in our project brief.
TABLE_NAMES = [
    "users",
    "restaurants",
    "orders",
    "order_items",
    "payments",
    "couriers",
]


def profile_database() -> None:
    """Find tables, column names, data types and row counts."""

    # Read the instructor's AWS settings.
    settings = AWSSourceSettings()

    # Load the PostgreSQL settings.
    postgres_settings = PostgresSettings()

    # Get the name of the schema containing our business tables.
    schema_name = postgres_settings.postgres_source_schema

    # Open the database connection.
    # Python will close it automatically when we finish.
    # A cursor allows us to send SQL instructions to PostgreSQL.
    with get_postgres_connection(settings) as connection, connection.cursor() as cursor:
        # Stop a query if it takes longer than 30 seconds.
        cursor.execute("SET LOCAL statement_timeout = '30s'")

        # Find the tables that belong to our project.
        cursor.execute(
            """
                SELECT table_schema, table_name
                FROM information_schema.tables
                WHERE table_schema = %s
                  AND table_type = 'BASE TABLE'
                  AND LOWER(table_name) = ANY(%s)
                ORDER BY table_name
                """,
            (schema_name, TABLE_NAMES),
        )

        # Collect all the tables returned by PostgreSQL.
        tables = cursor.fetchall()

        logger.info("Found %d business tables", len(tables))

        # Make sure we found all six expected tables.
        # Check whether we found the expected number of tables.
        if len(tables) != len(TABLE_NAMES):
            logger.warning(
                "Expected %d tables but found %d",
                len(TABLE_NAMES),
                len(tables),
            )

        # Examine each table one at a time.
        for table_schema, table_name in tables:
            logger.info("=" * 60)
            logger.info("Table: %s.%s", table_schema, table_name)

            # Create a query that counts the records in the table.
            count_query = sql.SQL("SELECT COUNT(*) FROM {}").format(
                sql.Identifier(table_schema, table_name)
            )

            # Run the count query.
            cursor.execute(count_query)

            # Get the row count from the query result.
            count_result = cursor.fetchone()

            if count_result is not None:
                logger.info("Total rows: %d", count_result[0])

            # Ask PostgreSQL for information about the columns.
            cursor.execute(
                """
                    SELECT
                        column_name,
                        data_type,
                        is_nullable,
                        numeric_precision,
                        numeric_scale,
                        udt_name
                    FROM information_schema.columns
                    WHERE table_schema = %s
                      AND table_name = %s
                    ORDER BY ordinal_position
                    """,
                (table_schema, table_name),
            )

            # Collect the column information.
            columns = cursor.fetchall()

            # Display only column definitions, not customer records.
            for column in columns:
                logger.info(
                    "Column: %s | Type: %s | Nullable: %s "
                    "| Precision: %s | Scale: %s | UDT: %s",
                    column[0],
                    column[1],
                    column[2],
                    column[3],
                    column[4],
                    column[5],
                )


def main() -> None:
    """Start the PostgreSQL profiling process."""

    # Decide how our log messages should appear.
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )

    profile_database()


if __name__ == "__main__":
    main()
