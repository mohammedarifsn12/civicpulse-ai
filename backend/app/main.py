import os
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from uuid import uuid4

from botocore.exceptions import ClientError
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, status

# Load .env before importing modules that read environment variables
load_dotenv()

from app.db import (
    create_incident_db,
    get_incident_db,
    init_db,
    list_incidents_db,
)
from app.events import publish_incident_event
from app.models import (
    Incident,
    IncidentCreate,
    IncidentStatus,
    UploadUrlRequest,
    UploadUrlResponse,
)
from app.storage import (
    generate_download_url,
    generate_upload_url,
    list_documents,
)

APP_NAME = os.getenv("APP_NAME", "CivicPulse AI")
APP_ENV = os.getenv("APP_ENV", "development")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Run database setup automatically when FastAPI starts."""
    init_db()
    yield


app = FastAPI(
    title=APP_NAME,
    version="0.2.0",
    description="Intelligent City Operations and Incident Management API",
    lifespan=lifespan,
)


@app.get("/")
def root():
    return {"app": APP_NAME, "environment": APP_ENV, "docs": "/docs"}


@app.get("/health")
def health_check():
    return {"status": "healthy", "timestamp": datetime.now(UTC).isoformat()}


@app.get("/incidents", response_model=list[Incident])
def list_incidents(incident_status: IncidentStatus | None = None):
    return list_incidents_db(incident_status)


@app.get("/incidents/{incident_id}", response_model=Incident)
def get_incident(incident_id: str):
    incident = get_incident_db(incident_id)
    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident '{incident_id}' not found",
        )
    return incident


@app.post("/incidents", response_model=Incident, status_code=status.HTTP_201_CREATED)
def create_incident(payload: IncidentCreate):
    incident = Incident(
        id=f"inc-{uuid4().hex[:8]}",
        **payload.model_dump(),
        status="open",
        created_at=datetime.now(UTC),
    )
    saved = create_incident_db(incident)
    publish_incident_event(saved)
    return saved


@app.post("/documents/upload-url", response_model=UploadUrlResponse)
def request_document_upload(payload: UploadUrlRequest):
    try:
        s3_key, upload_url = generate_upload_url(
            filename=payload.filename,
            content_type=payload.content_type,
            folder=payload.folder,
        )
        return UploadUrlResponse(s3_key=s3_key, upload_url=upload_url, expires_in=300)
    except ClientError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"S3 error: {exc.response['Error']['Message']}",
        )


@app.get("/documents")
def get_documents():
    try:
        return {"documents": list_documents()}
    except ClientError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"S3 error: {exc.response['Error']['Message']}",
        )


@app.get("/documents/download-url")
def request_document_download(s3_key: str):
    if not s3_key.startswith("documents/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="s3_key must start with 'documents/'",
        )
    try:
        return {"s3_key": s3_key, "download_url": generate_download_url(s3_key), "expires_in": 300}
    except ClientError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"S3 error: {exc.response['Error']['Message']}",
        )
