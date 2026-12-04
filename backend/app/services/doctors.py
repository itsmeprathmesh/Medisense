"""Optional, non-persistent Google Places adapter for doctor and clinic search."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

PROVIDER_NAME = "Google Maps Platform Places API (New)"
FIELD_MASK = ",".join((
    "places.id", "places.displayName", "places.formattedAddress",
    "places.primaryTypeDisplayName", "places.nationalPhoneNumber", "places.googleMapsUri",
))


class PlacesUnavailable(RuntimeError):
    """The configured provider could not return usable current search results."""


def configured() -> bool:
    return bool(os.getenv("GOOGLE_MAPS_API_KEY", "").strip())


def _maps_url(value: Any, place_id: str) -> str:
    if isinstance(value, str) and value.startswith("https://www.google.com/maps/"):
        return value
    return f"https://www.google.com/maps/search/?api=1&query_place_id={quote(place_id, safe='')}"


def search_places(*, query: str, location_text: str | None, latitude: float | None,
                  longitude: float | None, api_key: str | None = None, timeout: float = 8) -> dict:
    key = api_key if api_key is not None else os.getenv("GOOGLE_MAPS_API_KEY", "").strip()
    if not key:
        raise PlacesUnavailable("Google Places is not configured. Use the manual Google Maps search instead.")
    text_query = f"{query} near {location_text}" if location_text else query
    payload: dict[str, Any] = {"textQuery": text_query, "maxResultCount": 10}
    if latitude is not None and longitude is not None:
        payload["locationBias"] = {
            "circle": {"center": {"latitude": latitude, "longitude": longitude}, "radius": 10000.0}
        }
    request = Request(
        "https://places.googleapis.com/v1/places:searchText",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "X-Goog-Api-Key": key,
            "X-Goog-FieldMask": FIELD_MASK,
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            raw = response.read(1_000_001)
            if len(raw) > 1_000_000:
                raise PlacesUnavailable("Google Places returned an oversized response. Try the manual Google Maps search.")
            body = json.loads(raw)
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError, OSError) as error:
        raise PlacesUnavailable("Google Places search did not return usable results. Try the manual Google Maps search.") from error
    if not isinstance(body, dict) or not isinstance(body.get("places", []), list):
        raise PlacesUnavailable("Google Places returned an unexpected response. Try the manual Google Maps search.")
    results: list[dict[str, Any]] = []
    for place in body.get("places", [])[:10]:
        if not isinstance(place, dict):
            continue
        place_id = place.get("id")
        display_name = place.get("displayName")
        name = display_name.get("text") if isinstance(display_name, dict) else None
        if not isinstance(place_id, str) or not place_id.strip() or not isinstance(name, str) or not name.strip():
            continue
        results.append({
            "place_id": place_id,
            "provider_name": name[:200],
            "address": place.get("formattedAddress") if isinstance(place.get("formattedAddress"), str) else None,
            "specialty": (place.get("primaryTypeDisplayName", {}).get("text")
                          if isinstance(place.get("primaryTypeDisplayName"), dict) else None),
            "phone": place.get("nationalPhoneNumber") if isinstance(place.get("nationalPhoneNumber"), str) else None,
            "maps_url": _maps_url(place.get("googleMapsUri"), place_id),
        })
    return {
        "status": "results" if results else "no_results",
        "provider": PROVIDER_NAME,
        "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "results": results,
        "limitations": [
            "Listings are provider data, not endorsements. Confirm the practice is appropriate for your needs.",
            "Call to verify contact details and availability; this search does not confirm appointments or opening status.",
            "Results are not stored by MediSense. They reflect the provider response at the checked time shown.",
        ],
    }
