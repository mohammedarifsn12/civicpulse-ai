"""AWS Lambda triggered by SQS (`civicpulse-incident-jobs`).

Archives each incident event as JSON in S3 Data Lake:
  s3://<S3_BUCKET>/datalake/raw/incidents/YYYY-MM-DD/<incident_id>.json
"""

import json
import logging
import os
import time
from datetime import UTC, datetime

import boto3

logger = logging.getLogger()
logger.setLevel(logging.INFO)

S3_BUCKET = os.environ.get("S3_BUCKET_NAME", "civicpulse-storage-arif-2026")
s3_client = boto3.client("s3")


def parse_incident_message(body: str) -> dict:
    """Handle both SNS raw message delivery and wrapped SNS JSON envelopes."""
    data = json.loads(body)
    if isinstance(data, dict) and data.get("Type") == "Notification" and "Message" in data:
        return json.loads(data["Message"])
    return data


def archive_to_s3(incident: dict) -> str:
    created_at = incident.get("created_at") or datetime.now(UTC).isoformat()
    date_part = str(created_at)[:10]
    incident_id = incident.get("id", f"unknown-{int(time.time())}")
    s3_key = f"datalake/raw/incidents/{date_part}/{incident_id}.json"

    s3_client.put_object(
        Bucket=S3_BUCKET,
        Key=s3_key,
        Body=json.dumps(incident, indent=2).encode("utf-8"),
        ContentType="application/json",
    )
    return s3_key


def lambda_handler(event: dict, _context) -> dict:
    """Process a batch of SQS messages and report any failed item IDs for retry."""
    failures = []

    for record in event.get("Records", []):
        msg_id = record["messageId"]
        try:
            incident = parse_incident_message(record["body"])
            s3_key = archive_to_s3(incident)
            logger.info("Archived incident %s -> s3://%s/%s", incident.get("id"), S3_BUCKET, s3_key)
        except Exception:
            logger.exception("Failed to archive SQS message %s", msg_id)
            failures.append({"itemIdentifier": msg_id})

    # Partial batch response: SQS deletes succeeded messages and retries ONLY failed ones
    return {"batchItemFailures": failures}
