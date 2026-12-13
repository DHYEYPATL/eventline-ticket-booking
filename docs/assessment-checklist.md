# Incubyte assessment traceability

The numbers refer to the lines of the supplied assessment text. This page tracks requirements; it is not a substitute for the AI conversation.

| Brief lines | Requirement | Implementation and evidence |
| --- | --- | --- |
| 1–12 | Full-stack kata using an allowed backend | FastAPI API, React SPA, [interactive API docs and setup](../README.md). |
| 14–15 | Real database, not in-memory | [SQLite schema and transactions](../backend/ticketing/store.py); [reopen the database using a new application instance](../backend/tests/test_integrity.py). |
| 17–21 | Register, log in, protect endpoints with a token | [Auth routes](../backend/ticketing/auth.py) and [session/password checks](../backend/tests/test_auth.py). Opaque bearer tokens satisfy token-based authentication. |
| 22–24 | Admin creates an event; signed-in attendees list upcoming events | [Catalog routes](../backend/ticketing/catalog.py), [role and timeline checks](../backend/tests/test_events.py). |
| 25–26 | Search by name, venue, category, date and price | [Catalog filters](../backend/ticketing/catalog.py) and [combined-range tests](../backend/tests/test_events.py). |
| 27–28 | Admin edits or deletes an event | [Admin API](../backend/ticketing/catalog.py), [role and delete checks](../backend/tests/test_events.py). Deletion archives the row to preserve booking history. |
| 29–33 | Book an integer ticket count, decrement stock; only admin can add seats | [Booking transaction](../backend/ticketing/bookings.py), [catalog admin route](../backend/ticketing/catalog.py), [stock and race tests](../backend/tests/test_booking.py). |
| 34–35 | List only the signed-in user's bookings; only the owner may cancel | [Owner-filtered booking routes](../backend/ticketing/bookings.py) and [owner/admin rejection tests](../backend/tests/test_booking.py). |
| 36–37 | Event fields, identifiers and inventory | [Event model and validation](../backend/ticketing/catalog.py) plus [SQLite constraints](../backend/ticketing/store.py). |
| 39–41 | Reject duplicate codes on both create and edit | [Case-insensitive unique constraint](../backend/ticketing/store.py) and [both conflict cases](../backend/tests/test_events.py). |
| 42–45 | Reject invalid quantities, overselling and time-expired reservations | [Booking checks](../backend/ticketing/bookings.py) and [invalid-count and cutoff coverage](../backend/tests/test_booking.py). |
| 46–48 | Store owner, event, count, original total, timestamp and status | [Booking schema and insert](../backend/ticketing/bookings.py); [price snapshot and persistence checks](../backend/tests/test_booking.py). |
| 49–51 | Restore stock once on pre-start owner cancellation | [Atomic cancellation](../backend/ticketing/bookings.py), [owner and cutoff checks](../backend/tests/test_booking.py), and [concurrent cancellation](../backend/tests/test_integrity.py). |
| 52–55 | HTML5, CSS3, Tailwind and React SPA | [HTML entry](../frontend/index.html), [React entry](../frontend/src/main.jsx), [Tailwind stylesheet](../frontend/src/style.css). |
| 56–58 | Registration/sign-in, upcoming dashboard and filters | [Account UI](../frontend/src/Auth.jsx), [catalog controls](../frontend/src/Events.jsx), [attendee browser flow](../tests/browser_smoke.py). |
| 59–62 | Ticket picker; disable sold-out or started events; My Bookings and eligible cancellation | [Booking UI](../frontend/src/Events.jsx) and [frontend rules test](../frontend/src/format.test.js). |
| 63–65 | Admin forms; responsive design | [Admin UI](../frontend/src/Admin.jsx), [Chromium organizer flow and mobile check](../tests/browser_smoke.py), [screenshots](screenshots/). |
| 67–71 | Tests first, red/green/refactor, meaningful coverage | The history starts with auth and event tests, then implementations. Booking tests precede atomic inventory code. The follow-up ID validation added failing tests before the fix. See the [test report](test-report.md). |
| 72–79 | Readable code and incremental Git history | [API modules](../backend/ticketing/), [separate React views](../frontend/src/), [architecture decisions](../README.md); commits describe actual changes, not a target count. |
| 80–93 | AI transparency and a co-author trailer for AI-assisted commits | AI authorship is recorded in the project history; check with `git log --format=%B`. |
| 94–101 | The required AI usage section and interview discussion | [My AI Usage](../README.md#my-ai-usage); discussion prompts below. A candidate still needs to review and explain the code. |
| 103–110 | Repository or bundle; README with setup/screenshots/AI; test report | The public repository opens directly to the source. [Setup and screenshots](../README.md), [report](test-report.md), [CI](../.github/workflows/ci.yml). |
| 111–117 | Complete AI chat record, with permitted redactions only | The private submission copy includes the visible, verbatim assessment conversation under `prompts/`. The public repository does not publish that private conversation. Use the private bundle for a self-contained submission. |
| 118–119 | Optional live deployment | Not deployed. The [container](../Dockerfile) and [browser CI](../.github/workflows/ci.yml) are not a public application URL. |
| 120–125 | Fresh, original kata work | Fresh root commit `f43dd03`, dated 13 Dec 2026 after receipt. No earlier kata repository was used; AI-led implementation is disclosed in the README. |
| 127–139 | Choose one of the permitted delivery routes | GitHub is browsable. The separate private bundle is the self-contained route with prompts included. The owner handles the form and upload. |

## Interview practice

1. Walk through a successful booking and explain why the inventory check is inside `BEGIN IMMEDIATE`.
2. Start the two-buyer test with four seats and bids for three seats each. Predict both responses and the final inventory before running it.
3. Explain why cancelling twice restores seats once, why the booking price is immutable, and why archiving is different from erasing the event.
4. Explain why the app stores integer cents and normalized UTC times, and when a single SQLite writer would stop being a good fit.
5. Describe precisely which parts ChatGPT produced and what you independently verified. Do not claim that you wrote or manually tested work you have not reviewed.
