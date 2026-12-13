# Eventline

[![Eventline CI](https://github.com/DHYEYPATL/eventline-ticket-booking/actions/workflows/ci.yml/badge.svg?branch=eventline)](https://github.com/DHYEYPATL/eventline-ticket-booking/actions/workflows/ci.yml) [![Architecture diagram](https://gitdiagram.com/diagram-badge.svg)](https://gitdiagram.com/dhyeypatl/eventline-ticket-booking?utm_source=readme&utm_medium=badge)

Eventline is a full-stack Event Ticket Booking System built with **Python 3.12+ (FastAPI)**, **file-backed SQLite**, **React**, **Tailwind CSS**, and **Vite**. Attendees can register, sign in, search upcoming events, reserve tickets atomically, and cancel before the event starts; organizers can create, edit, and archive events or add seats without affecting booking history.

- **Narrated Demo Video (Google Drive):** [Watch 1080p Walkthrough](https://drive.google.com/file/d/1qQ04Srli1HfIO9fEHzJ60TmoYNkolVI4/view?usp=drivesdk) · [Local MP4](docs/demo/demo-1080p.mp4) · [Subtitles (SRT)](docs/demo/captions.en.srt) *(fictional demo data; synthetic `edge-tts` `en-US-AriaNeural` voiceover)*
- **Architecture Diagram:** [Interactive GitDiagram](https://gitdiagram.com/dhyeypatl/eventline-ticket-booking?utm_source=readme&utm_medium=picture)
- **Test Report:** [docs/test-report.md](docs/test-report.md) (`27` backend tests, `97%` coverage, `4` frontend unit tests, `2` Chromium E2E flows)

[![Architecture diagram of dhyeypatl/eventline-ticket-booking](https://gitdiagram.com/dhyeypatl/eventline-ticket-booking/diagram.png)](https://gitdiagram.com/dhyeypatl/eventline-ticket-booking?utm_source=readme&utm_medium=picture)

## Screenshots

| Explore events | My bookings | Sign in |
| --- | --- | --- |
| ![Desktop event catalog](docs/screenshots/explore.png) | ![Confirmed booking and cancellation control](docs/screenshots/my-bookings.png) | ![Sign-in screen](docs/screenshots/sign-in.png) |

| Organizer dashboard | Mobile catalog |
| --- | --- |
| ![Organizer dashboard](docs/screenshots/admin.png) | ![Mobile catalog](docs/screenshots/mobile-explore.png) |

## Run Locally

Prerequisites: Python 3.12+ (verified on 3.12 and 3.13) and Node.js 22+.

**Backend (port 8000):**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate              # Windows PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m ticketing.cli seed-demo     # optional: 5 sample events (IST hours)
python -m ticketing.cli create-admin organizer@example.test  # optional admin account
python -m uvicorn ticketing.app:app --reload
```

**Frontend (port 5173):**

```bash
cd frontend
npm ci
npm run dev
```

Open `http://localhost:5173` (API docs at `http://127.0.0.1:8000/docs`). SQLite defaults to `backend/data/eventline.sqlite3`; set `EVENTLINE_DB` to override.

<details>
<summary>Optional Docker run (single-origin container)</summary>

```bash
docker build -t eventline .
docker run --rm -p 8000:8000 -v eventline-data:/data eventline
docker exec CONTAINER python -m ticketing.cli seed-demo
docker exec -it CONTAINER python -m ticketing.cli create-admin organizer@example.test
```

</details>

## API

| Access | Endpoints |
| --- | --- |
| Public | `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/health` |
| Signed in | `GET /api/auth/me`, `POST /api/auth/logout`, `GET /api/events`, `GET /api/events/search` |
| Signed in | `POST /api/events/{id}/book`, `GET /api/bookings/me`, `POST /api/bookings/{id}/cancel` |
| Admin only | `GET /api/events/manage`, `POST /api/events`, `PUT /api/events/{id}`, `DELETE /api/events/{id}`, `POST /api/events/{id}/add-seats` |

- Send `Authorization: Bearer <access_token>` for protected routes.
- Search supports `name`, `venue`, `category`, `date_from` / `date_to` (ISO 8601 with offset), and `min_price` / `max_price`.
- Status codes: `200`/`201`/`204` on success, `401` invalid/expired/revoked token, `403` non-admin on admin routes, `404` missing/archived resource, `409` business-rule conflict (duplicate code, insufficient seats, started event, double cancel), `422` invalid input or out-of-range ID.

## Design Decisions & Limitations

- **No overselling:** `connection(..., write=True)` issues `BEGIN IMMEDIATE` before reading stock or booking status, keeping inventory updates and booking/cancellation writes atomic.
- **No rounding drift:** Prices are stored in integer cents/paise; bookings snapshot both unit price and total. Times are normalized to UTC and rendered in local time.
- **History survives deletion:** `DELETE` archives an event (`archived = 1`), keeping its unique code reserved and existing bookings intact; pre-start archived events can still be cancelled by their owners. `PUT` requires all fields and rejects `seats_available` (use `POST /api/events/{id}/add-seats`).
- **Opaque bearer sessions (vs. JWT):** Passwords (12–128 chars) use `scrypt`. Sessions use random opaque tokens stored as SHA-256 hashes in SQLite (12h expiry, immediate revocation on logout, tab-scoped `sessionStorage`).
- **Known scope limits:** Admin accounts are created only via CLI (`create-admin`); no login rate limiting, email verification, payment checkout, or multi-node scaling; SQLite `lower()` search is ASCII-case-insensitive; admins may create past-dated events for testing.

## Verification & TDD Journey

```bash
# Backend + coverage
cd backend && python -m pip install -r requirements-dev.txt
python -m coverage run --branch --source=ticketing --omit='ticketing/cli.py' -m unittest discover -s tests -v
python -m coverage report --fail-under=85

# Frontend + Chromium E2E (from repo root)
npm --prefix frontend ci && npm --prefix frontend test && npm --prefix frontend run build
python -m pip install -r backend/requirements.txt -r backend/requirements-browser.txt
python -m playwright install chromium && python tests/browser_smoke.py
```

Key Red → Green → Refactor commits (full evidence in [docs/test-report.md](docs/test-report.md)):
- **Booking & concurrency:** [24a48e0](https://github.com/DHYEYPATL/eventline-ticket-booking/commit/24a48e0) → [63859b2](https://github.com/DHYEYPATL/eventline-ticket-booking/commit/63859b2)
- **Resource ID boundaries:** [c206a12](https://github.com/DHYEYPATL/eventline-ticket-booking/commit/c206a12) ([failing CI](https://github.com/DHYEYPATL/eventline-ticket-booking/actions/runs/49108664745)) → [401a509](https://github.com/DHYEYPATL/eventline-ticket-booking/commit/401a509) ([passing CI](https://github.com/DHYEYPATL/eventline-ticket-booking/actions/runs/49108770898))
- **Grammar, IST seed hours & SOLID refactor:** [a0def13](https://github.com/DHYEYPATL/eventline-ticket-booking/commit/a0def13) → [3314f04](https://github.com/DHYEYPATL/eventline-ticket-booking/commit/3314f04) → [0a6dc0c](https://github.com/DHYEYPATL/eventline-ticket-booking/commit/0a6dc0c) (`booking_service.py`, `common.py`)
- **Disabled button visual regression:** [c6a3b9b](https://github.com/DHYEYPATL/eventline-ticket-booking/commit/c6a3b9b) → [36fab17](https://github.com/DHYEYPATL/eventline-ticket-booking/commit/36fab17)

## My AI Usage

- **ChatGPT:** Generated the initial FastAPI/SQLite/React application, backend/frontend tests, CI workflow, Dockerfile, and initial documentation (AI-led build).
- **Antigravity (Gemini):** Audited the repo, fixed a Windows SQLite connection cleanup error in `test_auth.py`, implemented bug fixes, Tailwind migration, and the `booking_service.py`/`common.py` refactor, recorded the walkthrough video, and verified all suites.
- **Claude:** Reviewed the repository, identified the Tailwind disabled-button regression, UI/CLI/grammar bugs, and SOLID refactor opportunity (`test_polish.py` and fix snippets came from Claude's review).
- **Reflection:** AI accelerated scaffolding, testing, and documentation, while automated tests and real browser verification caught wrong test assumptions (such as session expiry masking a cutoff check and CSS specificity overriding disabled button styles) and proved concurrency safety under SQLite `BEGIN IMMEDIATE`.
- **Correction:** Commit `4236337` added `prompts/chatgpt-session.md` (a practice example, not a real export); it was removed in `6bbd205`.
- **AI conversation history:** `prompts/` holds the Antigravity export ([antigravity-session.jsonl](prompts/antigravity-session.jsonl)) and share links or full copies of the other AI sessions.
