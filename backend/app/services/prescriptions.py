"""Local OCR and user-confirmed prescription transcription storage."""

from __future__ import annotations

import io
import os
import threading
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from typing import Any
from uuid import uuid4

from PIL import Image, UnidentifiedImageError

from app import db
from app.services.health_records import MAX_RECORD_SIZE, storage_root

MAX_IMAGE_PIXELS = 40_000_000
LOW_OCR_CONFIDENCE = 0.60
OCR_LIMITATIONS = [
    "OCR copies visible characters only. It does not identify, verify, or recommend medicines, strengths, schedules, or doses.",
    "Every character must be checked against the original prescription. Unclear handwriting or text should be checked with a pharmacist or prescriber.",
    "OCR confidence describes text recognition only, not whether a medicine or instruction is correct. Handwriting and non-English text may be misread.",
]


class OCRUnavailable(RuntimeError):
    pass


class InvalidPrescriptionImage(ValueError):
    pass


_engine: Any = None
_engine_lock = threading.Lock()


def _validated_image(content: bytes) -> tuple[Image.Image, str, str]:
    if not content:
        raise InvalidPrescriptionImage("The image is empty.")
    if len(content) > MAX_RECORD_SIZE:
        raise InvalidPrescriptionImage("Images must be 10 MB or smaller.")
    try:
        with Image.open(io.BytesIO(content)) as image:
            if image.format not in {"PNG", "JPEG"}:
                raise InvalidPrescriptionImage("Upload a PNG or JPEG image.")
            if image.width * image.height > MAX_IMAGE_PIXELS:
                raise InvalidPrescriptionImage("The image dimensions are too large.")
            image.verify()
        decoded = Image.open(io.BytesIO(content))
        decoded.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise InvalidPrescriptionImage("The uploaded file is not a valid PNG or JPEG image.") from error
    mime = "image/png" if decoded.format == "PNG" else "image/jpeg"
    extension = ".png" if mime == "image/png" else ".jpg"
    return decoded.convert("RGB"), mime, extension


def _get_engine() -> Any:
    global _engine
    if _engine is not None:
        return _engine
    with _engine_lock:
        if _engine is not None:
            return _engine
        try:
            from rapidocr import RapidOCR

            _engine = RapidOCR()
        except (ImportError, ModuleNotFoundError, OSError, RuntimeError) as error:
            raise OCRUnavailable("Local OCR is not installed or could not be initialized.") from error
    return _engine


def transcribe_image(content: bytes, engine: Any = None) -> dict[str, Any]:
    image, _, _ = _validated_image(content)
    if engine is None:
        engine = _get_engine()
    try:
        import numpy as np

        image_bgr = np.asarray(image)[:, :, ::-1].copy()
        with _engine_lock:
            result = engine(image_bgr)
    except OCRUnavailable:
        raise
    except Exception as error:
        raise OCRUnavailable("Local OCR could not process this image.") from error

    texts = getattr(result, "txts", None)
    scores = getattr(result, "scores", None)
    boxes = getattr(result, "boxes", None)
    texts = [] if texts is None else texts
    scores = [] if scores is None else scores
    boxes = [] if boxes is None else boxes
    lines: list[dict[str, Any]] = []
    for index, text in enumerate(texts):
        cleaned = str(text)
        if not cleaned.strip():
            continue
        score = float(scores[index]) if index < len(scores) else 0.0
        raw_box = boxes[index] if index < len(boxes) else []
        box = [[float(point[0]), float(point[1])] for point in raw_box] if raw_box is not None else []
        lines.append({
            "text": cleaned,
            "ocr_confidence": round(max(0.0, min(score, 1.0)), 3),
            "low_confidence": score < LOW_OCR_CONFIDENCE,
            "box": box,
        })
    extracted = "\n".join(line["text"] for line in lines)
    return {
        "status": "needs_manual_review" if extracted else "no_text_detected",
        "engine": f"RapidOCR {version('rapidocr')}",
        "lines": lines,
        "extracted_text": extracted,
        "limitations": OCR_LIMITATIONS,
    }


def _public_record(record: dict[str, Any]) -> dict[str, Any]:
    return {
        "prescription_id": record["prescription_id"],
        "created_at": record["created_at"],
        "confirmed_text": record["confirmed_text"],
        "user_confirmed": True,
        "image_mime_type": record.get("mime_type"),
        "image_size_bytes": record.get("size_bytes"),
    }


def save_confirmed(text: str, image_bytes: bytes | None = None) -> dict[str, Any]:
    if not text.strip():
        raise ValueError("Review and confirm the transcription before saving it.")
    if len(text) > 10_000:
        raise ValueError("Confirmed text must be 10,000 characters or fewer.")
    stored_filename = None
    mime_type = None
    size_bytes = None
    destination: Path | None = None
    if image_bytes is not None:
        _, mime_type, extension = _validated_image(image_bytes)
        size_bytes = len(image_bytes)
        stored_filename = f"{uuid4()}{extension}"
        root = storage_root()
        destination = (root / stored_filename).resolve()
        if destination.parent != root:
            raise InvalidPrescriptionImage("Invalid private image storage path.")
        destination.write_bytes(image_bytes)
    record = {
        "prescription_id": str(uuid4()),
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "confirmed_text": text,
        "mime_type": mime_type,
        "size_bytes": size_bytes,
        "stored_filename": stored_filename,
    }
    try:
        db.create_prescription(record)
    except Exception:
        if destination is not None:
            destination.unlink(missing_ok=True)
        raise
    return _public_record(record)


def public_prescription(prescription_id: str) -> dict[str, Any] | None:
    record = db.get_prescription(prescription_id)
    return _public_record(record) if record else None


def list_public_prescriptions() -> list[dict[str, Any]]:
    return [_public_record(record) for record in db.list_prescriptions()]


def prescription_file_path(record: dict[str, Any]) -> Path | None:
    stored_filename = record.get("stored_filename")
    if not stored_filename:
        return None
    root = storage_root()
    path = (root / stored_filename).resolve()
    return path if path.parent == root and path.is_file() else None


def delete_prescription(prescription_id: str) -> bool:
    record = db.delete_prescription(prescription_id)
    if record is None:
        return False
    path = prescription_file_path(record)
    if path is not None:
        path.unlink(missing_ok=True)
    return True
