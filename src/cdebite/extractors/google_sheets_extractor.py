"""Extract Google Sheets data into the S3 data lake."""

import hashlib
import io
import json
import logging
from datetime import UTC, datetime

import pyarrow as pa
import pyarrow.parquet as pq
from googleapiclient.discovery import Resource

from cdebite.config.settings import (
    AWSTargetSettings,
    GoogleSettings,
    PipelineSettings,
)
from cdebite.loaders.s3_loader import S3Loader
from cdebite.utils.google_sheets_connection import (
    get_google_sheets_service,
)

logger = logging.getLogger(__name__)


def read_worksheet(
    service: Resource,
    spreadsheet_id: str,
    worksheet_name: str,
) -> list[list[str]]:
    """Read the values inside a Google worksheet."""

    # Ask Google to return the spreadsheet rows.
    response = (
        service.spreadsheets()
        .values()
        .get(
            spreadsheetId=spreadsheet_id,
            range=f"'{worksheet_name}'",
            majorDimension="ROWS",
            valueRenderOption="FORMATTED_VALUE",
        )
        .execute(num_retries=3)
    )

    # Collect the returned rows.
    values = response.get("values", [])

    # Stop if Google returns no spreadsheet data.
    if not values:
        raise ValueError("The worksheet is empty")

    return values


def generate_content_hash(values: list[list[str]]) -> str:
    """Create a fingerprint of the spreadsheet contents."""

    # Convert the spreadsheet rows into text.
    content = json.dumps(values, ensure_ascii=False)

    # Convert the text into bytes and create a hash.
    content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()

    return content_hash


values = [
    ["product", "quantity"],
    ["Pen", "10"],
]


def create_arrow_table(
    values: list[list[str]],
    loaded_at: datetime,
) -> pa.Table:
    """Convert spreadsheet rows into a PyArrow table."""

    # The first row contains the column names.
    headers = values[0]

    # All remaining rows contain the records.
    rows = values[1:]

    # Make sure column names are not repeated.
    if len(headers) != len(set(headers)):
        raise ValueError("Duplicate column names found")

    # Make sure no column name is empty.
    if any(not header.strip() for header in headers):
        raise ValueError("Empty column name found")

    # Protect our ingestion metadata column.
    if "_loaded_at" in headers:
        raise ValueError("Reserved column _loaded_at already exists")

    # Create an empty dictionary to hold the columns.
    columns = {}

    # Prepare an empty list for each column.
    for header in headers:
        columns[header] = []

    # Visit each record.
    for row in rows:
        # Stop if a row contains more cells than expected.
        if len(row) > len(headers):
            raise ValueError("Row contains unexpected extra cells")

        # Visit each column in the record.
        for index, header in enumerate(headers):
            if index < len(row):
                columns[header].append(row[index])
            else:
                # Use None when Google omits a trailing cell.
                columns[header].append(None)

    # Keep the original displayed values as text.
    arrays = {}

    for header in headers:
        arrays[header] = pa.array(
            columns[header],
            type=pa.string(),
        )

    # Add the time when these records were ingested.
    arrays["_loaded_at"] = pa.array(
        [loaded_at] * len(rows),
        type=pa.timestamp("us", tz="UTC"),
    )

    # Convert the dictionary into a PyArrow table.
    return pa.table(arrays)


def create_parquet_bytes(
    table: pa.Table,
    compression: str,
) -> bytes:
    """Create a Parquet file inside memory."""

    # Create an empty file inside memory.
    buffer = io.BytesIO()

    # Write our table into that file.
    pq.write_table(
        table,
        buffer,
        compression=compression,
    )

    # Return the contents of the Parquet file.
    return buffer.getvalue()


def extract_dataset(
    service: Resource,
    loader: S3Loader,
    dataset_name: str,
    spreadsheet_id: str,
    compression: str,
) -> int:
    """Extract one spreadsheet and upload it to S3."""

    logger.info("Starting extraction: %s", dataset_name)

    # Read the worksheet from Google.
    values = read_worksheet(
        service=service,
        spreadsheet_id=spreadsheet_id,
        worksheet_name="Sheet1",
    )

    # Create the hash before adding the load time.
    content_hash = generate_content_hash(values)

    # Record the current time in UTC.
    loaded_at = datetime.now(UTC)

    # Convert the spreadsheet into a PyArrow table.
    table = create_arrow_table(values, loaded_at)

    # Convert the table into a Parquet file.
    parquet_data = create_parquet_bytes(
        table,
        compression,
    )

    # Decide where the file will be stored in S3.
    key = f"google_sheets/{dataset_name}/{content_hash}.parquet"

    # Send the file to our existing S3 loader.
    uploaded = loader.upload(
        key=key,
        data=parquet_data,
        metadata={
            "source": "google_sheets",
            "dataset": dataset_name,
            "loaded_at": loaded_at.isoformat(),
            "row_count": str(table.num_rows),
        },
    )

    # An identical file may already exist.
    if not uploaded:
        logger.info("Dataset unchanged: %s", dataset_name)
        return 0

    logger.info(
        "Completed %s | Records uploaded: %d",
        dataset_name,
        table.num_rows,
    )

    return table.num_rows


def extract_google_sheets() -> int:
    """Extract all four CDEBite spreadsheets."""

    # Load the configuration.
    google_settings = GoogleSettings()
    target_settings = AWSTargetSettings()
    pipeline_settings = PipelineSettings()

    # Connect each dataset name to its spreadsheet ID.
    spreadsheets = {
        "restaurant_commission_contracts": (
            google_settings.google_restaurant_commission_contracts_id
        ),
        "courier_shifts_incentives": (
            google_settings.google_courier_shifts_incentives_id
        ),
        "support_refunds_disputes": (
            google_settings.google_support_refunds_disputes_id
        ),
        "marketing_campaigns_promos": (
            google_settings.google_marketing_campaigns_promos_id
        ),
    }

    # Create the Google API client.
    service = get_google_sheets_service(google_settings)

    # Create the destination S3 loader.
    loader = S3Loader(target_settings)

    total_records = 0

    try:
        # Extract each spreadsheet one at a time.
        for dataset_name, spreadsheet_id in spreadsheets.items():
            records = extract_dataset(
                service=service,
                loader=loader,
                dataset_name=dataset_name,
                spreadsheet_id=spreadsheet_id,
                compression=pipeline_settings.parquet_compression,
            )

            total_records += records

    finally:
        # Close the Google API client.
        service.close()

    logger.info(
        "Google Sheets extraction completed | Total records uploaded: %d",
        total_records,
    )

    return total_records


def main() -> None:
    """Start the Google Sheets extraction."""

    settings = PipelineSettings()

    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    extract_google_sheets()


if __name__ == "__main__":
    main()
