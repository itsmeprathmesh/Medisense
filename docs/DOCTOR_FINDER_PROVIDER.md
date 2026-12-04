# Doctor finder provider decision

Updated: 2026-12-04

## Decision

Use Google Maps Platform Places API (New), Text Search, as an optional server-side provider for live listings. Keep a manual Google Maps search link available regardless of whether the Places API key is configured. Do not substitute made-up doctors or static demo listings when the provider is unavailable.

The adapter requests at most ten results and uses an explicit field mask for place ID, name, formatted address, primary type, national phone number, and Google Maps URI. Google documents field masks as required and recommends asking only for needed fields to control response size and costs. The national phone field is an Enterprise-tier field for Text Search; configuring the API can incur Google Cloud billing. Review current [Google Maps Platform pricing](https://developers.google.com/maps/billing-and-pricing/pricing) and the API's [Text Search field requirements](https://developers.google.com/maps/documentation/places/web-service/text-search) before enabling the key.

## Data flow and safeguards

- `GOOGLE_MAPS_API_KEY` is optional and backend-only. The frontend receives only a boolean configuration status; the key is never returned or placed in a `NEXT_PUBLIC_*` variable.
- Browser geolocation is requested only after a user clicks the location button. The result is held in page state. A separate checkbox is required before the backend sends the selected query and typed area and/or coordinates to Google Places.
- When no Places key is configured, or provider search fails, the user can open a manual Google Maps search. That link opens an external site only after the user clicks it.
- Search results are not written to SQLite or browser storage. The API response uses `Cache-Control: no-store`. MediSense adds a `checked_at` time for when the provider response was received; it is not a provider-supplied data refresh time.
- Results are shown with Google Maps attribution and direct Google Maps links. The page displays no ratings, hours, or availability. Users are told to call to verify details and suitability; a listing is not an endorsement.
- The app does not claim that a search checks licenses, appointments, clinical suitability, or real-time availability.

Google's current Places policies prohibit storing or caching most returned Places content, require Google Maps attribution for displayed Places content, and require publicly accessible Terms of Use and Privacy Policy for Places API applications. Those public legal pages are not part of this local-only prototype. A deployed or public integration therefore remains blocked until suitable public terms/privacy pages are prepared and the configured Google Cloud project is reviewed for restrictions, billing, and applicable terms. See [Places API policies and attribution](https://developers.google.com/maps/documentation/places/web-service/policies).

## Verification limits

No Google Maps API key was available or configured, and no live Places request was made. Automated tests use mocked provider responses only. The unconfigured-key fallback and manual Google Maps links were exercised in the browser. Live listing coverage, Google account configuration, billing, and geographic quality were not tested.
