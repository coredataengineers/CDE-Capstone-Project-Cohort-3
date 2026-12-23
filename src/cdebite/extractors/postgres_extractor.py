"""Extract PostgreSQL business data into the S3 data lake."""

import hashlib
import logging
from datetime import UTC, datetime, timedelta
from uuid import UUID

import pyarrow as pa
import pyarrow.parquet as pq
from psycopg import Connection, sql
from psycopg.rows import dict_row

from cdebite.config.settings import (
    AWSSourceSettings,
    AWSTargetSettings,
    PipelineSettings,
    PostgresSettings,
)
from cdebite.loaders.s3_loader import S3Loader
from cdebite.utils.postgres_connection import get_postgres_connection
from cdebite.utils.watermark import WatermarkStore

logger = logging.getLogger(__name__)


# Tell Python which columns it should use to track each table.
# Each table has a primary key and an incremental timestamp.
TABLE_CONFIG = {
    "users": ("user_id", "updated_at"),
    "restaurants": ("restaurant_id", "updated_at"),
    "orders": ("order_id", "updated_at"),
    "order_items": ("order_item_id", "created_at"),
    "payments": ("payment_id", "updated_at"),
    "couriers": ("courier_id", "created_at"),
}


def get_arrow_type(
    postgres_type: str,
    precision: int | None,
    scale: int | None,
) -> pa.DataType:
    """Find the matching PyArrow data type."""

    # Store UUIDs and text as strings.
    if postgres_type in ("uuid", "varchar", "text", "bpchar"):
        return pa.string()

    # Store PostgreSQL integers as integers.
    if postgres_type == "int4":
        return pa.int32()

    # Keep True and False values as booleans.
    if postgres_type == "bool":
        return pa.bool_()

    # Keep the exact decimal places of money and coordinates.
    if postgres_type == "numeric":
        if precision is None or scale is None:
            raise ValueError("Numeric precision and scale are required.")

        return pa.decimal128(precision, scale)

    # Store timestamps using the UTC time zone.
    if postgres_type == "timestamptz":
        return pa.timestamp("us", tz="UTC")

    # Stop if we encounter a data type we do not understand.
    raise ValueError(f"Unsupported PostgreSQL type: {postgres_type}")


def get_arrow_schema(
    connection: Connection,
    schema_name: str,
    table_name: str,
) -> pa.Schema:
    """Build a PyArrow schema using PostgreSQL column definitions."""

    # Ask PostgreSQL for information about the table's columns.
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT
                column_name,
                udt_name,
                numeric_precision,
                numeric_scale
            FROM information_schema.columns
            WHERE table_schema = %s
              AND table_name = %s
            ORDER BY ordinal_position
            """,
            (schema_name, table_name),
        )

        columns = cursor.fetchall()

    # Stop if the table has no visible columns.
    if not columns:
        raise ValueError(f"No columns found for {table_name}")

    # This list will hold our PyArrow column definitions.
    fields = []

    for column_name, postgres_type, precision, scale in columns:
        # Find the matching PyArrow data type.
        arrow_type = get_arrow_type(
            postgres_type,
            precision,
            scale,
        )

        # Add the column name and its data type.
        fields.append(pa.field(column_name, arrow_type))

    # Combine all the column definitions into one schema.
    return pa.schema(fields)


def convert_to_arrow(
    rows: list[dict[str, object]],
    arrow_schema: pa.Schema,
) -> pa.Table:
    """Convert PostgreSQL records into a PyArrow table."""

    # Change UUID objects into ordinary text.
    for row in rows:
        for column_name, value in row.items():
            if isinstance(value, UUID):
                row[column_name] = str(value)

    # Create a table using our column definitions.
    return pa.Table.from_pylist(
        rows,
        schema=arrow_schema,
    )


def create_parquet_bytes(
    table: pa.Table,
    compression: str,
) -> bytes:
    """Create a Parquet file in memory."""

    # Create a temporary space in memory for the file.
    buffer = pa.BufferOutputStream()

    # Write the table into that space as Parquet.
    pq.write_table(
        table,
        buffer,
        compression=compression,
    )

    # Return the file contents as bytes.
    return buffer.getvalue().to_pybytes()


def upload_batch(
    rows: list[dict[str, object]],
    arrow_schema: pa.Schema,
    table_name: str,
    loader: S3Loader,
    pipeline_settings: PipelineSettings,
) -> None:
    """Convert a batch of records to Parquet and upload it."""

    # Convert the database records into a PyArrow table.
    table = convert_to_arrow(rows, arrow_schema)

    # Create Parquet bytes before adding the load timestamp.
    original_data = create_parquet_bytes(
        table,
        pipeline_settings.parquet_compression,
    )

    # Create a fingerprint that identifies this group of records.
    fingerprint = hashlib.sha256(original_data).hexdigest()

    # Use the fingerprint to create a repeatable filename.
    key = f"postgres/{table_name}/{fingerprint}.parquet"

    # Record the time we loaded this batch.
    loaded_at = datetime.now(UTC)

    # Create a load timestamp for every record.
    load_timestamps = pa.array(
        [loaded_at] * table.num_rows,
        type=pa.timestamp("us", tz="UTC"),
    )

    # Add the load timestamp as a new column.
    table = table.append_column("_loaded_at", load_timestamps)

    # Convert the final table into Parquet bytes.
    parquet_data = create_parquet_bytes(
        table,
        pipeline_settings.parquet_compression,
    )

    # Provide additional information about the file.
    metadata = {
        "source": "postgres",
        "table_name": table_name,
        "loaded_at": loaded_at.isoformat(),
        "row_count": str(table.num_rows),
    }

    # Use our existing S3 loader to upload the file.
    loader.upload(
        key=key,
        data=parquet_data,
        metadata=metadata,
    )


def extract_table(
    connection: Connection,
    schema_name: str,
    table_name: str,
    primary_key: str,
    incremental_column: str,
    cutoff: datetime,
    loader: S3Loader,
    watermark_store: WatermarkStore,
    pipeline_settings: PipelineSettings,
) -> int:
    """Extract new or changed records from one table."""

    # Find where we stopped during the previous extraction.
    previous_watermark = watermark_store.load(table_name)

    # Do not move a watermark backwards.
    if previous_watermark is not None and cutoff <= previous_watermark:
        logger.info("Extraction already completed for %s", table_name)
        return 0

    # Find the correct data types for this table.
    arrow_schema = get_arrow_schema(
        connection,
        schema_name,
        table_name,
    )

    # Build the query using the correct schema and table name.
    query = sql.SQL("SELECT * FROM {} WHERE {} < %s").format(
        sql.Identifier(schema_name, table_name),
        sql.Identifier(incremental_column),
    )

    # The upper timestamp limits how far this extraction can go.
    parameters = [cutoff]

    # If we have extracted this table before,
    # read only recent records and changed records.
    if previous_watermark is not None:
        # Look back one hour to help capture late-arriving changes.
        start_time = previous_watermark - timedelta(hours=1)

        query += sql.SQL(" AND {} >= %s").format(sql.Identifier(incremental_column))

        parameters.append(start_time)

    # Read records in a consistent order.
    query += sql.SQL(" ORDER BY {}, {}").format(
        sql.Identifier(incremental_column),
        sql.Identifier(primary_key),
    )

    total_rows = 0

    # A named cursor allows us to fetch smaller groups of records.
    with connection.cursor(
        name=f"extract_{table_name}",
        row_factory=dict_row,
    ) as cursor:
        cursor.execute(query, parameters)

        while True:
            # Collect the next group of records.
            rows = cursor.fetchmany(pipeline_settings.extract_batch_size)

            # Stop when PostgreSQL has no more records to return.
            if not rows:
                break

            # Convert the records and upload them to S3.
            upload_batch(
                rows,
                arrow_schema,
                table_name,
                loader,
                pipeline_settings,
            )

            total_rows += len(rows)

            logger.info(
                "%s | Processed %d records",
                table_name,
                total_rows,
            )

    # Save our progress ONLY after all batches have succeeded.
    watermark_store.save(table_name, cutoff)

    logger.info(
        "Completed %s | Total records: %d",
        table_name,
        total_rows,
    )

    return total_rows


def run_extraction() -> None:
    """Extract all six PostgreSQL business tables."""

    # Load our reusable application settings.
    pipeline_settings = PipelineSettings()
    aws_source_settings = AWSSourceSettings()
    aws_target_settings = AWSTargetSettings()
    postgres_settings = PostgresSettings()

    # Prepare our S3 loader and watermark utility.
    loader = S3Loader(aws_target_settings)
    watermark_store = WatermarkStore(aws_target_settings)

    grand_total = 0

    # Connect securely to the instructor's PostgreSQL database.
    with get_postgres_connection(aws_source_settings) as connection:
        # Get the current time from PostgreSQL.
        with connection.cursor() as cursor:
            cursor.execute("SET LOCAL statement_timeout = '60s'")
            cursor.execute("SELECT CURRENT_TIMESTAMP")

            result = cursor.fetchone()

            if result is None:
                raise RuntimeError("Could not determine extraction time.")

            cutoff = result[0]

        logger.info("Extraction cutoff: %s", cutoff)

        # Process each of our six tables.
        for table_name, configuration in TABLE_CONFIG.items():
            primary_key, incremental_column = configuration

            logger.info("Starting extraction: %s", table_name)

            rows_processed = extract_table(
                connection=connection,
                schema_name=postgres_settings.postgres_source_schema,
                table_name=table_name,
                primary_key=primary_key,
                incremental_column=incremental_column,
                cutoff=cutoff,
                loader=loader,
                watermark_store=watermark_store,
                pipeline_settings=pipeline_settings,
            )

            grand_total += rows_processed

    logger.info(
        "PostgreSQL extraction completed | Total records: %d",
        grand_total,
    )


def main() -> None:
    """Start the extraction process."""

    settings = PipelineSettings()

    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    run_extraction()


if __name__ == "__main__":
    main()
