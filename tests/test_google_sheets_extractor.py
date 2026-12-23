"""Tests for the Google Sheets extractor."""

from datetime import UTC, datetime
from unittest.mock import Mock

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from cdebite.extractors.google_sheets_extractor import (
    create_arrow_table,
    create_parquet_bytes,
    extract_dataset,
    generate_content_hash,
)


@pytest.fixture
def sample_values() -> list[list[str]]:
    """Provide sample spreadsheet records."""

    return [
        ["product_id", "price"],
        ["P001", "15.50"],
        ["P002", "20.00"],
    ]


def test_content_hash(sample_values):
    """Identical data should produce identical hashes."""

    first_hash = generate_content_hash(sample_values)
    second_hash = generate_content_hash(sample_values)

    assert first_hash == second_hash

    # Change one cell in the spreadsheet.
    sample_values[1][1] = "25.00"

    changed_hash = generate_content_hash(sample_values)

    # Changed data must produce a different hash.
    assert first_hash != changed_hash


def test_create_arrow_table(sample_values):
    """Check that spreadsheet records become an Arrow table."""

    loaded_at = datetime.now(UTC)

    table = create_arrow_table(sample_values, loaded_at)

    assert table.num_rows == 2

    assert table.column_names == [
        "product_id",
        "price",
        "_loaded_at",
    ]

    # Make sure the original price is preserved as text.
    assert table["price"][0].as_py() == "15.50"

    assert table.schema.field("price").type == pa.string()

    # Make sure ingestion metadata was added.
    assert table["_loaded_at"][0].as_py() == loaded_at


def test_missing_cells():
    """Missing trailing cells should become null values."""

    values = [
        ["product_id", "price"],
        ["P001", "15.50"],
        ["P002"],
    ]

    table = create_arrow_table(
        values,
        datetime.now(UTC),
    )

    assert table.num_rows == 2

    # The missing price should become None.
    assert table["price"][1].as_py() is None


def test_parquet_conversion(sample_values):
    """Check that the generated Parquet file can be read."""

    table = create_arrow_table(
        sample_values,
        datetime.now(UTC),
    )

    parquet_data = create_parquet_bytes(
        table,
        compression="snappy",
    )

    # Read the generated Parquet bytes back into a table.
    recovered_table = pq.read_table(pa.BufferReader(parquet_data))

    assert recovered_table.equals(table)


@pytest.mark.parametrize(
    ("uploaded", "expected_rows"),
    [
        (True, 2),
        (False, 0),
    ],
)
def test_extract_dataset(
    sample_values,
    uploaded,
    expected_rows,
):
    """Test successful and duplicate uploads."""

    # Create a pretend Google Sheets client.
    service = Mock()

    service.spreadsheets().values().get().execute.return_value = {
        "values": sample_values
    }

    # Create a pretend S3 loader.
    loader = Mock()

    # Simulate the result of the upload.
    loader.upload.return_value = uploaded

    records = extract_dataset(
        service=service,
        loader=loader,
        dataset_name="test_products",
        spreadsheet_id="test-spreadsheet",
        compression="snappy",
    )

    assert records == expected_rows

    # Make sure the upload method was called once.
    loader.upload.assert_called_once()

    # Check the destination file name.
    upload_arguments = loader.upload.call_args.kwargs

    assert upload_arguments["key"].startswith("google_sheets/test_products/")

    assert upload_arguments["key"].endswith(".parquet")


def test_failed_upload(sample_values):
    """An upload failure must not be hidden."""

    service = Mock()

    service.spreadsheets().values().get().execute.return_value = {
        "values": sample_values
    }

    loader = Mock()

    # Simulate an upload error.
    loader.upload.side_effect = RuntimeError("Upload failed")

    # The extractor must allow the error to reach the caller.
    with pytest.raises(RuntimeError, match="Upload failed"):
        extract_dataset(
            service=service,
            loader=loader,
            dataset_name="test_products",
            spreadsheet_id="test-spreadsheet",
            compression="snappy",
        )
