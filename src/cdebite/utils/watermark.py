"""Remember how far our PostgreSQL extraction has reached."""

import json
import logging
from datetime import UTC, datetime

import boto3
from botocore.exceptions import ClientError

from cdebite.config.settings import AWSTargetSettings

logger = logging.getLogger(__name__)


class WatermarkStore:
    """Read and save extraction progress in S3."""

    def __init__(self, settings: AWSTargetSettings) -> None:
        # Remember the name of our personal S3 bucket.
        self.bucket = settings.raw_s3_bucket

        # Connect to our personal AWS account.
        session = boto3.Session(
            profile_name=settings.aws_target_profile,
            region_name=settings.aws_target_region,
        )

        self.s3_client = session.client("s3")

    def load(self, table_name: str) -> datetime | None:
        """Read the last saved watermark for a table."""

        # Each table has its own bookmark file.
        key = f"_state/postgres/{table_name}.json"

        try:
            # Ask S3 for the bookmark file.
            response = self.s3_client.get_object(
                Bucket=self.bucket,
                Key=key,
            )

        except ClientError as error:
            error_code = error.response["Error"]["Code"]

            # No bookmark means this table has not been processed before.
            if error_code == "NoSuchKey":
                logger.info("No watermark found for %s", table_name)
                return None

            # Do not hide other errors, such as permission problems.
            raise

        # Read the file and close the response stream.
        body = response["Body"]

        try:
            data = json.loads(body.read())
        finally:
            body.close()

        # Change the saved text back into a Python datetime.
        watermark = datetime.fromisoformat(data["watermark"])

        if watermark.tzinfo is None:
            raise ValueError("Watermark must include a timezone.")

        logger.info(
            "Loaded watermark for %s: %s",
            table_name,
            watermark,
        )

        return watermark

    def save(self, table_name: str, watermark: datetime) -> None:
        """Save the progress after a successful extraction."""

        if watermark.tzinfo is None:
            raise ValueError("Watermark must include a timezone.")

        # Find the bookmark file belonging to this table.
        key = f"_state/postgres/{table_name}.json"

        # Turn the timestamp into text that JSON can store.
        data = {"watermark": watermark.astimezone(UTC).isoformat()}

        # Save our updated bookmark in S3.
        self.s3_client.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=json.dumps(data).encode("utf-8"),
            ContentType="application/json",
            ServerSideEncryption="AES256",
        )

        logger.info(
            "Saved watermark for %s: %s",
            table_name,
            watermark,
        )
