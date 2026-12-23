"""Upload raw data to the CDEBite S3 data lake."""

import logging

import boto3
from botocore.exceptions import ClientError

from cdebite.config.settings import AWSTargetSettings

# Create a logger to record what happens in this script.
logger = logging.getLogger(__name__)


class S3Loader:
    """Load raw data into our personal S3 bucket."""

    def __init__(self, settings: AWSTargetSettings) -> None:
        """Prepare the S3 loader for use."""

        # Get the name of our personal S3 bucket from settings.
        self.bucket = settings.raw_s3_bucket

        # Tell Boto3 which AWS profile and region to use.
        session = boto3.Session(
            profile_name=settings.aws_target_profile,
            region_name=settings.aws_target_region,
        )

        # Create a client that allows Python to communicate with S3.
        self.s3_client = session.client("s3")

    def upload(
        self,
        key: str,
        data: bytes,
        metadata: dict[str, str],
    ) -> bool:
        """Upload data to S3 without overwriting an existing file."""

        # Try to upload the file to our personal S3 bucket.
        try:
            self.s3_client.put_object(
                Bucket=self.bucket,  # Where to save the file.
                Key=key,  # The name and path of the file in S3.
                Body=data,  # The actual contents of the file.
                IfNoneMatch="*",  # Do not overwrite an existing file.
                ServerSideEncryption="AES256",  # Protect the stored data.
                Metadata=metadata,  # Extra information about the file.
            )

            # Record a message if the upload is successful.
            logger.info(
                "Successfully uploaded %s to bucket %s",
                key,
                self.bucket,
            )

            # True means a new file was successfully uploaded.
            return True

        # Catch an error if AWS rejects the upload request.
        except ClientError as error:
            # Get the error code to find out what went wrong.
            error_code = error.response["Error"]["Code"]

            # Check if AWS rejected the upload because the file exists.
            if error_code in ("PreconditionFailed", "412"):
                # Record that we are skipping an existing file.
                logger.info(
                    "Skipping existing object: %s",
                    key,
                )

                # False means no new file was uploaded.
                return False

            # If something else went wrong, record the error.
            logger.exception(
                "Failed to upload %s to bucket %s",
                key,
                self.bucket,
            )

            # Pass the error back so the pipeline knows the upload failed.
            raise
