import os
from uuid import uuid4

import boto3
from botocore.config import Config

AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
S3_BUCKET = os.getenv("S3_BUCKET_NAME", "civicpulse-storage-arif-2026")

# Notice: NO access keys here!
# On EC2, boto3 automatically uses the CivicPulseEC2Role IAM Role.
s3_client = boto3.client(
    "s3",
    region_name=AWS_REGION,
    config=Config(signature_version="s3v4"),
)


def generate_upload_url(
    filename: str,
    content_type: str,
    folder: str = "maintenance-reports",
    expires_in: int = 300,
) -> tuple[str, str]:
    """Create a temporary pre-signed PUT URL so a client can upload directly to S3."""
    safe_name = os.path.basename(filename)
    s3_key = f"documents/{folder}/{uuid4().hex[:8]}-{safe_name}"

    url = s3_client.generate_presigned_url(
        ClientMethod="put_object",
        Params={
            "Bucket": S3_BUCKET,
            "Key": s3_key,
            "ContentType": content_type,
        },
        ExpiresIn=expires_in,
    )
    return s3_key, url


def generate_download_url(s3_key: str, expires_in: int = 300) -> str:
    """Create a temporary pre-signed GET URL to download a private S3 file."""
    return s3_client.generate_presigned_url(
        ClientMethod="get_object",
        Params={"Bucket": S3_BUCKET, "Key": s3_key},
        ExpiresIn=expires_in,
    )


def list_documents(prefix: str = "documents/") -> list[dict]:
    """List files stored under documents/ in the S3 bucket."""
    response = s3_client.list_objects_v2(Bucket=S3_BUCKET, Prefix=prefix)
    items = response.get("Contents", [])
    return [
        {
            "s3_key": obj["Key"],
            "size_bytes": obj["Size"],
            "last_modified": obj["LastModified"].isoformat(),
        }
        for obj in items
    ]