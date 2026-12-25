import os
from contextlib import contextmanager
from datetime import UTC, datetime

import psycopg
from psycopg.rows import dict_row

from app.models import Incident, IncidentStatus

DB_HOST = os.getenv("DB_HOST", "")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "postgres")
DB_USER = os.getenv("DB_USER", "civicpulse_admin")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")


@contextmanager
def get_conn():
    """Open an SSL-encrypted connection to RDS PostgreSQL and close it cleanly."""
    conn = psycopg.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        sslmode="require",
        row_factory=dict_row,
    )
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Create the incidents table if missing, and seed one demo row."""
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS incidents (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                category TEXT NOT NULL,
                location TEXT NOT NULL,
                severity TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'open',
                created_at TIMESTAMPTZ NOT NULL
            )
            """
        )
        cur.execute(
            """
            INSERT INTO incidents (
                id, title, description, category, location, severity, status, created_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (id) DO NOTHING
            """,
            (
                "inc-demo-1",
                "Abnormal water flow detected",
                "Sensor FS-001 reported sustained pressure drop on Pipe-001.",
                "water",
                "Sector 4 - Main Pipeline",
                "high",
                "open",
                datetime.now(UTC),
            ),
        )


def list_incidents_db(incident_status: IncidentStatus | None = None) -> list[Incident]:
    with get_conn() as conn, conn.cursor() as cur:
        if incident_status is not None:
            cur.execute(
                "SELECT * FROM incidents WHERE status = %s ORDER BY created_at DESC",
                (incident_status,),
            )
        else:
            cur.execute("SELECT * FROM incidents ORDER BY created_at DESC")
        return [Incident(**row) for row in cur.fetchall()]


def get_incident_db(incident_id: str) -> Incident | None:
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT * FROM incidents WHERE id = %s", (incident_id,))
        row = cur.fetchone()
        return Incident(**row) if row else None


def create_incident_db(incident: Incident) -> Incident:
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO incidents (
                id, title, description, category, location, severity, status, created_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                incident.id,
                incident.title,
                incident.description,
                incident.category,
                incident.location,
                incident.severity,
                incident.status,
                incident.created_at,
            ),
        )
    return incident
