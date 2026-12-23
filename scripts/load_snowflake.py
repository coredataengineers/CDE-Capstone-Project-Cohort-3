"""Run the CDEBite Snowflake RAW loading process."""

import logging

from cdebite.config.settings import SnowflakeSettings
from cdebite.loaders.snowflake_loader import SnowflakeLoader
from cdebite.utils.snowflake_connection import get_snowflake_connection


def main() -> None:
    """Load all registered datasets into Snowflake."""

    # Configure application logging.
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )

    # Read our Snowflake connection settings.
    settings = SnowflakeSettings()

    # Connect, load all datasets and close the connection.
    with get_snowflake_connection(settings) as connection:
        loader = SnowflakeLoader(settings, connection)
        loader.load_all()


if __name__ == "__main__":
    main()