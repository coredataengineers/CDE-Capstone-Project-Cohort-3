"""Extract Parquet datasets from the CDEBite source S3 bucket."""

import hashlib
import io
import logging
from datetime import UTC, datetime
from typing import Any

import boto3
import pyarrow as pa
import pyarrow.parquet as pq

from cdebite.config.settings import (
    AWSSourceSettings,
    AWSTargetSettings,
    PipelineSettings,
)
from cdebite.loaders.s3_loader import S3Loader

logger = logging.getLogger(__name__)


class S3Extractor:
    """Read source Parquet files and send them to our raw data lake."""

    def __init__(
        self,
        source_settings: AWSSourceSettings,
        pipeline_settings: PipelineSettings,
        loader: S3Loader,
    ) -> None:
        """Prepare the extractor for use."""

        # Remember the source bucket name.
        self.source_bucket = source_settings.source_s3_bucket

        # Remember the compression method for our Parquet files.
        self.compression = pipeline_settings.parquet_compression

        # Keep the loader so we can send files to our personal bucket.
        self.loader = loader

        # Use the source AWS profile to access the source data.
        session = boto3.Session(
            profile_name=source_settings.aws_source_profile,
            region_name=source_settings.aws_source_region,
        )

        # Create a client that can read the source S3 bucket.
        self.source_client = session.client("s3")

    def get_destination_key(self, source_object: dict[str, Any]) -> str:
        """Create a name that identifies a particular source file version."""

        source_key = source_object["Key"]

        # Collect information that helps identify this file version.
        version_information = (
            f"{source_object['ETag']}-"
            f"{source_object['Size']}-"
            f"{source_object['LastModified'].isoformat()}"
        )

        # Create a digital fingerprint from the version information.
        fingerprint = hashlib.sha256(version_information.encode("utf-8")).hexdigest()

        # Remove the source top-level folder name.
        relative_key = source_key.removeprefix("cdebite/")

        # Remove the .parquet extension before adding the fingerprint.
        filename = relative_key.removesuffix(".parquet")

        # Keep the original folder structure and add the version fingerprint.
        return f"s3/{filename}-{fingerprint}.parquet"

    def list_existing_files(self, dataset_name: str) -> set[str]:
        """Find files already stored in our personal raw bucket."""

        existing_files: set[str] = set()

        # Ask our personal S3 client to list destination files.
        paginator = self.loader.s3_client.get_paginator("list_objects_v2")

        pages = paginator.paginate(
            Bucket=self.loader.bucket,
            Prefix=f"s3/{dataset_name}/",
        )

        # Remember the names of files that already exist.
        for page in pages:
            for obj in page.get("Contents", []):
                existing_files.add(obj["Key"])

        return existing_files

    def download_file(self, source_object: dict[str, Any]) -> bytes:
        """Download one Parquet file from the source bucket."""

        # Ask S3 to return the file.
        # IfMatch helps ensure the file has not changed since we listed it.
        response = self.source_client.get_object(
            Bucket=self.source_bucket,
            Key=source_object["Key"],
            IfMatch=source_object["ETag"],
        )

        # S3 returns a stream that contains the file contents.
        body = response["Body"]

        try:
            # Check that the source file version still matches our listing.
            if (
                response["LastModified"] != source_object["LastModified"]
                or response["ContentLength"] != source_object["Size"]
            ):
                raise RuntimeError("Source file changed during extraction.")

            # Read the complete file into memory.
            return body.read()

        finally:
            # Close the stream even if something went wrong.
            body.close()

    def prepare_parquet(
        self,
        data: bytes,
        source_object: dict[str, Any],
        loaded_at: datetime,
    ) -> tuple[bytes, int]:
        """Add ingestion information without cleaning the original records."""

        # Turn the downloaded bytes into a readable file in memory.
        buffer = io.BytesIO(data)

        # Read the original Parquet records.
        table = pq.ParquetFile(buffer).read()

        # Remember how many rows we received.
        row_count = table.num_rows

        # Read partition values from the source file path.
        partition_values = {}

        for part in source_object["Key"].split("/"):
            if "=" in part:
                name, value = part.split("=", 1)

                if name in ("year", "month", "day"):
                    partition_values[name] = int(value)

        # Some Parquet files store dates in the folder names only.
        # Add those values as columns if the columns are missing.
        for name in ("year", "month", "day"):
            if name not in table.column_names:
                table = table.append_column(
                    name,
                    pa.array(
                        [partition_values[name]] * row_count,
                        type=pa.int32(),
                    ),
                )

        # Prepare the extra information we want to record.
        audit_columns = {
            "_loaded_at": pa.array(
                [loaded_at] * row_count,
                type=pa.timestamp("us", tz="UTC"),
            ),
            "_source_key": pa.array(
                [source_object["Key"]] * row_count,
                type=pa.string(),
            ),
            "_source_last_modified": pa.array(
                [source_object["LastModified"]] * row_count,
                type=pa.timestamp("us", tz="UTC"),
            ),
        }

        # Add the metadata without replacing existing source columns.
        for name, values in audit_columns.items():
            if name in table.column_names:
                raise ValueError(f"Source column already exists: {name}")

            table = table.append_column(name, values)

        # Create a new place in memory for the prepared Parquet file.
        output_buffer = pa.BufferOutputStream()

        # Write the records and metadata into Parquet format.
        pq.write_table(
            table,
            output_buffer,
            compression=self.compression,
        )

        # Return the prepared file and the number of rows.
        return output_buffer.getvalue().to_pybytes(), row_count

    def extract_dataset(self, dataset_name: str) -> None:
        """Extract new or changed files belonging to one dataset."""

        # Find files we have already ingested.
        existing_files = self.list_existing_files(dataset_name)

        # Find files in the source bucket.
        paginator = self.source_client.get_paginator("list_objects_v2")

        pages = paginator.paginate(
            Bucket=self.source_bucket,
            Prefix=f"cdebite/{dataset_name}/",
        )

        # Keep track of our progress.
        found_count = 0
        uploaded_count = 0
        skipped_count = 0
        uploaded_rows = 0

        for page in pages:
            for source_object in page.get("Contents", []):
                source_key = source_object["Key"]

                # Ignore anything that is not a Parquet file.
                if not source_key.endswith(".parquet"):
                    continue

                found_count += 1

                # Create the destination name for this source version.
                destination_key = self.get_destination_key(source_object)

                # Skip files that have already been collected.
                if destination_key in existing_files:
                    skipped_count += 1
                    continue

                # Download the original file.
                data = self.download_file(source_object)

                # Record the current time in UTC.
                loaded_at = datetime.now(UTC)

                # Prepare the Parquet file with extra ingestion information.
                prepared_data, row_count = self.prepare_parquet(
                    data,
                    source_object,
                    loaded_at,
                )

                # Prepare descriptive information for S3.
                metadata = {
                    "source": "s3",
                    "dataset": dataset_name,
                    "source_key": source_key,
                    "loaded_at": loaded_at.isoformat(),
                }

                # Ask our reusable loader to upload the prepared file.
                uploaded = self.loader.upload(
                    key=destination_key,
                    data=prepared_data,
                    metadata=metadata,
                )

                # Update our counters.
                if uploaded:
                    uploaded_count += 1
                    uploaded_rows += row_count
                else:
                    skipped_count += 1

                existing_files.add(destination_key)

        # Report an error if the expected dataset cannot be found.
        if found_count == 0:
            raise RuntimeError(f"No Parquet files found for {dataset_name}")

        # Record the final results for this dataset.
        logger.info(
            "Dataset=%s | Found=%d | Uploaded=%d | Skipped=%d | Rows loaded=%d",
            dataset_name,
            found_count,
            uploaded_count,
            skipped_count,
            uploaded_rows,
        )


def main() -> None:
    """Run the two S3 dataset extractions."""

    # Load the pipeline configuration.
    pipeline_settings = PipelineSettings()

    # Decide how our log messages should appear.
    logging.basicConfig(
        level=pipeline_settings.log_level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    # Load the configuration for both AWS accounts.
    source_settings = AWSSourceSettings()
    target_settings = AWSTargetSettings()

    # Create our previously tested S3 loader.
    loader = S3Loader(target_settings)

    # Create the extractor and give it everything it needs.
    extractor = S3Extractor(
        source_settings=source_settings,
        pipeline_settings=pipeline_settings,
        loader=loader,
    )

    # Extract both datasets.
    extractor.extract_dataset("app_events")
    extractor.extract_dataset("driver_gps_pings")


if __name__ == "__main__":
    main()
