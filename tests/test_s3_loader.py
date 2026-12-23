"""Test that the S3 loader uploads files correctly."""

import os
from unittest.mock import Mock
from uuid import uuid4

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from botocore.exceptions import ClientError

from cdebite.config.settings import AWSTargetSettings
from cdebite.loaders.s3_loader import S3Loader


@pytest.fixture
def loader_and_client(
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[S3Loader, Mock]:
    """Prepare a loader that uses a pretend S3 client."""

    # Create a pretend S3 client instead of connecting to AWS.
    fake_client = Mock()

    # Create a pretend AWS session.
    fake_session = Mock()

    # Tell the pretend session to return our pretend S3 client.
    fake_session.client.return_value = fake_client

    # Temporarily replace the real Boto3 Session.
    monkeypatch.setattr(
        "cdebite.loaders.s3_loader.boto3.Session",
        Mock(return_value=fake_session),
    )

    # Use made-up settings because we are not contacting real AWS.
    settings = AWSTargetSettings(
        aws_target_profile="test-profile",
        aws_target_region="eu-north-1",
        raw_s3_bucket="test-bucket",
    )

    # Create the loader using our test settings.
    loader = S3Loader(settings)

    return loader, fake_client


def test_successful_upload(
    loader_and_client: tuple[S3Loader, Mock],
) -> None:
    """Check that a successful upload returns True."""

    loader, fake_client = loader_and_client

    # Send some pretend file contents to the loader.
    result = loader.upload(
        key="test/sample.parquet",
        data=b"example data",
        metadata={"source": "test"},
    )

    # Check that the loader reports a successful upload.
    assert result is True

    # Check that the loader sent the correct instructions to S3.
    fake_client.put_object.assert_called_once_with(
        Bucket="test-bucket",
        Key="test/sample.parquet",
        Body=b"example data",
        IfNoneMatch="*",
        ServerSideEncryption="AES256",
        Metadata={"source": "test"},
    )


def test_duplicate_upload(
    loader_and_client: tuple[S3Loader, Mock],
) -> None:
    """Check that an existing file is skipped."""

    loader, fake_client = loader_and_client

    # Make the pretend S3 client behave as if the file already exists.
    fake_client.put_object.side_effect = ClientError(
        {
            "Error": {
                "Code": "PreconditionFailed",
                "Message": "Object already exists",
            }
        },
        "PutObject",
    )

    # Attempt to upload the existing file.
    result = loader.upload(
        key="test/sample.parquet",
        data=b"example data",
        metadata={"source": "test"},
    )

    # False means no new file was uploaded.
    assert result is False


def test_access_denied(
    loader_and_client: tuple[S3Loader, Mock],
) -> None:
    """Check that permission errors are not ignored."""

    loader, fake_client = loader_and_client

    # Make the pretend AWS client reject our permissions.
    fake_client.put_object.side_effect = ClientError(
        {
            "Error": {
                "Code": "AccessDenied",
                "Message": "Permission denied",
            }
        },
        "PutObject",
    )

    # Check that the loader raises the error.
    with pytest.raises(ClientError):
        loader.upload(
            key="test/sample.parquet",
            data=b"example data",
            metadata={"source": "test"},
        )


@pytest.mark.skipif(
    os.getenv("RUN_LIVE_S3_TEST") != "1",
    reason="Real AWS test must be enabled manually",
)
def test_live_upload() -> None:
    """Check that the loader can upload to the real S3 bucket."""

    # Read our real AWS settings from the environment.
    settings = AWSTargetSettings()

    # Create the real S3 loader.
    loader = S3Loader(settings)

    # Create a small table containing made-up data.
    table = pa.table({"test_id": [1, 2, 3]})

    # Create a place in memory to hold our Parquet file.
    buffer = pa.BufferOutputStream()

    # Write the small table as Parquet into memory.
    pq.write_table(table, buffer)

    # Get the binary contents of the Parquet file.
    data = buffer.getvalue().to_pybytes()

    # Use a unique name so each test run starts with a new file.
    key = f"_checks/s3_loader/{uuid4().hex}.parquet"

    # Upload the file for the first time.
    first_upload = loader.upload(
        key=key,
        data=data,
        metadata={"source": "integration-test"},
    )

    assert first_upload is True

    # Try uploading the exact same file again.
    second_upload = loader.upload(
        key=key,
        data=data,
        metadata={"source": "integration-test"},
    )

    # Check that the second upload was skipped.
    assert second_upload is False
