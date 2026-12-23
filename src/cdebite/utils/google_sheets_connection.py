"""Create a connection to the Google Sheets API."""

import logging

from google.oauth2 import service_account
from googleapiclient.discovery import Resource, build

from cdebite.config.settings import GoogleSettings

logger = logging.getLogger(__name__)


def get_google_sheets_service(
    settings: GoogleSettings,
) -> Resource:
    """Create a client for reading Google Sheets."""

    # We only want to read the spreadsheets.
    scopes = ["https://www.googleapis.com/auth/spreadsheets.readonly"]

    # Read the credentials from our private JSON file.
    credentials = service_account.Credentials.from_service_account_file(
        str(settings.google_application_credentials),
        scopes=scopes,
    )

    # Create the object that will communicate with Google Sheets.
    service = build(
        "sheets",
        "v4",
        credentials=credentials,
        cache_discovery=False,
    )

    logger.info("Google Sheets API client created successfully")

    return service
