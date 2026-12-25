import json
import logging
import os

import boto3
from botocore.exceptions import ClientError

from app.models import Incident

logger = logging.getLogger(__name__)

AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
SNS_TOPIC_ARN = os.getenv(
    "SNS_TOPIC_ARN",
    "arn:aws:sns:us-east-1:914259912918:civicpulse-incident-alerts",
)

# Uses CivicPulseEC2Role automatically on EC2 (zero access keys!)
sns_client = boto3.client("sns", region_name=AWS_REGION)


def publish_incident_event(incident: Incident) -> bool:
    """Publish a newly created incident ONCE to SNS.

    SNS fans this event out to:
      - Email subscriber (instant alert)
      - SQS queue `civicpulse-incident-jobs` (async S3 Data Lake archiver)
    """
    payload = incident.model_dump(mode="json")
    subject = f"[CivicPulse] {incident.severity.upper()}: {incident.title}"[:99]

    try:
        sns_client.publish(
            TopicArn=SNS_TOPIC_ARN,
            Subject=subject,
            Message=json.dumps(payload, indent=2),
            MessageAttributes={
                "severity": {"DataType": "String", "StringValue": incident.severity},
                "category": {"DataType": "String", "StringValue": incident.category},
            },
        )
        return True
    except ClientError as exc:
        logger.warning("Failed to publish incident %s to SNS: %s", incident.id, exc)
        return False
