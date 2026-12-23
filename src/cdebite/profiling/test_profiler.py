"""Run S3 and Parquet profiling for App Events and Driver GPS Pings."""

import io
import logging
from pprint import pprint

import boto3

from cdebite.config.settings import AWSSourceSettings, PipelineSettings
from cdebite.profiling.parquet_profiler import profile_parquet_file
from cdebite.profiling.s3_profiler import profile_s3_dataset

logger = logging.getLogger(__name__)


def list_parquet_keys(
    session: boto3.Session,
    bucket: str,
    prefix: str,
) -> list[str]:
    """Return a sorted list of .parquet object keys under an S3 prefix."""
    s3_client = session.client("s3")
    paginator = s3_client.get_paginator("list_objects_v2")
    pages = paginator.paginate(Bucket=bucket, Prefix=prefix)

    parquet_keys: list[str] = []
    for page in pages:
        for obj in page.get("Contents", []):
            key = str(obj["Key"])
            if key.endswith(".parquet"):
                parquet_keys.append(key)

    return sorted(parquet_keys)


def download_s3_file_to_memory(
    session: boto3.Session,
    bucket: str,
    key: str,
) -> io.BytesIO:
    """Download an S3 object into an in-memory binary stream."""
    s3_client = session.client("s3")
    response = s3_client.get_object(Bucket=bucket, Key=key)
    body = response["Body"]
    try:
        file_bytes = body.read()
    finally:
        body.close()

    return io.BytesIO(file_bytes)


def show_bucket_structure(
    session: boto3.Session,
    bucket: str,
) -> None:
    """Diagnostic helper to print folder prefixes inside an S3 bucket."""
    s3_client = session.client("s3")
    response = s3_client.list_objects_v2(Bucket=bucket, Delimiter="/")

    logger.info("Checking folders in s3://%s/", bucket)
    top_folders = response.get("CommonPrefixes", [])

    if len(top_folders) == 0:
        logger.info("No folders found. Showing first 5 files at root.")
        for obj in response.get("Contents", [])[:5]:
            print(f"  - {obj['Key']}")
        return

    for item in top_folders:
        folder = str(item["Prefix"])
        print(f"  - Top folder: '{folder}'")

        sub_response = s3_client.list_objects_v2(
            Bucket=bucket,
            Prefix=folder,
            Delimiter="/",
        )
        sub_folders = sub_response.get("CommonPrefixes", [])
        if len(sub_folders) > 0:
            for sub_item in sub_folders[:5]:
                print(f"      -> Subfolder: '{sub_item['Prefix']}'")
        else:
            sample_files = sub_response.get("Contents", [])
            if len(sample_files) > 0:
                print(f"      -> Sample file: '{sample_files[0]['Key']}'")


def profile_dataset(
    dataset_name: str,
    prefix: str,
    aws_settings: AWSSourceSettings,
    session: boto3.Session,
    key_columns: list[str] | None = None,
    timestamp_column: str | None = None,
) -> None:
    """Run and print S3 and Parquet profiling results for one dataset."""
    logger.info("Profiling dataset: %s (prefix=%s)", dataset_name, prefix)

    # 1. Run S3 metadata profiling (file count, size in MiB, date partitions)
    s3_result = profile_s3_dataset(settings=aws_settings, prefix=prefix)
    print(f"\n--- {dataset_name}: S3 Profiling Result ---")
    pprint(s3_result)

    # 2. Find all .parquet files under this prefix
    parquet_keys = list_parquet_keys(
        session=session,
        bucket=aws_settings.source_s3_bucket,
        prefix=prefix,
    )
    if len(parquet_keys) == 0:
        logger.warning("No .parquet files found under prefix '%s'.", prefix)
        return

    # 3. Profile first file in full, and remaining files for metadata row count only
    total_rows_all_files = 0
    first_file_report: dict[str, object] | None = None

    for index, key in enumerate(parquet_keys):
        stream = download_s3_file_to_memory(
            session=session,
            bucket=aws_settings.source_s3_bucket,
            key=key,
        )
        if index == 0:
            first_file_report = profile_parquet_file(
                source=stream,
                key_columns=key_columns,
                timestamp_column=timestamp_column,
            )
            metadata = first_file_report["metadata"]
        else:
            meta_report = profile_parquet_file(source=stream, metadata_only=True)
            metadata = meta_report["metadata"]

        if isinstance(metadata, dict):
            total_rows_all_files += int(metadata["num_rows"])

    logger.info(
        "%s total rows across all %d files: %d",
        dataset_name,
        len(parquet_keys),
        total_rows_all_files,
    )

    # 4. Display the sample Parquet profiling report
    print(f"\n--- {dataset_name}: Parquet Sample ({parquet_keys[0]}) ---")
    pprint(first_file_report)


def main() -> None:
    """Load settings and profile both App Events and Driver GPS Pings."""
    pipeline_settings = PipelineSettings()
    logging.basicConfig(
        level=pipeline_settings.log_level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    aws_settings = AWSSourceSettings()
    session = boto3.Session(
        profile_name=aws_settings.aws_source_profile,
        region_name=aws_settings.aws_source_region,
    )

    # Profile Dataset 1: App Events
    profile_dataset(
        dataset_name="App Events",
        prefix="cdebite/app_events/",
        aws_settings=aws_settings,
        session=session,
        key_columns=["event_id"],
        timestamp_column="event_timestamp",
    )

    # Profile Dataset 2: Driver GPS Pings
    profile_dataset(
        dataset_name="Driver GPS Pings",
        prefix="cdebite/driver_gps_pings/",
        aws_settings=aws_settings,
        session=session,
        key_columns=["ping_id"],
        timestamp_column="ping_timestamp",
    )


if __name__ == "__main__":
    main()
