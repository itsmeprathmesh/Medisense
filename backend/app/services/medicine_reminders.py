"""User-entered local medicine reminder schedule storage."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from app import db


def _record(schedule: dict) -> dict:
    return {
        "reminder_id": schedule["reminder_id"],
        "created_at": schedule["created_at"],
        "medicine_name": schedule["medicine_name"],
        "instructions": schedule["instructions"],
        "times": schedule["times"],
        "start_date": schedule["start_date"],
        "end_date": schedule["end_date"],
        "timezone_name": schedule["timezone_name"],
        "enabled": schedule["enabled"],
    }


def create_schedule(data: dict) -> dict:
    schedule = {
        **data,
        "reminder_id": str(uuid4()),
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
    }
    schedule["start_date"] = str(schedule["start_date"])
    schedule["end_date"] = str(schedule["end_date"]) if schedule["end_date"] else None
    db.create_medicine_reminder(schedule)
    return _record(schedule)


def update_schedule(reminder_id: str, data: dict) -> dict | None:
    if db.get_medicine_reminder(reminder_id) is None:
        return None
    schedule = {**data, "start_date": str(data["start_date"]),
                "end_date": str(data["end_date"]) if data["end_date"] else None}
    if not db.update_medicine_reminder(reminder_id, schedule):
        return None
    updated = db.get_medicine_reminder(reminder_id)
    return _record(updated)


def list_schedules() -> list[dict]:
    return [_record(schedule) for schedule in db.list_medicine_reminders()]


def get_schedule(reminder_id: str) -> dict | None:
    schedule = db.get_medicine_reminder(reminder_id)
    return _record(schedule) if schedule else None


def delete_schedule(reminder_id: str) -> bool:
    return db.delete_medicine_reminder(reminder_id)
