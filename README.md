# Eventline

Eventline is a full-stack ticket-booking kata. Attendees can create an account, discover and filter upcoming events, reserve multiple seats and cancel before the event starts. Organizers can create, edit and archive events or add seats without touching booking history. It is a reservation demo and does not take payments.

**Stack:** Python 3.12, FastAPI, file-backed SQLite, React, Tailwind CSS and Vite. The same app can run behind Vite in development or serve the compiled frontend and the API on one origin.

## Screenshots

| Explore events | My bookings |
| --- | --- |
| ![Desktop event catalog](docs/screenshots/explore.png) | ![Confirmed booking and cancellation control](docs/screenshots/my-bookings.png) |

[Sign-in](docs/screenshots/sign-in.png) · [Organizer dashboard](docs/screenshots/admin.png) · [Mobile catalog](docs/screenshots/mobile-explore.png)

## Run locally

Prerequisites: Python 3.12, Node.js 24 and npm. The backend listens on port 8000, and the frontend's dev proxy forwards requests to it.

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
- **History survives deletion:** Delete archives an event, removes it from discovery, and keeps its globally unique code and booking references. A pre-start archived event can still have its existing reservations cancelled by their owners. An event edit cannot overwrite inventory.
- **Opaque bearer sessions:** Scrypt protects passwords. Sessions are random, expire after 12 hours and can be revoked; only token hashes are stored in SQLite. The browser uses tab-scoped session storage. This demo does not include password reset, email verification, real checkout or a multi-instance architecture. Before public deployment, set up TLS, rate limiting and database backups; do not distribute administrator credentials.
- **Reproducible development:** Backend modules separate validation, authorization, storage and the booking workflow. The Git log shows real red and green changes. One intermediate feature commit also contains initial event work; the tests came first and their subsequent contract fixes are visible. The history is the actual work, not a simulated series of developer actions.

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

**Tools:** ChatGPT (the ChatGPT Dot coding assistant) and Antigravity (Gemini).

**What they did:** ChatGPT read the supplied assessment brief, proposed the implementation, wrote the code and tests, built the React interface, ran the checks, documented the project and created the incremental Git commits. This was an AI-led build commissioned in chat, not a human-written solution with minor autocomplete. Antigravity (Gemini) later audited the repository against all kata requirements, fixed an unclosed SQLite connection in `backend/tests/test_auth.py` that caused a Windows file-lock cleanup error, and re-verified the backend, frontend, and Chromium end-to-end test suites. The commits include AI co-author trailers. The assessment conversation is in the private assessment bundle, not in this public repository.

**Workflow and trade-offs:** AI made it possible to go from a brief to a working vertical slice quickly. It also initially wrote two tests that checked the wrong thing: the duplicate-code update sent a stock field that updates reject, and the event-cutoff test advanced past the session's expiration. Correcting those tests separately helped prove the intended rules rather than the first validation error. The highest-value checks were the concurrent last-seats test and the browser exercises with the real API. Before submission, the candidate should independently run these checks, read the transaction and token code, and be ready to explain what they would change. This section does not claim candidate actions or review that did not happen.
