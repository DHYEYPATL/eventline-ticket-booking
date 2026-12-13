# Eventline

[![Eventline CI](https://github.com/DHYEYPATL/eventline-ticket-booking/actions/workflows/ci.yml/badge.svg?branch=eventline)](https://github.com/DHYEYPATL/eventline-ticket-booking/actions/workflows/ci.yml)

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

### API response and error handling

Eventline uses standard HTTP status codes to distinguish successful operations from validation, authorization, and business-rule failures.

| Status | Meaning | Example |
| --- | --- | --- |
| 200 OK | Request completed successfully | Event updates, booking history, successful cancellation |
| 201 Created | A resource was created | User registration, event creation, ticket booking |
| 204 No Content | Operation completed without a response body | Logout, event archival |
| 401 Unauthorized | Missing, invalid, expired, or revoked authentication token | Accessing a protected endpoint without a valid session |
| 403 Forbidden | Authenticated user lacks the required permission | Attendee attempting to create or modify an event |
| 404 Not Found | Requested event or booking does not exist or is unavailable | Booking a nonexistent or archived event |
| 409 Conflict | Request violates a business constraint | Duplicate event code, insufficient inventory, booking after event start, repeated cancellation |
| 422 Unprocessable Entity | Request contains invalid input | Fractional ticket count, invalid event date, negative inventory, invalid resource ID |

Error responses include a descriptive `detail` message. The frontend displays these messages to users rather than silently ignoring failed requests. Failed bookings and cancellations do not partially modify inventory. Database transactions ensure that inventory changes and booking records are committed or rolled back together.

## Decisions and trade-offs

- **No overselling:** A write transaction acquires the SQLite lock before reading stock or booking status. Checking stock, changing inventory and inserting a booking succeed together or roll back together. Cancellation likewise checks ownership, status and the time cutoff before restoring seats. This favors auditability and a single-instance demo over distributed writes.
- **No rounding drift:** Integer cents are persisted, with the booking taking a snapshot of both unit price and total. Calendar times are normalized to UTC and rendered in the browser's local zone. An event at its start time is no longer bookable or cancellable.
- **History survives deletion:** Delete archives an event, removes it from discovery, and keeps its globally unique code reserved and booking references intact. Existing confirmed bookings remain confirmed and a pre-start archived event can still have its reservations cancelled by their owners. `PUT /api/events/{id}` requires all event fields and cannot overwrite inventory (use `POST /api/events/{id}/add-seats`). Admins can create past-dated events for audit/testing, and SQLite `lower()` search is ASCII-case-insensitive.
- **Opaque bearer sessions (vs. JWT):** Scrypt protects passwords (12–128 characters). Sessions are random opaque bearer tokens stored as SHA-256 hashes in SQLite rather than stateless JWTs, enabling immediate server-side revocation on `POST /api/auth/logout`, 12-hour expiry, and zero JWT signing-key or algorithm-confusion surface for a single-instance app. The browser stores the token in tab-scoped `sessionStorage` (closing the tab ends the session).
- **Reproducible development:** Backend modules separate validation, authorization, storage, shared helpers (`common.py`), and booking business logic (`booking_service.py`). The initial ChatGPT-authored commit sequence includes fast-generated red/green steps. The backend message and seed-time fixes were done test-first, followed by a separate refactor. The frontend fixes were not, except for the disabled-button visual regression test (`test(web): sold-out button must look disabled`).

## TDD Journey

Development followed a test-first approach for the major backend business rules. The commit history records successive specification, implementation, and refactoring steps.

### Red → Green → Refactor examples

1. **Authentication**
   - Specification: [cc1c8551 — authentication tests](https://github.com/DHYEYPATL/eventline-ticket-booking/commit/cc1c8551)
   - Implementation: [ca6973ff — persistent accounts and revocable sessions](https://github.com/DHYEYPATL/eventline-ticket-booking/commit/ca6973ff)
   - The tests specified registration, duplicate account handling, login, and session behavior before the corresponding authentication implementation was introduced.
2. **Event management**
   - Specification: [c417d92f — event authorization, search, and uniqueness tests](https://github.com/DHYEYPATL/eventline-ticket-booking/commit/c417d92f)
   - Implementation: [375a80b1 — event catalog and inventory management](https://github.com/DHYEYPATL/eventline-ticket-booking/commit/375a80b1)
   - The tests covered administrator authorization, event-code uniqueness, upcoming-event discovery, and search behavior.
3. **Booking and concurrent inventory**
   - Specification: [24a48e03 — booking and concurrency tests](https://github.com/DHYEYPATL/eventline-ticket-booking/commit/24a48e03)
   - Implementation: [63859b20 — atomic booking and cancellation](https://github.com/DHYEYPATL/eventline-ticket-booking/commit/63859b20)
   - The test cases specified inventory validation, price snapshots, cancellation rules, and competing booking requests. The implementation introduced SQLite write transactions to prevent overselling.
4. **Invalid SQLite resource identifiers**
   - Red: [c206a125 — resource ID boundary tests](https://github.com/DHYEYPATL/eventline-ticket-booking/commit/c206a125)
   - Green: [401a5091 — route-level resource ID validation](https://github.com/DHYEYPATL/eventline-ticket-booking/commit/401a5091)
   - This is an example with an observable failing CI run. The tests initially exposed HTTP 404 and HTTP 500 responses for invalid identifiers where HTTP 422 validation errors were expected. [View the failing GitHub Actions run](https://github.com/DHYEYPATL/eventline-ticket-booking/actions/runs/49108664745). The subsequent implementation introduced a shared `ResourceId` validation type. [View the successful GitHub Actions run after the fix](https://github.com/DHYEYPATL/eventline-ticket-booking/actions/runs/49108770898).
5. **Booking service refactoring**
   - The booking and cancellation logic was subsequently separated into `booking_service.py`, while shared formatting and HTTP error helpers were extracted into `common.py`: [0a6dc0c7 — extract booking service and shared helpers](https://github.com/DHYEYPATL/eventline-ticket-booking/commit/0a6dc0c7).
   - This refactoring separated business rules from HTTP route definitions without changing the tested behavior.
6. **Frontend visual regression**
   - Specification: [c6a3b9b7 — sold-out button styling test](https://github.com/DHYEYPATL/eventline-ticket-booking/commit/c6a3b9b7)
   - Fix: [36fab179 — disabled button styling correction](https://github.com/DHYEYPATL/eventline-ticket-booking/commit/36fab179)
   - A browser-level regression check exposed a styling issue after the Tailwind migration. The disabled-button styling was corrected in a subsequent commit.

### Development approach

The initial implementation was accelerated with AI assistance. The subsequent verification and refinement process included checking test failures, correcting test assumptions, validating database behavior, and separating business logic into maintainable modules. Not every frontend change followed a formal test-first sequence. The backend business-rule tests and the documented Red → Green examples provide the primary evidence of the TDD process.

## Limitations & Future Work

- **No self-service admin signup:** Admin accounts are created only via `python -m ticketing.cli create-admin`.
- **Administrator provisioning:** Public registration always creates a regular attendee account. Administrator accounts are provisioned separately through the local CLI using `create-admin`. This prevents users from assigning themselves administrator privileges through the registration API.
- **Session lifecycle:** Authentication sessions expire after 12 hours and can be revoked immediately through the logout endpoint. The database stores a SHA-256 digest of each bearer token rather than the raw token.
- **Inventory integrity:** Event inventory is managed separately from event details. Updating an event cannot directly modify its available seats; administrators must use the dedicated add-seats endpoint.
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

AI tools were used throughout the development, implementation, testing, debugging, documentation, and review of Eventline.

### Tools used

1. **ChatGPT**
   ChatGPT assisted with the initial implementation and subsequent development of the application. Its contributions included:
   - Designing the initial backend architecture using FastAPI and SQLite.
   - Generating authentication, event management, and booking functionality.
   - Developing backend tests for validation, authorization, booking, and cancellation rules.
   - Implementing the React frontend and API integration.
   - Developing browser-level smoke tests.
   - Setting up GitHub Actions CI and Docker support.
   - Reviewing test failures and improving implementation details.
   - Preparing project documentation and test reports.

2. **Antigravity (Gemini)**
   Antigravity was used for repository-level implementation, debugging, and verification. Its contributions included:
   - Reviewing the existing repository and assessment requirements.
   - Fixing the SQLite connection cleanup issue in the authentication tests.
   - Refining frontend behavior and Tailwind CSS styling.
   - Improving booking-service separation and shared backend helpers.
   - Refining validation messages and demo data.
   - Running and verifying the application and test suites.

3. **Claude**
   Claude was used as an additional code-review and development-assistance tool. Its contributions included:
   - Reviewing the repository structure and assessment compliance.
   - Identifying UI, styling, validation, and documentation inconsistencies.
   - Reviewing frontend behavior after the Tailwind migration.
   - Suggesting improvements to the separation of backend business logic.
   - Identifying additional edge cases and test opportunities.
   - Helping refine visual regression coverage and developer documentation.

> **Correction:** commit `4236337` added `prompts/chatgpt-session.md`. It was a practice example, not a record of a real session, and I should not have committed it. I removed it in `6bbd205`.

### How AI was incorporated into the workflow

AI tools were used as development assistants rather than treated as unquestionable sources of correct implementation. The workflow involved:
- Providing the assessment requirements and existing repository context.
- Using AI assistance to generate or refine implementation and test cases.
- Reviewing the resulting code, database operations, and API contracts.
- Running backend integration tests, frontend tests, and browser smoke tests.
- Investigating failing assertions and correcting the underlying implementation or test assumptions.
- Re-running verification after changes.
- Documenting design decisions, limitations, and test evidence.

### My reflection

AI significantly accelerated the development of a full-stack application by reducing the time required for initial scaffolding, test generation, debugging, and documentation. However, generated code and tests were not assumed to be correct. Some test assumptions initially needed correction because they were checking the wrong validation outcome or were affected by session-expiry behavior.

The most useful part of the workflow was using tests and actual application behavior to validate AI-generated changes. In particular, concurrent booking tests helped verify that the database transaction strategy prevented overselling, while browser smoke tests verified complete attendee and organizer workflows.

The final implementation also involved deliberate engineering trade-offs, including using revocable opaque bearer sessions instead of JWTs, storing monetary values in integer cents, archiving events to preserve booking history, and using atomic SQLite transactions for inventory management. AI was therefore used to accelerate development and review, while correctness was evaluated through implementation inspection, automated tests, and reproducible verification.

### AI conversation history

The original AI conversation histories associated with this assessment are maintained in the root `prompts/` directory. The directory is intended to contain the actual exported conversation files or accessible public share links for every session used during the assessment. The original export formats are preserved rather than replaced with summaries or reconstructed transcripts. Where a platform does not provide an export, the complete conversation is included in accordance with the assessment instructions.
