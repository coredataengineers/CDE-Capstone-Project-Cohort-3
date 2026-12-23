"""Metadata profiling for S3 datasets."""

import logging
import re

import boto3

from cdebite.config.settings import AWSSourceSettings

logger = logging.getLogger(__name__)


def profile_s3_dataset(
    settings: AWSSourceSettings,
    prefix: str,
) -> dict[str, object]:
    """Profile object metadata for an S3 dataset."""
    session = boto3.Session(
        profile_name=settings.aws_source_profile,
        region_name=settings.aws_source_region,
    )
    s3_client = session.client("s3")

    paginator = s3_client.get_paginator("list_objects_v2")
    pages = paginator.paginate(
        Bucket=settings.source_s3_bucket,
        Prefix=prefix,
    )

    file_count = 0
    total_size_bytes = 0
    date_partitions: set[str] = set()

    for page in pages:
        objects = page.get("Contents", [])
        for obj in objects:
            key = str(obj["Key"])
            size = int(obj["Size"])

            # Skip folder placeholder objects that end with "/"
            if key.endswith("/"):
                continue

            file_count += 1
            total_size_bytes += size

            date_match = re.search(r"\d{4}-\d{2}-\d{2}", key)
            if date_match is not None:
                date_partitions.add(date_match.group(0))
            else:
                ymd_match = re.search(r"year=(\d{4})/month=(\d{2})/day=(\d{2})", key)
                if ymd_match is not None:
                    year, month, day = ymd_match.groups()
                    date_partitions.add(f"{year}-{month}-{day}")

    sorted_partitions = sorted(date_partitions)
    total_size_mib = round(total_size_bytes / (1024 * 1024), 2)

    logger.info(
        "Profiled s3://%s/%s | files=%d | size=%.2f MiB | partitions=%d",
        settings.source_s3_bucket,
        prefix,
        file_count,
        total_size_mib,
        len(sorted_partitions),
    )

    return {
        "bucket": settings.source_s3_bucket,
        "prefix": prefix,
        "file_count": file_count,
        "total_size_bytes": total_size_bytes,
        "total_size_mib": total_size_mib,
        "date_partitions": sorted_partitions,
        "partition_count": len(sorted_partitions),
    }
