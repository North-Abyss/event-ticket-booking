# Eventide — Event Ticket Booking System

**Author:** Yuvanesh KS ([@North-Abyss](https://github.com/North-Abyss))

An event discovery and ticket-booking SPA built for the Incubyte TDD Kata.

> **Status:** Feature-complete. The FastAPI + SQLite backend and the React/Vite/Tailwind SPA are
> both covered by tests: JWT auth/RBAC, event CRUD/search, atomic booking, add-seats, my-bookings,
> owner-only cancellation, responsive attendee pages, and the admin workspace.

---

## Overview

Eventide lets attendees browse upcoming events, search and filter by name, venue, category, date,
and price, book general-admission tickets, and cancel before the event starts. Administrators can
create, update, and delete events, and increase available seat inventory.

- **Backend:** Python, FastAPI, file-based SQLite, JWT authentication, pytest + httpx
- **Frontend:** React, Vite, Tailwind CSS, Vitest
- **Process:** strict TDD, small reviewable slices, AI co-authorship disclosed on every commit

The full architecture, schema, endpoint contracts, edge cases, and tradeoffs live in
[`SPEC.md`](./SPEC.md).

---

## Default admin (auto-seeded)

To make reviewer testing easy, the backend **automatically seeds a default admin user every time it
starts**. The seed is idempotent: it creates the account if missing, promotes the configured email
if it already exists, and never duplicates or resets an existing password.

| Field | Default value |
|---|---|
| Email | `admin@eventide.dev` |
| Password | `AdminPass123!` |
| Role | `admin` |

Override these with environment variables before starting the backend:

```bash
export ADMIN_EMAIL="admin@example.com"
export ADMIN_PASSWORD="change-me-please"
export ADMIN_NAME="Eventide Admin"
```

The same values can be used by the optional seed CLI:

```bash
cd backend
python -m app.seed
```

> **Security note:** these defaults exist for local assessment/demo use only. Set a strong
> `ADMIN_PASSWORD` and `JWT_SECRET` in any deployed environment.

Regular users create their own accounts through `POST /api/auth/register`; public registration
always assigns the `user` role and can never self-assign admin.

---

## Repository layout

```text
event-ticket-booking/
├── SPEC.md
├── README.md
├── .gitignore
├── prompts/                 # Raw, unedited AI chat exports
├── docs/screenshots/        # Final application screenshots
├── tmp/                     # Local scratch space (git-ignored)
├── backend/
└── frontend/
```

---

## Setup

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

The SQLite file is created automatically at `backend/data/app.db` on startup. Override it with
`DATABASE_PATH` if needed. The default admin documented above is seeded during startup.

Useful environment variables:

| Variable | Default |
|---|---|
| `DATABASE_PATH` | `backend/data/app.db` |
| `JWT_SECRET` | Local development fallback |
| `JWT_EXPIRE_MINUTES` | `60` |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` |
| `ADMIN_EMAIL` | `admin@eventide.dev` |
| `ADMIN_PASSWORD` | `AdminPass123!` |
| `ADMIN_NAME` | `Eventide Admin` |

API documentation is available at `http://localhost:8000/docs`.

### Frontend

```bash
cd frontend
npm install
npm run dev          # http://localhost:5173, proxies /api to :8000
npm run build        # production bundle
npm test -- --run    # Vitest + Testing Library
```

The SPA persists the JWT in `localStorage`, restores the session through `GET /api/auth/me`, and
clears it automatically on any `401`. The login screen includes a **Use demo admin** button that
fills the seeded credentials above so reviewers can reach the admin workspace in one click.

---

## Development helpers

```bash
./run.sh --test   # backend pytest + frontend Vitest (when the frontend exists)
./run.sh --dev    # FastAPI on :8000 + Vite on :5173
```

Commit through the helper to enforce the test gate and AI co-author trailer:

```bash
scripts/ai-commit.sh "test: add failing auth tests" --red
scripts/ai-commit.sh "feat: implement auth endpoints" "JWT registration, login, and role guards."
```

`--red` is only for an intentional failing TDD RED commit; all other commits run
`./run.sh --test` first and abort if anything is red.

---

## Testing

```bash
# Everything
./run.sh --test

# Backend only
cd backend
source .venv/bin/activate
pytest

# Frontend only
cd frontend
npm test -- --run
```

### Test report

| Slice | Suite | Result |
|---|---|---|
| Slice 1 — setup, DB, health, admin seed | `pytest` — 11 tests | **11 passed** |
| Slice 2 — registration, login, JWT, RBAC | `pytest` — 34 tests total | **34 passed** |
| Slice 3 — event CRUD + search/filter | `pytest` — 75 tests total | **75 passed** |
| Slice 4 — atomic booking + add-seats | `pytest` — 101 tests total | **101 passed** |
| Slice 5 — my bookings + cancellation | `pytest` — 114 tests total | **114 passed** |
| Slice 6 — React/Vite/Tailwind SPA | `vitest` — 42 tests | **42 passed** |

Backend statement coverage at the end of Slice 5: **96%** (`pytest --cov=app`). The frontend
production build (`npm run build`) also passes. Run `./run.sh --test` to execute both suites.

---

## Screenshots

Captured from the running app with seeded demo data. The SPA was verified at 375 px (phone),
768 px (tablet), and 1280 px (desktop).

### Attendee experience

| Login | Events dashboard |
|---|---|
| ![Login screen](./docs/screenshots/01-login.png) | ![Events dashboard](./docs/screenshots/02-events-dashboard.png) |

| Booking modal (mobile) | My bookings |
|---|---|
| ![Booking modal on a phone](./docs/screenshots/03-booking-modal-mobile.png) | ![My bookings and cancellation](./docs/screenshots/06-my-bookings.png) |

| Events (phone) | Events (tablet) |
|---|---|
| ![Events on a phone](./docs/screenshots/04-events-mobile.png) | ![Events on a tablet](./docs/screenshots/08-events-tablet.png) |

### Admin workspace

| Event management | Route guard for attendees |
|---|---|
| ![Admin event management](./docs/screenshots/05-admin-panel.png) | ![Admin access denied for regular users](./docs/screenshots/07-admin-forbidden.png) |

---

## My AI Usage

### Tools used

- **OpenCode** (AI coding agent) — used throughout the assessment.

### How AI was used

- Extracted and organized the requirements from the assessment PDF.
- Produced the first draft of `SPEC.md`: architecture, schema, API contracts, edge cases, test
  strategy, atomic inventory design, and tradeoffs.
- Helped write failing tests first, then the smallest implementation that passes, for each backend
  and frontend slice.
- Assisted with debugging, refactoring, and documentation review.

All AI-assisted commits include the required co-author trailer. Raw, unedited session exports are
stored in [`prompts/`](./prompts/) as required by the assessment. AI output is reviewed, tested,
and adjusted manually; the design decisions and verification remain my responsibility.

### Reflection

_(To be completed at the end of the assessment: what worked well, where AI needed correction, and
how the tool affected speed and code quality.)_

---

## License

This project is submitted as an assessment deliverable. All rights reserved by the author.
