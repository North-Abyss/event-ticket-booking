# Eventide — Event Ticket Booking System

[![TDD CI](https://github.com/North-Abyss/event-ticket-booking/actions/workflows/ci.yml/badge.svg)](https://github.com/North-Abyss/event-ticket-booking/actions/workflows/ci.yml)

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
[`SPEC.md`](./SPEC.md). For the machine, toolchain, architecture diagram, and build workflow, see
[`ARCHITECTURE.md`](./ARCHITECTURE.md). For the condensed interview cheat-sheet — why each major
choice was made and what was deliberately left out — see [`DECISIONS.md`](./DECISIONS.md).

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
├── ARCHITECTURE.md          # Workstation, toolchain, architecture, build workflow
├── DECISIONS.md             # Tradeoffs and interview cheat-sheet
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

Copy [`backend/.env.example`](./backend/.env.example) to `backend/.env` only if you need to
override the defaults, then load it explicitly:

```bash
uvicorn app.main:app --reload --port 8000 --env-file .env
```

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

API documentation is available at `http://localhost:8000/docs`. Health checks are available at
`GET /api/health` and at the probe-friendly alias `GET /health`.

### Frontend

```bash
cd frontend
npm install
npm run dev          # http://localhost:5173, proxies /api to :8000
npm run build        # production bundle
npm test -- --run    # Vitest + Testing Library
```

Copy [`frontend/.env.example`](./frontend/.env.example) to `.env` only when you need to override the
API origin. In development, leave `VITE_API_URL` empty so Vite proxies `/api` to
`http://127.0.0.1:8000`. For a deployed build, set it to the backend **origin** (no trailing slash,
no `/api` suffix) and add the SPA origin to the backend's `CORS_ORIGINS`:

```bash
VITE_API_URL=https://eventide-api.example.com npm run build
CORS_ORIGINS=https://eventide.example.com uvicorn app.main:app --host 0.0.0.0 --port 8000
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

The **TDD CI** workflow (`.github/workflows/ci.yml`) runs the same gates on every push and pull
request: `pytest` for the backend and `npm test -- --run` for the frontend, followed by a FastAPI
import check and `npm run build`. The badge above goes red if any test or build step fails.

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
| Health alias hardening | `pytest` — `/health` regression | **1 passed** |
| Slice 6 — React/Vite/Tailwind SPA | `vitest` — 42 tests | **42 passed** |
| Focus visibility hardening | `vitest` — global focus outline | **1 passed** |

Final verification on the finished tree:

```bash
cd backend && .venv/bin/pytest --cov=app --cov-report=term-missing
cd frontend && npm test -- --run && npm run build
```

**Backend — 115 passed, 96% statement coverage**

```text
Name                       Stmts   Miss  Cover   Missing
--------------------------------------------------------
app/__init__.py                0      0   100%
app/auth.py                   31      0   100%
app/config.py                 21      0   100%
app/database.py               38      0   100%
app/main.py                   40      0   100%
app/models.py                  5      0   100%
app/money.py                   9      1    89%   15
app/routers/__init__.py        0      0   100%
app/routers/auth.py           30      0   100%
app/routers/bookings.py       22      1    95%   25
app/routers/events.py         66      2    97%   45, 55
app/schemas.py               139      3    98%   35, 44, 135
app/security.py               40      3    92%   51, 57-58
app/seed.py                   26      7    73%   19, 47-51, 55
app/services/__init__.py       0      0   100%
app/services/bookings.py      71      0   100%
app/services/events.py        72      7    90%   51-58, 121, 168
app/services/search.py        45      0   100%
app/services/users.py         33      0   100%
app/utils.py                  10      1    90%   15
--------------------------------------------------------
TOTAL                        698     25    96%
================== 115 passed, 1 warning in 118.51s (0:01:58) ==================
```

The 115th backend test is `test_health_alias_returns_ok`; it covers the top-level `/health` probe
path in addition to the original `/api/health` contract.

**Frontend — 43 passed**

```text
 Test Files  11 passed (11)
      Tests  43 passed (43)
   Start at  21:14:42
   Duration  18.94s (transform 1.32s, setup 16.98s, collect 8.22s, tests 7.92s, environment 61.98s, prepare 11.40s)
```

The 43rd frontend test, `src/index.test.js`, guards the global outline-based focus indicator.
Primary buttons previously lost their focus ring because their `shadow-glow` box shadow replaced it.

**Production build**

```text
> eventide-frontend@0.1.0 build
> vite build

vite v7.3.8 building client environment for production...
transforming...
✓ 1605 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                   0.61 kB │ gzip:  0.37 kB
dist/assets/index-BQGxgW84.css   23.77 kB │ gzip:  5.14 kB
dist/assets/index-BU0GpfFO.js   230.91 kB │ gzip: 72.71 kB
✓ built in 12.21s
```

`./run.sh --test` runs both suites and exits non-zero on any failure. The current backend run emits
one Starlette deprecation warning about its `httpx` test client; the frontend suite is warning-free.

---

## Screenshots

Captured from the running app with seeded demo data. The SPA was checked at 412 px (phone),
820 px (tablet), and 1920 px (desktop).

### Attendee experience

| Login | Events dashboard |
|---|---|
| ![Login screen](./docs/screenshots/01-login.png) | ![Events dashboard](./docs/screenshots/02-events-dashboard.png) |

| Booking modal (phone) | My bookings |
|---|---|
| ![Booking modal on a phone](./docs/screenshots/03-booking-modal-mobile.png) | ![My bookings and cancellation](./docs/screenshots/06-my-bookings.png) |

| Events (phone) | Events (tablet) |
|---|---|
| ![Events on a phone](./docs/screenshots/04-events-mobile.png) | ![Events on a tablet](./docs/screenshots/08-events-tablet.png) |

| My bookings (phone) | Events cards (keyboard focus) |
|---|---|
| ![My bookings on a phone](./docs/screenshots/09-my-bookings-mobile.png) | ![Events cards with keyboard focus](./docs/screenshots/10-events-focus.png) |

### Admin workspace

| Event management | Route guard for attendees |
|---|---|
| ![Admin event management](./docs/screenshots/05-admin-panel.png) | ![Admin access denied for regular users](./docs/screenshots/07-admin-forbidden.png) |

---

## My AI Usage

### Tools used

- **Zed** as the editor and terminal front end.
- **OpenCode** as the AI coding agent. The session started on
  `opencode/deepseek-v4.1-flash-free` and was switched to `opencode/big-pickle`; the raw export
  records the initial model and the switch.
- **Gemini High** for prompt drafting and design review.
- **pytest + httpx** for the backend TDD loop, **Vitest + React Testing Library** for the frontend,
  and **Vite** for the production build.
- `pdftotext` to read the assessment PDF. The two pasted screenshot images were not readable by the
  model, so the PDF text was used as the source of truth instead of guessing at image content.

### How AI was used

- **Requirements and design:** extracted the assessment requirements with `pdftotext`, then drafted
  `SPEC.md`: architecture, SQLite schema, API contracts, edge-case matrix, concurrency design,
  frontend plan, and tradeoffs.
- **Strict TDD:** for each slice, wrote a failing test commit first (`test:`), then the smallest
  implementation that made it pass (`feat:`), then a cleanup commit where it was worthwhile
  (`refactor:`). This covered JWT auth/RBAC, event CRUD/search, atomic booking, add-seats,
  my-bookings/cancellation, and the React SPA.
- **Concurrency work:** designed the `BEGIN IMMEDIATE` transaction and conditional inventory
  update, then added threaded tests for the last-seat race and double-cancel race.
- **Frontend:** scaffolded the Vite/Tailwind app, built the fetch wrapper and auth context, and
  implemented the event dashboard, booking modal, my-bookings cancellation, admin CRUD/add-seats,
  and responsive layout.
- **Debugging and review:** used AI to diagnose failing tests, review the OpenAPI/response shapes,
  and find small refactors. The final auth cleanup moved cryptography into `security.py` and account
  rules into `services/users.py` so the routers stay thin.
- **Documentation:** drafted the README test report, setup/runbook, screenshot references, this AI
  usage section, `DECISIONS.md`, and `ARCHITECTURE.md`.

### What I verified myself

- Reviewed the full backend and frontend test output and the production build from this exact tree;
  the exact commands and results are embedded in the test report above.
- Reviewed every AI-generated diff before committing, especially the transaction boundaries,
  authorization checks, and validation rules.
- Checked the running app at 412 px, 820 px, and 1920 px, including login/register, the seeded demo
  admin, event search/filter, booking, my-bookings cancellation, and admin create/edit/delete/
  add-seats. The screenshots in this README are from that pass.
- Checked the environment story end to end: Vite's `/api` proxy in development, `VITE_API_URL` for a
  deployed build, and `CORS_ORIGINS` on the backend.
- Confirmed the seeded admin credentials and the production build command work from a clean shell.

### Where AI needed correction

- **Co-author attribution:** the first trailer used `AI@users.noreply.github.com`. GitHub resolves
  that address to the unrelated user `ai` (Andrey Sitnik), so every commit falsely credited a real
  person. I changed the trailer to `noreply@opencode.ai`, documented why in `SPEC.md`, rewrote the
  commit messages (file trees unchanged), and force-pushed the corrected history. This was a useful
  reminder that a plausible-looking identifier can have a real-world side effect.
- **Scope control:** AI sometimes proposed broad refactors or extra abstractions. I kept the changes
  small and test-driven rather than accepting every suggestion.
- **Warnings, not silence:** the frontend dependency refresh removed the previous React Router and
  `act(...)` test warnings. The current backend suite still reports a Starlette `httpx` deprecation
  warning, which I leave visible rather than hiding.
- **Unreadable images:** the pasted screenshots could not be read by the model. I used the PDF text
  and the running app instead of inventing requirements from the images.
- **Verification:** several early test failures were caused by response-shape or transaction-order
  assumptions. The failing tests caught them before the code was committed.

### Reflection

AI was most useful as a fast pair: it produced a coherent first draft of the schema, tests, and
frontend structure, and it handled repetitive wiring quickly. The TDD constraint was the main reason
the result stayed honest — each step had a failing test, so a plausible but wrong implementation was
caught immediately.

The main limitation is that AI is confidently fluent even when it is wrong. It can over-engineer,
miss a real-world side effect (as with the co-author email), or write a test that asserts the
implementation rather than the requirement. I had to read the diffs, run the app, and make the final
calls on scope, security, and tradeoffs. The design decisions and verification remain my
responsibility.

All AI-assisted commits include the co-author trailer. Raw, unedited session exports are stored in
[`prompts/`](./prompts/) as required by the assessment, in both JSONL
([raw record](./prompts/2026-12-10-incubyte-event-booking-spec.jsonl)) and readable Markdown
([transcript](./prompts/2026-12-10-incubyte-event-booking-spec.md)). Credentials, personal
information, and local absolute paths may be redacted there, but the conversation content is not
summarized.

---

## License

This project is submitted as an assessment deliverable. All rights reserved by the author.
