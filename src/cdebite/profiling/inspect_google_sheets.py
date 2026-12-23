"""Check access to the four CDEBite spreadsheets."""

import logging

from googleapiclient.discovery import Resource

from cdebite.config.settings import GoogleSettings
from cdebite.utils.google_sheets_connection import (
    get_google_sheets_service,
)

logger = logging.getLogger(__name__)


def profile_worksheet(
    service: Resource,
    spreadsheet_id: str,
    worksheet_name: str,
) -> None:
    """Read and examine the structure of a worksheet."""

    # Ask Google for all the values inside the worksheet.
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

    # Collect the rows returned by Google.
    values = response.get("values", [])

    # Stop if the worksheet contains no data.
    if not values:
        logger.warning("Worksheet is empty")
        return

    # Separate the column names from the actual records.
    headers = values[0]
    rows = values[1:]

    logger.info("Total columns: %d", len(headers))
    logger.info("Total data rows: %d", len(rows))
    logger.info("Column names: %s", headers)

    # Check whether column names appear more than once.
    if len(headers) != len(set(headers)):
        logger.warning("Duplicate column names found")

    # Count rows with missing or unexpected cells.
    short_rows = 0
    long_rows = 0
    empty_rows = 0

    for row in rows:
        if len(row) < len(headers):
            short_rows += 1

        if len(row) > len(headers):
            long_rows += 1

        if not any(str(cell).strip() for cell in row):
            empty_rows += 1

    logger.info("Rows with fewer cells: %d", short_rows)
    logger.info("Rows with extra cells: %d", long_rows)
    logger.info("Completely empty rows: %d", empty_rows)

    # Count missing values in each column.
    for index, column_name in enumerate(headers):
        missing_count = 0

        for row in rows:
            # The cell may be missing or contain empty text.
            if index >= len(row) or not str(row[index]).strip():
                missing_count += 1

        logger.info(
            "Column: %s | Missing values: %d",
            column_name,
            missing_count,
        )


def inspect_spreadsheets() -> None:
    """Check the names and worksheet tabs of our spreadsheets."""

    # Load the spreadsheet IDs and credentials path.
    settings = GoogleSettings()

    # Connect each dataset name to its spreadsheet ID.
    spreadsheets = {
        "restaurant_commission_contracts": (
            settings.google_restaurant_commission_contracts_id
        ),
        "courier_shifts_incentives": (settings.google_courier_shifts_incentives_id),
        "support_refunds_disputes": (settings.google_support_refunds_disputes_id),
        "marketing_campaigns_promos": (settings.google_marketing_campaigns_promos_id),
    }

    # Create our Google Sheets client.
    service = get_google_sheets_service(settings)

    try:
        # Visit each spreadsheet one at a time.
        for dataset_name, spreadsheet_id in spreadsheets.items():
            # Ask Google for spreadsheet and worksheet names.
            response = (
                service.spreadsheets()
                .get(
                    spreadsheetId=spreadsheet_id,
                    fields="properties(title),sheets(properties(title))",
                )
                .execute(num_retries=3)
            )

            logger.info("Dataset: %s", dataset_name)

            logger.info(
                "Spreadsheet title: %s",
                response["properties"]["title"],
            )

            # Show the names of the tabs inside the spreadsheet.
            for sheet in response["sheets"]:
                # Get the name of the worksheet.
                worksheet_name = sheet["properties"]["title"]

                logger.info("Worksheet: %s", worksheet_name)

                # Examine the records inside the worksheet.
                profile_worksheet(
                    service=service,
                    spreadsheet_id=spreadsheet_id,
                    worksheet_name=worksheet_name,
                )

    finally:
        # Close the API client when we finish.
        service.close()


def main() -> None:
    """Start the spreadsheet inspection."""

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )

    inspect_spreadsheets()


if __name__ == "__main__":
    main()
