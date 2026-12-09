"""Private local storage for consented user-uploaded health documents."""

from __future__ import annotations

import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import HTTPException, UploadFile

from app import db

MAX_RECORD_SIZE = 10 * 1024 * 1024
_SIGNATURES = (
    ("application/pdf", ".pdf"),
    ("image/png", ".png"),
    ("image/jpeg", ".jpg"),
)


def storage_root() -> Path:
    configured = os.getenv("MEDISENSE_RECORDS_DIR")
    configured_path = Path(configured).expanduser() if configured else None
    if os.getenv("VERCEL") == "1" and (configured_path is None or not configured_path.is_absolute()):
        root = db.database_path().parent / "health-records"
    else:
        root = configured_path if configured_path is not None else db.database_path().parent / "health-records"
    if not root.is_absolute():
        root = Path(__file__).resolve().parents[3] / root
    resolved = root.resolve()
    resolved.mkdir(parents=True, exist_ok=True)
    try:
        resolved.chmod(0o700)
    except OSError:
        # Windows ACLs are inherited from the configured user profile/workspace.
        pass
    return resolved


def _detect_type(content: bytes) -> tuple[str, str] | None:
    if content.startswith(b"%PDF-") and b"%%EOF" in content[-2048:]:
        return ("application/pdf", ".pdf")
    if content.startswith(b"\x89PNG\r\n\x1a\n") and len(content) >= 33 and content[12:16] == b"IHDR":
        return ("image/png", ".png")
    if content.startswith(b"\xff\xd8\xff") and content.endswith(b"\xff\xd9"):
        return ("image/jpeg", ".jpg")
    return None


def _safe_title(title: str | None) -> str:
    cleaned = re.sub(r"[\x00-\x1f\x7f]", "", title or "").strip()
    return cleaned[:120] or "Uploaded health record"


async def save_upload(
    upload: UploadFile,
    *,
    title: str | None,
    assessment_id: str | None,
    consent_to_save: bool,
) -> dict[str, Any]:
    if not consent_to_save:
        raise HTTPException(status_code=400, detail="Explicit consent is required before saving this document locally.")
    if assessment_id and db.get_assessment(assessment_id) is None:
        raise HTTPException(status_code=404, detail="Linked assessment not found.")
    content = await upload.read(MAX_RECORD_SIZE + 1)
    if not content:
        raise HTTPException(status_code=400, detail="The selected file is empty.")
    if len(content) > MAX_RECORD_SIZE:
        raise HTTPException(status_code=413, detail="Files must be 10 MB or smaller.")
    detected = _detect_type(content)
    if detected is None:
        raise HTTPException(status_code=415, detail="Upload a valid PDF, PNG, or JPEG document.")

    mime_type, extension = detected
    record_id = str(uuid4())
    stored_filename = f"{record_id}{extension}"
    root = storage_root()
    destination = (root / stored_filename).resolve()
    if destination.parent != root:
        raise HTTPException(status_code=400, detail="Invalid record storage path.")
    destination.write_bytes(content)
    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    record = {
        "record_id": record_id,
        "title": _safe_title(title),
        "mime_type": mime_type,
        "size_bytes": len(content),
        "stored_filename": stored_filename,
        "created_at": created_at,
        "assessment_id": assessment_id,
    }
    try:
        db.create_health_record(record)
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    return {key: record[key] for key in ("record_id", "title", "mime_type", "size_bytes", "created_at", "assessment_id")}


def private_file_path(record: dict[str, Any]) -> Path | None:
    root = storage_root()
    path = (root / record["stored_filename"]).resolve()
    if path.parent != root or not path.is_file():
        return None
    return path


def delete_record_file(record_id: str) -> bool:
    record = db.delete_health_record(record_id)
    if record is None:
        return False
    path = private_file_path(record)
    if path is not None:
        path.unlink(missing_ok=True)
    return True
