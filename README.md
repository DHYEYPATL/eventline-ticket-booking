<div align="center">

# Eventline

**Full-stack Event Ticket Booking System — atomic inventory, revocable sessions, and test-driven backend.**

[![Eventline CI](https://github.com/DHYEYPATL/eventline-ticket-booking/actions/workflows/ci.yml/badge.svg?branch=eventline)](https://github.com/DHYEYPATL/eventline-ticket-booking/actions/workflows/ci.yml)
[![Architecture diagram](https://gitdiagram.com/diagram-badge.svg)](https://gitdiagram.com/dhyeypatl/eventline-ticket-booking?utm_source=readme&utm_medium=badge)
[![Demo Video](https://img.shields.io/badge/Demo_Video-1080p_Walkthrough-blue?logo=googledrive&logoColor=white)](https://drive.google.com/file/d/1qQ04Srli1HfIO9fEHzJ60TmoYNkolVI4/view?usp=drivesdk)
![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-v4-06B6D4?logo=tailwindcss&logoColor=white)

[Demo Video](https://drive.google.com/file/d/1qQ04Srli1HfIO9fEHzJ60TmoYNkolVI4/view?usp=drivesdk) · [Interactive Architecture](https://gitdiagram.com/dhyeypatl/eventline-ticket-booking?utm_source=readme&utm_medium=picture) · [Test Report](docs/test-report.md) · [Screenshots](#screenshots) · [Quick Start](#quick-start) · [API](#api)

</div>

---

Eventline lets attendees register, sign in, search upcoming events, reserve tickets atomically, and cancel before an event starts. Organizers can create, update, and archive events or add seats without mutating historical bookings.

## Architecture

[![Architecture diagram of dhyeypatl/eventline-ticket-booking](docs/architecture.jpg)](https://gitdiagram.com/dhyeypatl/eventline-ticket-booking?utm_source=readme&utm_medium=picture)

## Screenshots

| Explore Events | My Bookings | Sign In |
| :---: | :---: | :---: |
| ![Desktop event catalog](docs/screenshots/explore.png) | ![Confirmed booking and cancellation control](docs/screenshots/my-bookings.png) | ![Sign-in screen](docs/screenshots/sign-in.png) |

| Organizer Dashboard | Mobile Catalog |
| :---: | :---: |
| ![Organizer dashboard](docs/screenshots/admin.png) | ![Mobile catalog](docs/screenshots/mobile-explore.png) |

## Quick Start

**Prerequisites:** Python 3.12+ (verified on 3.12 and 3.13) and Node.js 22+.

### 1. Backend (`:8000`)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate              # Windows PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m ticketing.cli seed-demo     # optional: 5 sample events (IST hours)
python -m ticketing.cli create-admin organizer@example.test  # optional admin account
python -m uvicorn ticketing.app:app --reload
```

### 2. Frontend (`:5173`)

```bash
cd frontend
npm ci
npm run dev
```

Open `http://localhost:5173` (interactive API docs at `http://127.0.0.1:8000/docs`). SQLite defaults to `backend/data/eventline.sqlite3`; set `EVENTLINE_DB` to use a custom path.

<details>
<summary>Optional: Single-origin Docker container</summary>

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
| **Public** | `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/health` |
| **Signed in** | `GET /api/auth/me`, `POST /api/auth/logout`, `GET /api/events`, `GET /api/events/search` |
| **Bookings** | `POST /api/events/{id}/book`, `GET /api/bookings/me`, `POST /api/bookings/{id}/cancel` |
| **Admin only** | `GET /api/events/manage`, `POST /api/events`, `PUT /api/events/{id}`, `DELETE /api/events/{id}`, `POST /api/events/{id}/add-seats` |

- Send `Authorization: Bearer <access_token>` for protected routes.
- `GET /api/events/search` filters by `name`, `venue`, `category`, `date_from` / `date_to` (ISO 8601 with offset), and `min_price` / `max_price`.
- Status codes: `200`/`201`/`204` success · `401` invalid/expired/revoked token · `403` non-admin on admin route · `404` missing/archived resource · `409` business-rule conflict (duplicate code, insufficient seats, started event, double cancel) · `422` validation or out-of-range ID error.

## Design Decisions & Limitations

| Topic | Decision |
| --- | --- |
| **Concurrency & Stock** | `connection(..., write=True)` acquires SQLite's write lock (`BEGIN IMMEDIATE`) before reading inventory or booking status, preventing overselling and double-cancellation races. |
| **Money & Time** | Prices are stored as integer cents/paise; bookings snapshot unit price and total. Timestamps normalize to UTC and render in the browser's local timezone. |
| **Event Archival** | `DELETE` soft-archives (`archived = 1`), keeping event codes reserved and booking history intact. `PUT` requires all fields and rejects `seats_available` (use `POST /api/events/{id}/add-seats`). |
| **Sessions (vs. JWT)** | Passwords (12–128 chars) use `scrypt`. Sessions use random opaque bearer tokens stored as SHA-256 hashes in SQLite (12h expiry, instant logout revocation, tab-scoped `sessionStorage`). |
| **Known Scope Limits** | Admin accounts are provisioned only via CLI (`create-admin`); no login rate limiting, email verification, payments, or multi-node scaling; SQLite `lower()` is ASCII-case-insensitive; admins may create past-dated events for testing. |

## Verification & TDD Journey

```bash
# Backend tests + branch coverage (27 passed, 97% coverage)
cd backend && python -m pip install -r requirements-dev.txt
python -m coverage run --branch --source=ticketing --omit='ticketing/cli.py' -m unittest discover -s tests -v
python -m coverage report --fail-under=85

# Frontend unit tests, build, and Playwright Chromium E2E (from repo root)
npm --prefix frontend ci && npm --prefix frontend test && npm --prefix frontend run build
python -m pip install -r backend/requirements.txt -r backend/requirements-browser.txt
python -m playwright install chromium && python tests/browser_smoke.py
```

Full run output and environment details are in [docs/test-report.md](docs/test-report.md). Key Red → Green → Refactor sequences:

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
