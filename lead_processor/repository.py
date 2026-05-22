import json
import sqlite3
from pathlib import Path
from typing import Any

from .models import ProcessedLead


class SQLiteLeadRepository:
    def __init__(self, database_path: str = "data/leads.sqlite3"):
        self.database_path = database_path
        path = Path(database_path)
        if path.parent != Path(""):
            path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def save(self, lead: ProcessedLead) -> int:
        application = lead.application
        connection = self._connect()
        try:
            cursor = connection.execute(
                """
                INSERT INTO leads (
                    created_at, name, email, phone, company, message, budget, source,
                    summary, classification, score, reasons_json, raw_payload_json,
                    notification_status, notification_error
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    lead.created_at,
                    application.name,
                    application.email,
                    application.phone,
                    application.company,
                    application.message,
                    application.budget,
                    application.source,
                    lead.summary,
                    lead.classification,
                    lead.score,
                    json.dumps(lead.reasons, ensure_ascii=False),
                    json.dumps(application.raw_payload, ensure_ascii=False),
                    lead.notification_status,
                    lead.notification_error,
                ),
            )
            connection.commit()
            lead.id = int(cursor.lastrowid)
            return lead.id
        finally:
            connection.close()

    def update_notification_status(self, lead: ProcessedLead) -> None:
        if lead.id is None:
            return
        connection = self._connect()
        try:
            connection.execute(
                """
                UPDATE leads
                SET notification_status = ?, notification_error = ?
                WHERE id = ?
                """,
                (lead.notification_status, lead.notification_error, lead.id),
            )
            connection.commit()
        finally:
            connection.close()

    def list_all(self) -> list[dict[str, Any]]:
        connection = self._connect()
        try:
            rows = connection.execute("SELECT * FROM leads ORDER BY id").fetchall()
            return [dict(row) for row in rows]
        finally:
            connection.close()

    def _init_schema(self) -> None:
        connection = self._connect()
        try:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS leads (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL,
                    phone TEXT NOT NULL,
                    company TEXT NOT NULL,
                    message TEXT NOT NULL,
                    budget INTEGER NOT NULL,
                    source TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    classification TEXT NOT NULL,
                    score INTEGER NOT NULL,
                    reasons_json TEXT NOT NULL,
                    raw_payload_json TEXT NOT NULL,
                    notification_status TEXT NOT NULL DEFAULT 'pending',
                    notification_error TEXT NOT NULL DEFAULT ''
                )
                """
            )
            self._ensure_column(connection, "notification_status", "TEXT NOT NULL DEFAULT 'pending'")
            self._ensure_column(connection, "notification_error", "TEXT NOT NULL DEFAULT ''")
            connection.commit()
        finally:
            connection.close()

    def _ensure_column(self, connection: sqlite3.Connection, column_name: str, definition: str) -> None:
        columns = {row[1] for row in connection.execute("PRAGMA table_info(leads)").fetchall()}
        if column_name not in columns:
            connection.execute(f"ALTER TABLE leads ADD COLUMN {column_name} {definition}")

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection
