"""Test the PostgreSQL extraction process."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from unittest.mock import MagicMock

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from cdebite.config.settings import PipelineSettings
from cdebite.extractors import postgres_extractor


def test_postgres_data_types() -> None:
    """Check that PostgreSQL types are converted correctly."""

    # Check text and unique identifiers.
    assert postgres_extractor.get_arrow_type("uuid", None, None) == pa.string()

    # Check integer values.
    assert postgres_extractor.get_arrow_type("int4", 32, 0) == pa.int32()

    # Check monetary amounts.
    assert postgres_extractor.get_arrow_type("numeric", 10, 2) == pa.decimal128(10, 2)

    # Check timestamps.
    assert postgres_extractor.get_arrow_type("timestamptz", None, None) == pa.timestamp(
        "us", tz="UTC"
    )


def test_upload_batch() -> None:
    """Check the Parquet file created before uploading."""

    # Create a pretend S3 loader.
    loader = MagicMock()

    # Create a fake customer order.
    rows = [
        {
            "order_id": "test-order-001",
            "total_amount": Decimal("25.50"),
        }
    ]

    # Define the columns and their data types.
    arrow_schema = pa.schema(
        [
            pa.field("order_id", pa.string()),
            pa.field("total_amount", pa.decimal128(10, 2)),
        ]
    )

    settings = PipelineSettings()

    # Process our pretend order.
    postgres_extractor.upload_batch(
        rows,
        arrow_schema,
        "orders",
        loader,
        settings,
    )

    # Check that Python attempted to upload exactly one file.
    loader.upload.assert_called_once()

    # Collect the file that would have been uploaded.
    upload_arguments = loader.upload.call_args.kwargs
    parquet_data = upload_arguments["data"]

    # Read the Parquet file directly from memory.
    table = pq.read_table(pa.BufferReader(parquet_data))

    # Check the record and its metadata.
    assert table.num_rows == 1
    assert "_loaded_at" in table.column_names
    assert table["total_amount"][0].as_py() == Decimal("25.50")

    # Check that the file is going into the correct S3 location.
    assert upload_arguments["key"].startswith("postgres/orders/")


@pytest.fixture
def extraction_dependencies():
    """Prepare pretend database and S3 components."""

    connection = MagicMock()
    loader = MagicMock()
    watermark_store = MagicMock()

    # Pretend that the previous extraction finished yesterday.
    watermark_store.load.return_value = datetime(2026, 12, 18, tzinfo=UTC)

    # Create a pretend database cursor.
    cursor = connection.cursor.return_value.__enter__.return_value

    # Return one order, then an empty batch.
    cursor.fetchmany.side_effect = [
        [{"order_id": "test-order-001"}],
        [],
    ]

    return connection, loader, watermark_store


def test_incremental_extraction(
    extraction_dependencies,
    monkeypatch,
) -> None:
    """Check that extraction uses the previous watermark."""

    connection, loader, watermark_store = extraction_dependencies

    # Replace schema discovery with a pretend schema.
    monkeypatch.setattr(
        postgres_extractor,
        "get_arrow_schema",
        MagicMock(return_value=pa.schema([])),
    )

    # Pretend that the upload succeeds.
    monkeypatch.setattr(
        postgres_extractor,
        "upload_batch",
        MagicMock(),
    )

    cutoff = datetime(2026, 12, 19, tzinfo=UTC)

    total = postgres_extractor.extract_table(
        connection=connection,
        schema_name="cde_capstone_project",
        table_name="orders",
        primary_key="order_id",
        incremental_column="updated_at",
        cutoff=cutoff,
        loader=loader,
        watermark_store=watermark_store,
        pipeline_settings=PipelineSettings(),
    )

    # Check that the new order was processed.
    assert total == 1

    # Check the timestamp values sent to PostgreSQL.
    cursor = connection.cursor.return_value.__enter__.return_value
    parameters = cursor.execute.call_args.args[1]

    expected_start = watermark_store.load.return_value - timedelta(hours=1)

    assert parameters == [cutoff, expected_start]

    # Check that the watermark was advanced.
    watermark_store.save.assert_called_once_with("orders", cutoff)


def test_failed_upload_preserves_watermark(
    extraction_dependencies,
    monkeypatch,
) -> None:
    """Check that a failed upload does not advance progress."""

    connection, loader, watermark_store = extraction_dependencies

    monkeypatch.setattr(
        postgres_extractor,
        "get_arrow_schema",
        MagicMock(return_value=pa.schema([])),
    )

    # Pretend that S3 failed to upload the records.
    monkeypatch.setattr(
        postgres_extractor,
        "upload_batch",
        MagicMock(side_effect=RuntimeError("Upload failed")),
    )

    # Expect the extractor to report the failure.
    with pytest.raises(RuntimeError, match="Upload failed"):
        postgres_extractor.extract_table(
            connection=connection,
            schema_name="cde_capstone_project",
            table_name="orders",
            primary_key="order_id",
            incremental_column="updated_at",
            cutoff=datetime(2026, 12, 19, tzinfo=UTC),
            loader=loader,
            watermark_store=watermark_store,
            pipeline_settings=PipelineSettings(),
        )

    # Make sure the watermark was NOT updated.
    watermark_store.save.assert_not_called()
