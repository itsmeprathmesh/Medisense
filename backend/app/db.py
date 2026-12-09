"""Small SQLite store for explicitly consented local assessments."""

from __future__ import annotations

import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any


def database_path() -> Path:
    configured = os.getenv("MEDISENSE_DB_PATH")
    is_vercel = bool(os.getenv("VERCEL") == "1" or os.getenv("VERCEL_ENV") or os.getenv("VERCEL_URL"))
    configured_path = Path(configured).expanduser() if configured else None
    if configured_path is not None and (not is_vercel or configured_path.is_absolute()):
        if not configured_path.is_absolute():
            configured_path = Path(__file__).resolve().parents[2] / configured_path
        return configured_path
    if is_vercel:
        # Vercel Functions have a read-only deployment filesystem; /tmp is
        # writable scratch space and is intentionally only demo persistence.
        return Path("/tmp/medisense.sqlite3")
    return Path(__file__).resolve().parents[1] / "data" / "medisense.sqlite3"


def connect() -> sqlite3.Connection:
    path = database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS assessments (
            assessment_id TEXT PRIMARY KEY,
            created_at TEXT NOT NULL,
            user_report_json TEXT NOT NULL,
            extracted_symptoms_json TEXT NOT NULL,
            follow_up_answers_json TEXT NOT NULL,
            safety_evaluation_json TEXT NOT NULL,
            report_json TEXT NOT NULL
        )
        """
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_assessments_created_at ON assessments(created_at DESC)"
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS health_records (
            record_id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            mime_type TEXT NOT NULL,
            size_bytes INTEGER NOT NULL,
            stored_filename TEXT NOT NULL UNIQUE,
            created_at TEXT NOT NULL,
            assessment_id TEXT,
            FOREIGN KEY (assessment_id) REFERENCES assessments(assessment_id) ON DELETE SET NULL
        )
        """
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_health_records_created_at ON health_records(created_at DESC)"
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS prescriptions (
            prescription_id TEXT PRIMARY KEY,
            created_at TEXT NOT NULL,
            confirmed_text TEXT NOT NULL,
            mime_type TEXT,
            size_bytes INTEGER,
            stored_filename TEXT UNIQUE
        )
        """
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_prescriptions_created_at ON prescriptions(created_at DESC)"
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS medicine_reminders (
            reminder_id TEXT PRIMARY KEY,
            created_at TEXT NOT NULL,
            medicine_name TEXT NOT NULL,
            instructions TEXT NOT NULL,
            times_json TEXT NOT NULL,
            start_date TEXT NOT NULL,
            end_date TEXT,
            timezone_name TEXT NOT NULL,
            enabled INTEGER NOT NULL
        )
        """
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_medicine_reminders_created_at ON medicine_reminders(created_at DESC)"
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS family_sos_contacts (
            contact_id TEXT PRIMARY KEY,
            created_at TEXT NOT NULL,
            name TEXT NOT NULL,
            phone_number TEXT NOT NULL UNIQUE,
            user_confirmed_at TEXT NOT NULL
        )
        """
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_family_sos_contacts_created_at ON family_sos_contacts(created_at DESC)"
    )
    return connection


def save_assessment(report: dict[str, Any]) -> None:
    with closing(connect()) as connection:
        connection.execute(
            """
            INSERT INTO assessments (
                assessment_id, created_at, user_report_json, extracted_symptoms_json,
                follow_up_answers_json, safety_evaluation_json, report_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                report["assessment_id"],
                report["created_at"],
                json.dumps(report["user_report"], ensure_ascii=False),
                json.dumps(report["symptom_extraction"], ensure_ascii=False),
                json.dumps(report["follow_up_answers"], ensure_ascii=False),
                json.dumps(report["safety_evaluation"], ensure_ascii=False),
                json.dumps(report, ensure_ascii=False),
            ),
        )
        connection.commit()


def get_assessment(assessment_id: str) -> dict[str, Any] | None:
    with closing(connect()) as connection:
        row = connection.execute(
            "SELECT report_json FROM assessments WHERE assessment_id = ?", (assessment_id,)
        ).fetchone()
    return json.loads(row["report_json"]) if row else None


def list_assessments() -> list[dict[str, Any]]:
    with closing(connect()) as connection:
        rows = connection.execute(
            "SELECT report_json FROM assessments ORDER BY created_at DESC, assessment_id DESC"
        ).fetchall()
    return [json.loads(row["report_json"]) for row in rows]


def delete_assessment(assessment_id: str) -> bool:
    with closing(connect()) as connection:
        cursor = connection.execute(
            "DELETE FROM assessments WHERE assessment_id = ?", (assessment_id,)
        )
        connection.commit()
    return cursor.rowcount > 0


def create_health_record(record: dict[str, Any]) -> None:
    with closing(connect()) as connection:
        connection.execute(
            """INSERT INTO health_records
            (record_id, title, mime_type, size_bytes, stored_filename, created_at, assessment_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (record["record_id"], record["title"], record["mime_type"], record["size_bytes"],
             record["stored_filename"], record["created_at"], record.get("assessment_id")),
        )
        connection.commit()


def list_health_records() -> list[dict[str, Any]]:
    with closing(connect()) as connection:
        rows = connection.execute(
            """SELECT record_id, title, mime_type, size_bytes, created_at, assessment_id
            FROM health_records ORDER BY created_at DESC, record_id DESC"""
        ).fetchall()
    return [dict(row) for row in rows]


def get_health_record(record_id: str) -> dict[str, Any] | None:
    with closing(connect()) as connection:
        row = connection.execute(
            "SELECT * FROM health_records WHERE record_id = ?", (record_id,)
        ).fetchone()
    return dict(row) if row else None


def delete_health_record(record_id: str) -> dict[str, Any] | None:
    with closing(connect()) as connection:
        row = connection.execute(
            "SELECT stored_filename FROM health_records WHERE record_id = ?", (record_id,)
        ).fetchone()
        if row is None:
            return None
        connection.execute("DELETE FROM health_records WHERE record_id = ?", (record_id,))
        connection.commit()
    return dict(row)


def create_prescription(record: dict[str, Any]) -> None:
    with closing(connect()) as connection:
        connection.execute(
            """INSERT INTO prescriptions
            (prescription_id, created_at, confirmed_text, mime_type, size_bytes, stored_filename)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (record["prescription_id"], record["created_at"], record["confirmed_text"],
             record.get("mime_type"), record.get("size_bytes"), record.get("stored_filename")),
        )
        connection.commit()


def list_prescriptions() -> list[dict[str, Any]]:
    with closing(connect()) as connection:
        rows = connection.execute(
            """SELECT prescription_id, created_at, confirmed_text, mime_type, size_bytes,
            stored_filename FROM prescriptions ORDER BY created_at DESC, prescription_id DESC"""
        ).fetchall()
    return [dict(row) for row in rows]


def get_prescription(prescription_id: str) -> dict[str, Any] | None:
    with closing(connect()) as connection:
        row = connection.execute(
            "SELECT * FROM prescriptions WHERE prescription_id = ?", (prescription_id,)
        ).fetchone()
    return dict(row) if row else None


def delete_prescription(prescription_id: str) -> dict[str, Any] | None:
    with closing(connect()) as connection:
        row = connection.execute(
            "SELECT stored_filename FROM prescriptions WHERE prescription_id = ?", (prescription_id,)
        ).fetchone()
        if row is None:
            return None
        connection.execute("DELETE FROM prescriptions WHERE prescription_id = ?", (prescription_id,))
        connection.commit()
    return dict(row)


def create_medicine_reminder(reminder: dict[str, Any]) -> None:
    with closing(connect()) as connection:
        connection.execute(
            """INSERT INTO medicine_reminders
            (reminder_id, created_at, medicine_name, instructions, times_json,
             start_date, end_date, timezone_name, enabled)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (reminder["reminder_id"], reminder["created_at"], reminder["medicine_name"],
             reminder["instructions"], json.dumps(reminder["times"]), reminder["start_date"],
             reminder.get("end_date"), reminder["timezone_name"], int(reminder["enabled"])),
        )
        connection.commit()


def list_medicine_reminders() -> list[dict[str, Any]]:
    with closing(connect()) as connection:
        rows = connection.execute(
            """SELECT reminder_id, created_at, medicine_name, instructions, times_json,
            start_date, end_date, timezone_name, enabled FROM medicine_reminders
            ORDER BY created_at DESC, reminder_id DESC"""
        ).fetchall()
    return [{**dict(row), "times": json.loads(row["times_json"]), "enabled": bool(row["enabled"])} for row in rows]


def get_medicine_reminder(reminder_id: str) -> dict[str, Any] | None:
    with closing(connect()) as connection:
        row = connection.execute(
            """SELECT reminder_id, created_at, medicine_name, instructions, times_json,
            start_date, end_date, timezone_name, enabled FROM medicine_reminders
            WHERE reminder_id = ?""",
            (reminder_id,),
        ).fetchone()
    return {**dict(row), "times": json.loads(row["times_json"]), "enabled": bool(row["enabled"])} if row else None


def update_medicine_reminder(reminder_id: str, reminder: dict[str, Any]) -> bool:
    with closing(connect()) as connection:
        cursor = connection.execute(
            """UPDATE medicine_reminders SET medicine_name=?, instructions=?, times_json=?,
            start_date=?, end_date=?, timezone_name=?, enabled=? WHERE reminder_id=?""",
            (reminder["medicine_name"], reminder["instructions"], json.dumps(reminder["times"]),
             reminder["start_date"], reminder.get("end_date"), reminder["timezone_name"],
             int(reminder["enabled"]), reminder_id),
        )
        connection.commit()
    return cursor.rowcount > 0


def delete_medicine_reminder(reminder_id: str) -> bool:
    with closing(connect()) as connection:
        cursor = connection.execute("DELETE FROM medicine_reminders WHERE reminder_id = ?", (reminder_id,))
        connection.commit()
    return cursor.rowcount > 0


def create_family_contact(contact: dict[str, Any]) -> None:
    with closing(connect()) as connection:
        connection.execute(
            """INSERT INTO family_sos_contacts (contact_id, created_at, name, phone_number, user_confirmed_at)
            VALUES (?, ?, ?, ?, ?)""",
            (contact["contact_id"], contact["created_at"], contact["name"],
             contact["phone_number"], contact["user_confirmed_at"]),
        )
        connection.commit()


def list_family_contacts() -> list[dict[str, Any]]:
    with closing(connect()) as connection:
        rows = connection.execute(
            """SELECT contact_id, created_at, name, phone_number, user_confirmed_at
            FROM family_sos_contacts ORDER BY created_at DESC, contact_id DESC"""
        ).fetchall()
    return [dict(row) for row in rows]


def get_family_contact(contact_id: str) -> dict[str, Any] | None:
    with closing(connect()) as connection:
        row = connection.execute(
            """SELECT contact_id, created_at, name, phone_number, user_confirmed_at
            FROM family_sos_contacts WHERE contact_id = ?""",
            (contact_id,),
        ).fetchone()
    return dict(row) if row else None


def update_family_contact(contact_id: str, name: str, phone_number: str, confirmed_at: str) -> bool:
    with closing(connect()) as connection:
        cursor = connection.execute(
            """UPDATE family_sos_contacts SET name=?, phone_number=?, user_confirmed_at=?
            WHERE contact_id=?""",
            (name, phone_number, confirmed_at, contact_id),
        )
        connection.commit()
    return cursor.rowcount > 0


def delete_family_contact(contact_id: str) -> bool:
    with closing(connect()) as connection:
        cursor = connection.execute("DELETE FROM family_sos_contacts WHERE contact_id=?", (contact_id,))
        connection.commit()
    return cursor.rowcount > 0
