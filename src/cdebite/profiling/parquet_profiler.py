"""Profile Parquet file metadata, schemas and data quality."""

import logging
from pathlib import Path
from typing import BinaryIO

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

logger = logging.getLogger(__name__)


def profile_parquet_metadata(
    source: Path | BinaryIO,
) -> dict[str, object]:
    """Inspect Parquet metadata without decoding every record."""
    parquet_file = pq.ParquetFile(source)
    metadata = parquet_file.metadata
    schema = parquet_file.schema_arrow

    num_rows = metadata.num_rows
    num_columns = len(schema)
    num_row_groups = parquet_file.num_row_groups

    columns: list[dict[str, str]] = []
    for field in schema:
        columns.append(
            {
                "name": field.name,
                "type": str(field.type),
            }
        )

    logger.info(
        "Parquet metadata | rows=%d | columns=%d | row_groups=%d",
        num_rows,
        num_columns,
        num_row_groups,
    )

    return {
        "num_rows": num_rows,
        "num_columns": num_columns,
        "num_row_groups": num_row_groups,
        "columns": columns,
    }


def profile_columns(
    table: pa.Table,
) -> list[dict[str, object]]:
    """Calculate column-level data quality statistics."""
    total_rows = table.num_rows
    results: list[dict[str, object]] = []

    for index in range(table.num_columns):
        field = table.schema.field(index)
        column_data = table.column(index)

        column_name = field.name
        column_type = str(field.type)
        null_count = column_data.null_count

        if total_rows == 0:
            null_pct = 0.0
        else:
            null_pct = round((null_count / total_rows) * 100, 2)

        results.append(
            {
                "column": column_name,
                "type": column_type,
                "null_count": null_count,
                "null_pct": null_pct,
            }
        )

    return results


def profile_duplicates(
    table: pa.Table,
    key_columns: list[str],
) -> dict[str, object]:
    """Identify duplicate records using selected key columns."""
    if len(key_columns) == 0:
        raise ValueError("key_columns cannot be empty.")

    for col_name in key_columns:
        if col_name not in table.column_names:
            raise ValueError(f"Key column '{col_name}' not found in table.")

    total_rows = table.num_rows
    if total_rows == 0:
        return {
            "key_columns": key_columns,
            "total_rows": 0,
            "distinct_count": 0,
            "duplicate_count": 0,
            "duplicate_pct": 0.0,
        }

    key_table = table.select(key_columns)
    distinct_count = key_table.group_by(key_columns).aggregate([]).num_rows
    duplicate_count = total_rows - distinct_count
    duplicate_pct = round((duplicate_count / total_rows) * 100, 2)

    return {
        "key_columns": key_columns,
        "total_rows": total_rows,
        "distinct_count": distinct_count,
        "duplicate_count": duplicate_count,
        "duplicate_pct": duplicate_pct,
    }


def profile_timestamp_range(
    table: pa.Table,
    timestamp_column: str,
) -> dict[str, object]:
    """Determine the earliest and latest timestamps."""
    if timestamp_column not in table.column_names:
        raise ValueError(f"Timestamp column '{timestamp_column}' not found in table.")

    column_type = table.schema.field(timestamp_column).type
    if not (pa.types.is_timestamp(column_type) or pa.types.is_date(column_type)):
        raise TypeError(
            f"Column '{timestamp_column}' must be a timestamp or date type, got {column_type}."
        )

    column_data = table.column(timestamp_column)
    if table.num_rows == 0 or column_data.null_count == table.num_rows:
        return {
            "column": timestamp_column,
            "min_timestamp": None,
            "max_timestamp": None,
        }

    min_timestamp = pc.min(column_data).as_py()
    max_timestamp = pc.max(column_data).as_py()

    return {
        "column": timestamp_column,
        "min_timestamp": min_timestamp,
        "max_timestamp": max_timestamp,
    }


def profile_parquet_file(
    source: Path | BinaryIO,
    key_columns: list[str] | None = None,
    timestamp_column: str | None = None,
    metadata_only: bool = False,
) -> dict[str, object]:
    """Coordinate metadata and content profiling."""
    logger.info("Starting Parquet profiling for %s", source)

    metadata = profile_parquet_metadata(source)
    if metadata_only:
        logger.info("Completed metadata-only Parquet profiling.")
        return {"metadata": metadata}

    # Rewind in-memory or open file streams back to byte 0 before reading rows
    if not isinstance(source, Path) and hasattr(source, "seek"):
        source.seek(0)

    table = pq.read_table(source)
    column_profiles = profile_columns(table)

    duplicates: dict[str, object] | None = None
    if key_columns:
        duplicates = profile_duplicates(table, key_columns)

    timestamp_range: dict[str, object] | None = None
    if timestamp_column is not None:
        timestamp_range = profile_timestamp_range(table, timestamp_column)

    report: dict[str, object] = {
        "metadata": metadata,
        "columns": column_profiles,
        "duplicates": duplicates,
        "timestamp_range": timestamp_range,
    }

    logger.info("Completed full Parquet profiling | rows=%d", table.num_rows)
    return report
