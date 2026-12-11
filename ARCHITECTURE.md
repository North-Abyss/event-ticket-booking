# Eventide — Architecture, Environment, and Build Workflow

This document records the machine, toolchain, architecture, and development process behind Eventide.
The API contract and edge-case matrix are in [`SPEC.md`](./SPEC.md); the decision rationale is in
[`DECISIONS.md`](./DECISIONS.md); setup commands are in [`README.md`](./README.md).

---

## 1. Workstation

Sanitized `fastfetch` output from the machine used for the assessment. Local IP addresses, uptime,
package counts, and other session-specific noise are omitted.

```text
OS:          Ubuntu 26.04.1 LTS (Resolute Raccoon) x86_64
Host:        Lenovo ThinkPad T580 (20LAS3L500)
Kernel:      Linux 7.0.0-48-generic
CPU:         Intel Core i7-8650U (8 threads) @ 4.20 GHz
GPU:         Intel UHD Graphics 620 (integrated)
Memory:      14.84 GiB
Disk:        ext4 root; project volume mounted at /mnt/sda5
Display:     1920x1080, 15", 60 Hz (built-in)
Desktop:     GNOME 50.1 / Mutter (Wayland)
Terminal:    Zed editor terminal / OpenCode PTY
Shell:       bash 5.3.9
Locale:      en_US.UTF-8
```

---

## 2. Toolchain

| Tool | Version used | Role |
|---|---|---|
| Ubuntu | 26.04.1 LTS | Host OS |
| Python | 3.14.4 | Backend runtime |
| FastAPI | 0.166.0 | HTTP API and dependency injection |
| Uvicorn | 0.56.0 | ASGI server |
| Starlette | 1.10.0 | FastAPI foundation |
| Pydantic | 2.14.4 | Request/response validation |
| PyJWT | 2.15.1 | HS256 access tokens |
| SQLite | 3.46.1 (Python `sqlite3`) | File-backed persistence |
| pytest | 9.2.0 | Backend test runner |
| pytest-cov | 7.1.0 | Statement coverage |
| httpx | 0.29.0 | FastAPI `TestClient` transport |
| Node.js | 22.18.0 | Frontend toolchain |
| npm | 10.9.3 | Dependency management |
| React | 18.3.1 | SPA UI |
| React Router | 7.18.7 | Client-side routing |
| Vite | 7.3.8 | Dev server, proxy, production build |
| Vitest | 4.1.12 | Frontend test runner |
| Testing Library | 16.3.0 / 14.6.1 | Component and user-event tests |
| Tailwind CSS | 3.4.19 | Styling |
| Lucide React | 0.468.0 | Icons |
| Zed | editor | Primary editor and terminal front end |
| OpenCode | coding agent | Implementation, test, and review partner |
| Gemini High | prompt/review model | Prompt drafting and design review |

The OpenCode session itself began on `opencode/deepseek-v4.1-flash-free` and was switched to
`opencode/big-pickle`; the initial model and the switch are both recorded in the raw export under
[`prompts/`](./prompts/).

---

## 3. System architecture

```text
┌──────────────────────────────┐        HTTPS / JSON        ┌──────────────────────────────┐
│ React + Vite + Tailwind SPA  │  ───────────────────────▶  │ FastAPI                      │
│                              │   Authorization: Bearer    │                              │
│ React Router + AuthContext   │  ◀───────────────────────  │ Routers → Services → SQLite  │
│ fetch client (JWT header)    │        DTOs / errors       │                              │
└──────────────────────────────┘                            └──────────────┬───────────────┘
                                                                           │ sqlite3
                                                                           ▼
                                                                 backend/data/app.db
                                                                 (WAL, FK on, file-based)
```

### Backend layers

| Layer | Location | Responsibility |
|---|---|---|
| HTTP routers | `backend/app/routers/` | Parse HTTP, enforce auth dependencies, map service exceptions to status codes |
| Security | `backend/app/security.py` | PBKDF2-HMAC-SHA256 hashing and JWT encode/decode |
| Auth dependencies | `backend/app/auth.py` | Bearer-token verification, database-backed user reload, admin guard |
| Services | `backend/app/services/` | Users, events, search, booking, cancellation, and add-seats rules |
| Database | `backend/app/database.py` | Connection lifecycle, pragmas, `BEGIN IMMEDIATE` transaction helper |
| Schemas | `backend/app/schemas.py` | Pydantic validation and response shapes |
| Models / money / time | `backend/app/models.py`, `money.py`, `utils.py` | DDL, integer cents, UTC normalization |

The routers stay thin. Business rules live in services so the concurrency-critical booking logic can
be tested without HTTP, and there is one place where each rule is enforced.

### Frontend structure

| Area | Location | Responsibility |
|---|---|---|
| API client | `frontend/src/api/client.js` | Base URL, Bearer header, JSON serialization, error normalization, `401` event |
| Auth context | `frontend/src/context/AuthContext.jsx` | Token persistence, session restore through `/api/auth/me`, logout on `401` |
| Route guards | `frontend/src/components/ProtectedRoute.jsx`, `AdminRoute.jsx` | Attendee/admin route protection |
| Pages | `frontend/src/pages/` | Login, register, events dashboard, my bookings, admin panel |
| Components | `frontend/src/components/` | Event cards, filters, booking modal, shell, loading states |
| Formatting | `frontend/src/lib/format.js` | Locale dates, prices, cancellation eligibility |

### Data model

- `users`: unique case-insensitive email, PBKDF2 password hash, full name, `user`/`admin` role,
  creation timestamp.
- `events`: unique case-insensitive event code, name, venue, category, UTC start time, integer-cent
  price, total seats, available seats, creation/update timestamps.
- `bookings`: user and event foreign keys, ticket count, unit-price snapshot, total price, status
  (`confirmed`/`cancelled`), booking and cancellation timestamps.

Money is stored as integer cents. Times are stored as normalized UTC ISO-8601 strings. Emails and
event codes use `COLLATE NOCASE` unique indexes.

### Concurrency and consistency

Booking and cancellation use a single `BEGIN IMMEDIATE` transaction:

- Inventory is decremented with a conditional update:
  `UPDATE events SET seats_available = seats_available - ? WHERE id = ? AND seats_available >= ?`.
- A `rowcount != 1` check is a defence-in-depth guard after the pre-checks.
- Cancellation flips `status = 'cancelled'` only when the booking is still `confirmed`, then restores
  seats exactly once.
- SQLite runs with `foreign_keys = ON`, WAL journaling, `synchronous = NORMAL`, and a 5-second busy
  timeout.

See [`DECISIONS.md`](./DECISIONS.md) for the tradeoffs and the concurrency test strategy.

### API surface

| Method | Path | Access | Purpose |
|---|---|---|---|
| `GET` | `/api/health` | Public | Service and database health |
| `GET` | `/health` | Public | Probe-friendly alias for `/api/health` |
| `POST` | `/api/auth/register` | Public | Create a regular user and return a token |
| `POST` | `/api/auth/login` | Public | Authenticate and return a token |
| `GET` | `/api/auth/me` | Authenticated | Current database-backed profile |
| `GET` | `/api/events` | Authenticated | Upcoming events; admins may include past |
| `GET` | `/api/events/search` | Authenticated | Name, venue, category, date, and price filters |
| `POST` | `/api/events` | Admin | Create an event |
| `PUT` | `/api/events/{id}` | Admin | Update supplied event fields |
| `DELETE` | `/api/events/{id}` | Admin | Delete only when no booking history exists |
| `POST` | `/api/events/{id}/book` | Authenticated | Atomically book seats |
| `POST` | `/api/events/{id}/add-seats` | Admin | Increase inventory |
| `GET` | `/api/bookings/me` | Authenticated | The caller's booking history |
| `POST` | `/api/bookings/{id}/cancel` | Authenticated owner | Cancel a confirmed future booking |

---

## 4. What we built and how we built it

### Phase 0 — requirements and spec

1. Read the assessment PDF with `pdftotext`.
2. Wrote `SPEC.md` before production code: scope, architecture, schema, API contracts, auth/RBAC,
   edge cases, atomic seat updates, frontend plan, test strategy, and tradeoffs.
3. Waited for approval before implementing.

### Phase 1 — strict TDD slices

Each slice followed a RED → GREEN → REFACTOR loop, with commits made through
`scripts/ai-commit.sh`:

| Slice | RED | GREEN | Result |
|---|---|---|---|
| 1 | Failing setup/health/admin-seed tests | FastAPI app, file SQLite, config, health, seed | 11 passed |
| 2 | Failing register/login/JWT/RBAC tests | Auth routes, security primitives, user service | 34 passed |
| 3 | Failing event CRUD/search tests | Event service, validation, filters, admin guards | 75 passed |
| 4 | Failing booking/add-seats/concurrency tests | Atomic booking, conditional update, add-seats | 101 passed |
| 5 | Failing my-bookings/cancellation tests | Owner-only list and exactly-once cancellation | 114 passed |
| 6 | Failing frontend auth/booking/admin tests | React SPA, API client, route guards, responsive UI | 42 passed |
| Hardening | Failing global focus-style test | Outline-based focus indicator | 43 passed |
| Hardening | Failing top-level `/health` probe test | `GET /health` alias, excluded from OpenAPI | 115 passed |

The `test:` commit was intentionally allowed to fail (`--red`); every other commit ran the full
suite first and aborted on failure.

### Phase 2 — refactor and harden

- Extracted cryptography into `backend/app/security.py` and account rules into
  `backend/app/services/users.py`, leaving `routers/auth.py` as HTTP translation only.
- Added threaded concurrency tests for the last-seat race and double-cancel race.
- Added environment examples and documented the development proxy, `VITE_API_URL`, and
  `CORS_ORIGINS`.
- Fixed the AI co-author trailer: the original address resolved to an unrelated GitHub user, so the
  trailer is now `Co-authored-by: OpenCode <noreply@opencode.ai>`.

### Phase 3 — verification

- Backend: **115 passed, 96% statement coverage** (`pytest --cov=app --cov-report=term-missing`).
- Frontend: **43 passed** across 11 Vitest files.
- Fixed keyboard focus visibility on primary buttons by switching the global focus ring to an
  outline, which component box shadows cannot override.
- Production build: `vite build` succeeds.
- Responsive UI checked at 412 px, 820 px, and 1920 px; screenshots are in
  [`docs/screenshots/`](./docs/screenshots/).

The exact command output is embedded in the [README test report](./README.md#test-report).

### AI-assisted workflow

- **Zed** was the editor and terminal front end.
- **OpenCode** implemented and reviewed the code in small, test-gated commits.
- **Gemini High** was used for prompt drafting and design review.
- Every AI-assisted commit carries the co-author trailer, and the raw session is exported in
  [`prompts/`](./prompts/) without summarization. Only local paths, the author email, and binary
  payloads are redacted.

The detailed, first-person account of what worked, what needed correction, and how the AI affected
speed and quality is in the [README's “My AI Usage” section](./README.md#my-ai-usage).

---

## 5. Reproduce

```bash
# Backend
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Frontend
cd frontend
npm install
npm run dev        # http://localhost:5173

# Tests and build
./run.sh --test
cd frontend && npm run build
```

Seeded admin: `admin@eventide.dev` / `AdminPass123!`. Change these and `JWT_SECRET` for any shared
deployment.
