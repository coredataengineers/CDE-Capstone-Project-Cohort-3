"""Load raw Parquet data from S3 into Snowflake."""

import logging

from snowflake.connector import SnowflakeConnection

from cdebite.config.datasets import RAW_DATASETS
from cdebite.config.settings import SnowflakeSettings

logger = logging.getLogger(__name__)


class SnowflakeLoader:
    """Load CDEBite datasets into Snowflake RAW tables."""

    def __init__(
        self,
        settings: SnowflakeSettings,
        connection: SnowflakeConnection,
    ) -> None:
        """Prepare the Snowflake loader for use."""

        self.connection = connection
        self.database = settings.snowflake_database
        self.schema = settings.snowflake_raw_schema

        self.file_format = f"{self.database}.{self.schema}.PARQUET_FORMAT"

    def get_dataset_locations(
        self,
        dataset: str,
    ) -> tuple[str, str]:
        """Determine the target table and source stage path."""

        # Ensure the dataset exists in our registry.
        if dataset not in RAW_DATASETS:
            raise ValueError(f"Unknown dataset: {dataset}")

        # Get the stage assigned to this dataset.
        stage = RAW_DATASETS[dataset]

        # Construct the full Snowflake table name.
        target_table = f"{self.database}.{self.schema}.{dataset.upper()}"

        # Construct the full external stage path.
        stage_path = f"@{self.database}.{self.schema}.{stage}/{dataset}/"

        return target_table, stage_path

    def create_raw_table(self, dataset: str) -> None:
        """Create a RAW table from the staged Parquet schema."""

        target_table, stage_path = self.get_dataset_locations(dataset)

        query = f"""
            CREATE TABLE IF NOT EXISTS {target_table}
            USING TEMPLATE (
                SELECT ARRAY_AGG(OBJECT_CONSTRUCT(*))
                FROM TABLE(
                    INFER_SCHEMA(
                        LOCATION => '{stage_path}',
                        FILE_FORMAT => '{self.file_format}',
                        IGNORE_CASE => TRUE
                    )
                )
            )
        """

        with self.connection.cursor() as cursor:
            cursor.execute(query)

        logger.info("RAW table available: %s", target_table)

    def add_metadata_columns(self, dataset: str) -> None:
        """Add ingestion tracking columns to a RAW table."""

        target_table, _ = self.get_dataset_locations(dataset)

        metadata_columns = {
            "SF_SOURCE_FILE": "VARCHAR",
            "SF_SOURCE_ROW_NUMBER": "NUMBER",
            "SF_FILE_CONTENT_KEY": "VARCHAR",
            "SF_LOADED_AT": "TIMESTAMP_LTZ",
        }

        with self.connection.cursor() as cursor:
            # Loop through each metadata column and its data type.
            for column_name, column_type in metadata_columns.items():
                query = f"""
                    ALTER TABLE {target_table}
                    ADD COLUMN IF NOT EXISTS
                    {column_name} {column_type}
                """

                cursor.execute(query)

        logger.info(
            "Metadata columns available on %s",
            target_table,
        )

    def load_dataset(self, dataset: str) -> None:
        """Load new Parquet files into a RAW table."""

        target_table, stage_path = self.get_dataset_locations(dataset)

        # Tell Snowflake to load data directly from S3.
        query = f"""
            COPY INTO {target_table}
            FROM {stage_path}
            FILE_FORMAT = (
                FORMAT_NAME = '{self.file_format}'
            )
            MATCH_BY_COLUMN_NAME = CASE_INSENSITIVE
            INCLUDE_METADATA = (
                SF_SOURCE_FILE = METADATA$FILENAME,
                SF_SOURCE_ROW_NUMBER = METADATA$FILE_ROW_NUMBER,
                SF_FILE_CONTENT_KEY = METADATA$FILE_CONTENT_KEY,
                SF_LOADED_AT = METADATA$START_SCAN_TIME
            )
            ON_ERROR = ABORT_STATEMENT
            FORCE = FALSE
        """

        logger.info("Starting load for %s", target_table)

        try:
            with self.connection.cursor() as cursor:
                cursor.execute(query)

                # Capture the Snowflake query ID.
                query_id = cursor.sfqid

                # Retrieve the loading results.
                results = cursor.fetchall()

                for result in results:
                    logger.info("COPY result: %s", result)

                logger.info(
                    "Load completed for %s. Query ID: %s",
                    target_table,
                    query_id,
                )

        except Exception:
            logger.exception(
                "Failed to load dataset: %s",
                dataset,
            )

            # Inform the calling pipeline that the load failed.
            raise

    def load_all(self) -> None:
        """Load all registered CDEBite datasets."""

        for dataset in RAW_DATASETS:
            logger.info("Processing dataset: %s", dataset)

            self.create_raw_table(dataset)

            self.add_metadata_columns(dataset)

            self.load_dataset(dataset)

        logger.info("All registered datasets processed successfully")
