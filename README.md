# Eventline

Eventline is a full-stack ticket-booking kata. Attendees can create an account, discover and filter upcoming events, reserve multiple seats and cancel before the event starts. Organizers can create, edit and archive events or add seats without touching booking history. It is a reservation demo and does not take payments.

**Stack:** Python 3.12, FastAPI, file-backed SQLite, React, Tailwind CSS and Vite. The same app can run behind Vite in development or serve the compiled frontend and the API on one origin.

## Screenshots

| Explore events | My bookings | Sign in |
| --- | --- | --- |
| ![Desktop event catalog](docs/screenshots/explore.png) | ![Confirmed booking and cancellation control](docs/screenshots/my-bookings.png) | ![Sign-in screen](docs/screenshots/sign-in.png) |

| Organizer dashboard | Mobile catalog |
| --- | --- |
| ![Organizer dashboard](docs/screenshots/admin.png) | ![Mobile catalog](docs/screenshots/mobile-explore.png) |

## Run locally

Prerequisites: Python 3.12+ (verified on 3.12 and 3.13), Node.js 22+ and npm. The backend listens on port 8000, and the frontend's dev proxy forwards requests to it.

**Terminal 1: backend**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate              # Windows PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m ticketing.cli seed-demo     # optional: five fictional events
python -m ticketing.cli create-admin organizer@example.test  # optional: prompts for a password
python -m uvicorn ticketing.app:app --reload
```

**Terminal 2: frontend**

```bash
cd frontend
npm ci
npm run dev
```

Open the URL Vite prints (usually http://localhost:5173), create an attendee account and sign in. Use the optional admin account for the **Admin** tab. The admin email must not already be registered as an attendee. API documentation is at http://127.0.0.1:8000/docs.

SQLite defaults to `backend/data/eventline.sqlite3` when started from `backend`. Set `EVENTLINE_DB` to an absolute path to isolate testing and development. Seed data is idempotent by event code and does not reset existing inventory. To start fresh, point both the CLI and the server at a new database file rather than deleting an existing file.

## API

| Access | Endpoints |
| --- | --- |
| Public | `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/health` |
| Signed in | `GET /api/auth/me`, `POST /api/auth/logout` |
| Signed in | `GET /api/events`, `GET /api/events/search` |
| Signed in | `POST /api/events/{id}/book`, `GET /api/bookings/me`, `POST /api/bookings/{id}/cancel` |
| Admin only | `GET /api/events/manage`, `POST /api/events`, `PUT /api/events/{id}`, `DELETE /api/events/{id}`, `POST /api/events/{id}/add-seats` |

Send `Authorization: Bearer <access_token>` for protected routes. Search combines `name` and `venue` substrings, exact `category`, inclusive `date_from` / `date_to` (ISO 8601 with an offset), and inclusive `min_price` / `max_price`. Prices are rupees and JSON responses use decimal strings. Booking and seat changes accept JSON integers: `{"tickets":2}` and `{"seats":50}`.

## Decisions and trade-offs

- **No overselling:** A write transaction acquires the SQLite lock before reading stock or booking status. Checking stock, changing inventory and inserting a booking succeed together or roll back together. Cancellation likewise checks ownership, status and the time cutoff before restoring seats. This favors auditability and a single-instance demo over distributed writes.
- **No rounding drift:** Integer cents are persisted, with the booking taking a snapshot of both unit price and total. Calendar times are normalized to UTC and rendered in the browser's local zone. An event at its start time is no longer bookable or cancellable.
- **History survives deletion:** Delete archives an event, removes it from discovery, and keeps its globally unique code reserved and booking references intact. Existing confirmed bookings remain confirmed and a pre-start archived event can still have its reservations cancelled by their owners. `PUT /api/events/{id}` requires all event fields and cannot overwrite inventory (use `POST /api/events/{id}/add-seats`). Admins can create past-dated events for audit/testing, and SQLite `lower()` search is ASCII-case-insensitive.
- **Opaque bearer sessions (vs. JWT):** Scrypt protects passwords (12–128 characters). Sessions are random opaque bearer tokens stored as SHA-256 hashes in SQLite rather than stateless JWTs, enabling immediate server-side revocation on `POST /api/auth/logout`, 12-hour expiry, and zero JWT signing-key or algorithm-confusion surface for a single-instance app. The browser stores the token in tab-scoped `sessionStorage` (closing the tab ends the session).
- **Reproducible development:** Backend modules separate validation, authorization, storage, shared helpers (`common.py`), and booking business logic (`booking_service.py`). The initial ChatGPT-authored commit sequence includes fast-generated red/green steps. The backend message and seed-time fixes were done test-first, followed by a separate refactor. The frontend fixes were not, except for the disabled-button visual regression test (`test(web): sold-out button must look disabled`).

## TDD Journey

Key Red → Green → Refactor sequences in the commit history:
- **Booking & anti-oversell (`24a48e0` → `63859b2`)**: Failing booking/concurrency tests first, followed by atomic `BEGIN IMMEDIATE` reservation and cancellation.
- **SQLite resource ID boundaries (`c206a12` → `401a509`)**: Failing out-of-range ID tests (`0`, `-1`, `2**63`) first, followed by shared `ResourceId` route validation.
- **Grammar, IST seed hours & SOLID refactor (`a0def13` → `3314f04` → `0a6dc0c`)**: Failing `test_polish.py` assertions first, followed by minimal fixes and a pure refactor extracting `booking_service.py` and `common.py`.
- **Disabled button visual regression (`c6a3b9b` → `36fab17`)**: Failing Playwright CSS check on the sold-out button first, followed by `.button:disabled` specificity fix.

## Limitations & Future Work

- **No self-service admin signup:** Admin accounts are created only via `python -m ticketing.cli create-admin`.
- **Full-replace `PUT`:** `PUT /api/events/{id}` requires all event fields (no partial `PATCH`).
- **Demo scope:** No login rate limiting, email verification, password reset, payment checkout, or multi-instance horizontal scaling (single-writer SQLite).
- **ASCII search:** SQLite `lower()` is ASCII-case-insensitive.

## Verification

```bash
cd backend
python -m pip install -r requirements-dev.txt
python -m coverage run --branch --source=ticketing --omit='ticketing/cli.py' -m unittest discover -s tests -v
python -m coverage report --fail-under=85
```

From the repository root:

```bash
npm --prefix frontend ci
npm --prefix frontend test
npm --prefix frontend run build
python -m pip install -r backend/requirements.txt -r backend/requirements-browser.txt
python -m playwright install chromium
python tests/browser_smoke.py
```

The browser smoke test starts an isolated local server with a temporary database. Set `SCREENSHOT_DIR` to write screenshots outside the repository. See the [test report](docs/test-report.md) and the [CI workflow](.github/workflows/ci.yml).

### Optional container run

```bash
docker build -t eventline .
docker run --rm -p 8000:8000 -v eventline-data:/data eventline
# In a second terminal, replace CONTAINER with the running container name:
docker exec CONTAINER python -m ticketing.cli seed-demo
docker exec -it CONTAINER python -m ticketing.cli create-admin organizer@example.test
```

## My AI Usage

**Tools:** ChatGPT, Antigravity (Gemini), and Claude.

**What they did:** ChatGPT generated the initial application, tests, docs, and commits. Antigravity (Gemini) audited the repository, fixed a Windows SQLite connection cleanup error in `backend/tests/test_auth.py`, implemented the bug fixes, Tailwind CSS migration, and `booking_service.py` / `common.py` refactor, and re-verified all suites locally. Claude reviewed the `eventline` branch and identified the Tailwind CSS gap, UI/CLI/grammar bugs, leftover `main` branch, doc inconsistencies, the disabled-button styling regression, and the SOLID refactoring opportunity. `test_polish.py` and the fix snippets came from Claude's review; those commits carry Claude and Antigravity co-author trailers.

> **Correction:** commit `4236337` added `prompts/chatgpt-session.md`. It was a practice example, not a record of a real session, and I should not have committed it. I removed it in `6bbd205`.

**Workflow and trade-offs:** AI made it possible to go from a brief to a working vertical slice quickly. It also initially wrote two tests that checked the wrong thing: the duplicate-code update sent a stock field that updates reject, and the event-cutoff test advanced past the session's expiration. Correcting those tests separately helped prove the intended rules rather than the first validation error. The highest-value checks were the concurrent last-seats test and the browser exercises with the real API.
