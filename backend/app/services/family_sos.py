"""Locally stored trusted contacts and explicit, preview-bound Family SOS alerts."""

from __future__ import annotations

import base64
import json
import os
import re
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from secrets import token_urlsafe
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from uuid import uuid4

from app import db

PREVIEW_TTL_SECONDS = 300
MAX_PREVIEWS = 200
TWILIO_STATUSES = {"accepted", "scheduled", "queued", "sending", "sent", "delivered", "undelivered", "failed", "canceled"}
_previews: dict[str, dict] = {}
_preview_lock = threading.Lock()


class DuplicateFamilyContact(ValueError):
    pass


class FamilyContactNotFound(ValueError):
    pass


class InvalidFamilyPreview(ValueError):
    pass


class MessagingProviderUnavailable(RuntimeError):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _timestamp(value: datetime | None = None) -> str:
    return (value or _now()).isoformat(timespec="seconds").replace("+00:00", "Z")


def _public_contact(contact: dict) -> dict:
    return {
        "contact_id": contact["contact_id"],
        "created_at": contact["created_at"],
        "name": contact["name"],
        "phone_number": contact["phone_number"],
        "user_confirmed_trusted_contact": contact.get("user_confirmed_at") is not None,
    }


def create_contact(data: dict) -> dict:
    contact = {
        "contact_id": str(uuid4()), "created_at": _timestamp(),
        "name": data["name"], "phone_number": data["phone_number"],
        "user_confirmed_at": _timestamp(),
    }
    try:
        db.create_family_contact(contact)
    except Exception as error:
        if "UNIQUE constraint failed: family_sos_contacts.phone_number" in str(error):
            raise DuplicateFamilyContact("That phone number is already saved as a trusted contact.") from error
        raise
    return _public_contact(contact)


def update_contact(contact_id: str, data: dict) -> dict:
    existing = db.get_family_contact(contact_id)
    if existing is None:
        raise FamilyContactNotFound("Trusted contact not found.")
    try:
        updated = db.update_family_contact(contact_id, data["name"], data["phone_number"], _timestamp())
    except Exception as error:
        if "UNIQUE constraint failed: family_sos_contacts.phone_number" in str(error):
            raise DuplicateFamilyContact("That phone number is already saved as a trusted contact.") from error
        raise
    if not updated:
        raise FamilyContactNotFound("Trusted contact not found.")
    contact = db.get_family_contact(contact_id)
    return _public_contact(contact)


def list_contacts() -> list[dict]:
    return [_public_contact(contact) for contact in db.list_family_contacts()]


def delete_contact(contact_id: str) -> bool:
    return db.delete_family_contact(contact_id)


def provider_mode() -> str:
    sid = os.getenv("TWILIO_ACCOUNT_SID", "").strip()
    auth = os.getenv("TWILIO_AUTH_TOKEN", "").strip()
    from_number = os.getenv("TWILIO_FROM_NUMBER", "").strip()
    service_sid = os.getenv("TWILIO_MESSAGING_SERVICE_SID", "").strip()
    if not any((sid, auth, from_number, service_sid)):
        return "demo"
    if not sid or not auth or bool(from_number) == bool(service_sid):
        return "misconfigured"
    if not re.fullmatch(r"[A-Za-z0-9]{1,64}", sid):
        return "misconfigured"
    return "twilio"


def provider_status() -> dict:
    mode = provider_mode()
    return {
        "mode": mode,
        "provider": "Twilio Programmable Messaging" if mode == "twilio" else "Demo mode (no message is sent)",
        "sends_real_messages": mode == "twilio",
    }


def emergency_contacts() -> list[dict]:
    path = Path(__file__).resolve().parents[1] / "knowledge" / "emergency_contacts.json"
    with path.open(encoding="utf-8") as source_file:
        source = json.load(source_file)
    return source["contacts"]


def _build_message(sender_name: str, location: str | None) -> str:
    body = f"{sender_name} is asking for your help through MediSense Family SOS. Please contact them directly. This is not an emergency dispatch."
    if location:
        body += f"\nLocation shared by {sender_name}: {location}"
    return body


def create_preview(*, contact_id: str, sender_name: str, share_location: bool,
                   latitude: float | None, longitude: float | None) -> dict:
    mode = provider_mode()
    if mode == "misconfigured":
        raise MessagingProviderUnavailable("Twilio settings are incomplete. Review backend environment configuration.")
    contact = db.get_family_contact(contact_id)
    if contact is None:
        raise FamilyContactNotFound("Trusted contact not found.")
    if not contact.get("user_confirmed_at"):
        raise FamilyContactNotFound("Confirm this trusted contact's details before preparing an alert.")
    location_link = None
    if share_location:
        if latitude is None or longitude is None:
            raise InvalidFamilyPreview("Location sharing requires browser coordinates and separate consent.")
        location_link = f"https://maps.google.com/?q={latitude:.6f},{longitude:.6f}"
    message_body = _build_message(sender_name, location_link)
    if len(message_body) > 1600:
        raise InvalidFamilyPreview("The alert message exceeds the supported length.")
    created = _now()
    expires = created + timedelta(seconds=PREVIEW_TTL_SECONDS)
    token = token_urlsafe(32)
    preview = {
        "contact_id": contact_id,
        "recipient_name": contact["name"],
        "recipient_phone": contact["phone_number"],
        "message_body": message_body,
        "location_included": bool(share_location),
        "mode": mode,
        "expires_epoch": time.time() + PREVIEW_TTL_SECONDS,
        "expires_at": _timestamp(expires),
    }
    with _preview_lock:
        expired = [key for key, value in _previews.items() if value["expires_epoch"] <= time.time()]
        for key in expired:
            _previews.pop(key, None)
        while len(_previews) >= MAX_PREVIEWS:
            _previews.pop(next(iter(_previews)))
        _previews[token] = preview
    return {
        "preview_id": token,
        "expires_at": preview["expires_at"],
        "recipient_name": preview["recipient_name"],
        "recipient_phone": preview["recipient_phone"],
        "message_body": preview["message_body"],
        "location_included": preview["location_included"],
        "mode": mode,
    }


def _send_twilio(to: str, body: str) -> tuple[str, str]:
    sid = os.getenv("TWILIO_ACCOUNT_SID", "").strip()
    token = os.getenv("TWILIO_AUTH_TOKEN", "").strip()
    from_number = os.getenv("TWILIO_FROM_NUMBER", "").strip()
    service_sid = os.getenv("TWILIO_MESSAGING_SERVICE_SID", "").strip()
    if provider_mode() != "twilio":
        raise MessagingProviderUnavailable("Twilio is not fully configured; no message was sent.")
    if from_number and not re.fullmatch(r"\+[1-9][0-9]{7,14}", from_number):
        raise MessagingProviderUnavailable("TWILIO_FROM_NUMBER must be in E.164 format; no message was sent.")
    form = {"To": to, "Body": body}
    if service_sid:
        form["MessagingServiceSid"] = service_sid
    else:
        form["From"] = from_number
    authorization = base64.b64encode(f"{sid}:{token}".encode()).decode("ascii")
    request = Request(
        f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
        data=urlencode(form).encode(),
        headers={"Authorization": f"Basic {authorization}", "Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=10) as response:
            raw = response.read(64_001)
            if len(raw) > 64_000:
                raise MessagingProviderUnavailable("Twilio returned an oversized response; delivery status is unknown.")
            result = json.loads(raw)
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError, OSError) as error:
        raise MessagingProviderUnavailable(
            "Twilio did not confirm the request; delivery status is unknown. Check the Twilio console before retrying."
        ) from error
    status = result.get("status") if isinstance(result, dict) else None
    message_id = result.get("sid") if isinstance(result, dict) else None
    if status not in TWILIO_STATUSES or not isinstance(message_id, str) or not message_id:
        raise MessagingProviderUnavailable(
            "Twilio did not return a recognized message status; delivery status is unknown. Check the provider before retrying."
        )
    return status, message_id


def send_preview(preview_id: str) -> dict:
    with _preview_lock:
        preview = _previews.get(preview_id)
        if preview is None:
            raise InvalidFamilyPreview("The preview is invalid or already used. Prepare a new message preview.")
        if preview["expires_epoch"] <= time.time():
            _previews.pop(preview_id, None)
            raise InvalidFamilyPreview("The preview expired. Prepare a new message preview.")
        _previews.pop(preview_id, None)

    contact = db.get_family_contact(preview["contact_id"])
    if contact is None or not contact.get("user_confirmed_at"):
        raise FamilyContactNotFound("The trusted contact changed or was removed. Prepare a new preview.")
    if contact["name"] != preview["recipient_name"] or contact["phone_number"] != preview["recipient_phone"]:
        raise FamilyContactNotFound("The trusted contact changed after preview. Prepare a new preview.")

    mode = provider_mode()
    if mode == "misconfigured":
        raise MessagingProviderUnavailable("Twilio settings are incomplete. No message was sent.")
    if mode != preview["mode"]:
        raise InvalidFamilyPreview("The message provider mode changed after preview. Review a new preview before sending.")
    if mode == "demo":
        status, message_id = "demo_not_sent", None
        provider = "demo"
    else:
        status, message_id = _send_twilio(preview["recipient_phone"], preview["message_body"])
        provider = "twilio"
    return {
        "status": status,
        "provider": provider,
        "message_id": message_id,
        "recipient_name": preview["recipient_name"],
        "recipient_phone": preview["recipient_phone"],
        "message_body": preview["message_body"],
        "location_included": preview["location_included"],
        "limitations": [
            "Family SOS is not emergency dispatch. Call emergency services directly for immediate danger.",
            "The displayed provider status is the only status MediSense received. A queued or sent message is not proof of delivery.",
        ],
    }
