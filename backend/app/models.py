from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

# Allowed values for incident fields (prevents typos/invalid data)
IncidentCategory = Literal["water", "traffic", "electricity", "road", "other"]
IncidentSeverity = Literal["low", "medium", "high", "critical"]
IncidentStatus = Literal["open", "assigned", "in_progress", "resolved"]


class IncidentCreate(BaseModel):
    """Data the client sends when creating a new incident."""
    title: str = Field(..., min_length=3, max_length=120)
    description: str = Field(..., min_length=5, max_length=1000)
    category: IncidentCategory
    location: str = Field(..., min_length=2, max_length=200)
    severity: IncidentSeverity = "medium"


class Incident(IncidentCreate):
    """Full incident record stored and returned by the API."""
    id: str
    status: IncidentStatus = "open"
    created_at: datetime


DocumentFolder = Literal["maintenance-reports", "inspection-reports", "incident-images"]


class UploadUrlRequest(BaseModel):
    """Data sent to request a temporary S3 upload link."""
    filename: str = Field(..., min_length=1, max_length=150)
    content_type: str = Field(..., examples=["application/pdf", "image/jpeg", "text/plain"])
    folder: DocumentFolder = "maintenance-reports"


class UploadUrlResponse(BaseModel):
    """Temporary S3 upload link returned to the client."""
    s3_key: str
    upload_url: str
    expires_in: int