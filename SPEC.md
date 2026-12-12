# SPEC — Incubyte TDD Kata: Full-Stack Event Ticket Booking System

> Status: **Implemented and verified**. This document is the authoritative contract for the final tree.
>
> Project name: **Eventide** — an event discovery and ticket-booking SPA.

---

## 1. Goal and success criteria

Build a full-stack, test-driven event ticket booking system that satisfies every requirement in the
Incubyte TDD Kata brief:

- A REST API built with **Python + FastAPI**.
- A **file-based SQLite** database (never `:memory:`), including in the test suite.
- **JWT authentication** with **User** and **Admin** roles.
- Event CRUD, search/filter, booking, add-seats, "my bookings", and cancellation.
- Correct transactional behavior for seat inventory, including concurrent booking attempts.
- A responsive **React + Vite + Tailwind CSS** SPA with **Vitest** tests.
- A commit history that visibly follows **Red → Green → Refactor**, with the mandatory AI
  co-author trailer on every commit.
- A comprehensive README, raw AI chat exports in `prompts/`, screenshots, and a test report.

Definition of done:

1. `pytest` passes from `backend/`.
2. `npm test -- --run` and `npm run build` pass from `frontend/`.
3. Manual end-to-end flow works: register/login → browse/search → book → view bookings → cancel.
4. Admin can log in, create/update/delete events, and add seats.
5. No known race condition allows overbooking or double-restoration of seats.
6. README contains setup instructions, screenshots, test report, and **My AI Usage**.

---

## 2. Scope

### In scope

- Required auth, event, search, booking, add-seats, and cancellation endpoints.
- Two roles: `user` and `admin`; role enforcement on the server (never only in the UI).
- File-backed SQLite schema, migrations/initialization at startup, and seed CLI.
- Backend tests with pytest + httpx against the real ASGI app and a real temporary SQLite file.
- Frontend SPA: Login, Register, Events dashboard, Search/Filters, Booking modal, My Bookings,
  Admin event management, responsive layout.
- Frontend component/behavior tests with Vitest + Testing Library.
- Documentation, screenshots, raw AI prompts, `.gitignore`, and README.

### Out of scope (deliberate, to keep the kata focused)

- Payment processing or payment provider integration.
- Email verification, password reset, refresh tokens, OAuth/social login.
- Seat-level selection (general admission only; bookings decrement a counter).
- Multi-currency, taxes, fees, refunds, or partial cancellation.
- Pagination beyond a safe server-side cap (the dataset is expected to be small).
- Soft-deleted events, audit-log UI, or real-time seat updates via WebSockets.
- A production database server (the brief explicitly allows SQLite; SQLite is file-based here).

---

## 3. Architecture

```
┌──────────────────────────────┐         HTTPS/JSON          ┌──────────────────────────────┐
│ React + Vite + Tailwind SPA  │  ───────────────────────▶   │ FastAPI (sync SQLite access) │
│                              │   Authorization: Bearer     │                              │
│ AuthContext + React Router   │   <───────────────────────  │ Routers → Services → SQLite  │
│ fetch client (JWT header)    │         DTO / errors        │                              │
└──────────────────────────────┘                             └──────────────┬───────────────┘
                                                                            │ sqlite3
                                                                            ▼
                                                                  backend/data/app.db
                                                                  (WAL, FK on, file-based)
```

Layered backend:

- **Routers** (`app/routers/`): HTTP concerns, auth dependencies, status codes, request/response
  schemas. No business logic.
- **Services** (`app/services/`): users, events, search, booking, cancellation, add-seats, and their
  transaction boundaries. Reusable by tests without HTTP when useful.
- **Models/database** (`app/models.py`, `app/database.py`): schema DDL, row mapping, per-request
  connection, transaction helper, SQLite pragmas.
- **Security** (`app/security.py`): password hashing and JWT creation/decoding primitives.
- **Auth** (`app/auth.py`): Bearer-token verification, database-backed user reload,
  `get_current_user`, and `require_admin`.
- **Schemas** (`app/schemas.py`): Pydantic request/response models and field validation.

Design principles used:

- Routers stay thin; business rules are independently testable in services.
- SQLite access is isolated behind `database.py`; no SQL is scattered through routers.
- Money is integer cents internally; time is normalized UTC internally.
- Authorization is re-checked against the database for every protected request (role changes and
  deleted users take effect immediately).
- Errors are explicit and stable enough for the SPA and tests to assert on.

---

## 4. Repository layout

```text
event-ticket-booking/
├── SPEC.md
├── ARCHITECTURE.md                  # Workstation, toolchain, architecture, build workflow
├── DECISIONS.md                     # Tradeoffs and interview cheat-sheet
├── README.md
├── run.sh                           # --test / --dev helper
├── .gitignore
├── scripts/ai-commit.sh             # Test-gated commit helper with AI trailer
├── prompts/                         # Raw, unedited AI chat exports
├── docs/screenshots/                # Final UI screenshots
├── backend/
│   ├── requirements.txt
│   ├── pytest.ini
│   ├── .env.example
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                  # FastAPI factory, lifespan, CORS, routers
│   │   ├── config.py                # Env-based settings (DB path, JWT, CORS, admin seed)
│   │   ├── database.py              # Connection factory + atomic transaction helper
│   │   ├── models.py                # DDL, init_db, row helpers
│   │   ├── schemas.py               # Pydantic request/response models
│   │   ├── security.py              # PBKDF2 hashing + JWT primitives
│   │   ├── auth.py                  # Bearer dependency + role guard
│   │   ├── seed.py                  # `python -m app.seed` admin seed
│   │   ├── money.py                 # Integer-cent conversion
│   │   ├── utils.py                 # UTC timestamp helpers
│   │   ├── routers/
│   │   │   ├── __init__.py
│   │   │   ├── auth.py
│   │   │   ├── events.py
│   │   │   └── bookings.py
│   │   └── services/
│   │       ├── __init__.py
│   │       ├── users.py             # Register + credentials
│   │       ├── events.py            # CRUD
│   │       ├── search.py            # Search/filter
│   │       └── bookings.py          # Book, cancel, add seats
│   └── tests/
│       ├── conftest.py
│       ├── test_health.py
│       ├── test_auth.py
│       ├── test_events.py
│       ├── test_search.py
│       ├── test_booking.py
│       ├── test_add_seats.py
│       ├── test_cancel.py
│       └── test_atomicity.py
└── frontend/
    ├── package.json
    ├── vite.config.js               # Dev proxy + Vitest config
    ├── tailwind.config.js
    ├── postcss.config.js
    ├── index.html
    ├── .env.example
    └── src/
        ├── main.jsx
        ├── App.jsx
        ├── index.css
        ├── api/client.js
        ├── context/AuthContext.jsx
        ├── lib/format.js
        ├── pages/
        │   ├── Login.jsx
        │   ├── Register.jsx
        │   ├── EventsDashboard.jsx
        │   ├── MyBookings.jsx
        │   └── AdminPanel.jsx
        ├── components/
        │   ├── AppShell.jsx
        │   ├── AdminRoute.jsx
        │   ├── ProtectedRoute.jsx
        │   ├── EventCard.jsx
        │   ├── BookModal.jsx
        │   ├── SearchFilters.jsx
        │   ├── Modal.jsx
        │   └── LoadingScreen.jsx
        └── test/setup.js

Tests are colocated with the frontend source (`*.test.jsx`, `client.test.js`).
```

`backend/data/` and the SQLite file are git-ignored. `frontend/node_modules/`, `dist/`, coverage
output, and local env files are git-ignored.

---

## 5. Configuration

Environment variables (read once in `app/config.py`; tests override via fixtures):

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_PATH` | `backend/data/app.db` (resolved from backend cwd) | File-based SQLite DB |
| `JWT_SECRET` | Dev-only fallback secret | HS256 signing key; README warns to change |
| `JWT_EXPIRE_MINUTES` | `60` | Access-token lifetime |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated allowed SPA origins |
| `ADMIN_EMAIL` | `admin@eventide.dev` | Seed admin email |
| `ADMIN_PASSWORD` | `AdminPass123!` (dev/demo only) | Seed admin password |
| `ADMIN_NAME` | `Eventide Admin` | Seed admin display name |

`JWT_ALGORITHM` is deliberately fixed to `HS256` in `app/config.py` rather than read from the
environment, so a misconfiguration cannot downgrade token verification.

Vite reads `VITE_API_URL` (empty by default). In development, Vite proxies `/api` to
`http://127.0.0.1:8000`; direct CORS is also configured.

Security notes:

- Production deployments must provide a strong `JWT_SECRET`; the fallback is for local assessment
  runs only.
- Passwords are hashed with **PBKDF2-HMAC-SHA256** (600,000 iterations, random 16-byte salt,
  `hmac.compare_digest` verification). This uses the standard library, avoids native build
  friction, and never stores plaintext.
- JWTs are short-lived access tokens only. Logout clears the client token. No refresh token is in
  scope.
- Admin accounts are created only by the seed CLI; public registration always creates `user`.
- Login errors are intentionally generic ("Invalid email or password") to avoid account
  enumeration.

---

## 6. Database design

SQLite is configured with:

```sql
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;
PRAGMA busy_timeout = 5000;
```

### 6.1 Tables

```sql
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    email         TEXT NOT NULL COLLATE NOCASE UNIQUE,
    password_hash TEXT NOT NULL,
    full_name     TEXT NOT NULL,
    role          TEXT NOT NULL DEFAULT 'user'
                  CHECK (role IN ('user', 'admin')),
    created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS events (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    event_code       TEXT NOT NULL COLLATE NOCASE UNIQUE,
    name             TEXT NOT NULL,
    venue            TEXT NOT NULL,
    category         TEXT NOT NULL,
    starts_at        TEXT NOT NULL,              -- normalized UTC ISO-8601
    price_cents      INTEGER NOT NULL CHECK (price_cents >= 0),
    seats_available  INTEGER NOT NULL CHECK (seats_available >= 0),
    created_at       TEXT NOT NULL,
    updated_at       TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS bookings (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id           INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    event_id          INTEGER NOT NULL REFERENCES events(id) ON DELETE RESTRICT,
    tickets           INTEGER NOT NULL CHECK (tickets >= 1),
    unit_price_cents  INTEGER NOT NULL CHECK (unit_price_cents >= 0),
    total_price_cents INTEGER NOT NULL CHECK (total_price_cents >= 0),
    status            TEXT NOT NULL DEFAULT 'confirmed'
                      CHECK (status IN ('confirmed', 'cancelled')),
    booked_at         TEXT NOT NULL,
    cancelled_at      TEXT,
    CHECK (total_price_cents = unit_price_cents * tickets)
);

CREATE INDEX IF NOT EXISTS idx_events_starts_at ON events(starts_at);
CREATE INDEX IF NOT EXISTS idx_events_category ON events(category);
CREATE INDEX IF NOT EXISTS idx_bookings_user ON bookings(user_id);
CREATE INDEX IF NOT EXISTS idx_bookings_event ON bookings(event_id);
CREATE UNIQUE INDEX IF NOT EXISTS uq_users_email_nocase ON users(email COLLATE NOCASE);
CREATE UNIQUE INDEX IF NOT EXISTS uq_events_code_nocase ON events(event_code COLLATE NOCASE);
```

Schema behavior:

- `users.email` and `events.event_code` are unique **case-insensitively**. Existing rows are
  normalized (trimmed; email lowercased; event code uppercased) before insert/update, and the DB
  constraint is the final race-safe guard.
- `bookings.unit_price_cents` freezes the event price at booking time. Later event price edits do
  not alter past booking totals.
- `events.seats_available` means **remaining seats**. `add-seats` increments it.
- Timestamps are stored as UTC ISO-8601 strings with a `Z` suffix, e.g.
  `2026-12-20T18:30:00Z`. All writes are normalized to the same format, making SQL comparisons and
  sorting lexicographically correct.
- Deleting an event with bookings is rejected (`409`) rather than cascading, so financial/history
  records are not silently destroyed. Admin must cancel bookings first if deletion is truly needed.
- No ORM: raw parameterized SQL via `sqlite3` gives precise control over `BEGIN IMMEDIATE` and
  conditional updates. Pydantic handles validation. Tradeoff: more explicit SQL and manual row
  mapping, but less hidden magic and better testability for the concurrency-critical paths.

### 6.2 API money/time representation

- API `price` is a JSON number with at most two decimal places; it is validated with `Decimal` and
  converted to `price_cents` using `ROUND_HALF_UP`. More than two decimal places is a `422`.
- Responses expose `price` as a number (e.g. `49.99`) and `price_cents` is not part of the public
  contract.
- API datetimes are ISO-8601. Incoming values **must include a timezone offset** (`Z` or `+05:30`),
  otherwise `422`. Responses are always UTC with `Z`.
- All comparisons use UTC "now". Tests freeze or offset times relative to the current moment; no
  test depends on a fixed calendar date.

---

## 7. Authentication and RBAC

### 7.1 Token contract

- JWT algorithm: HS256.
- Claims: `sub` (string user id), `role` (`user`/`admin`), `iat`, `exp`.
- Expiry: 60 minutes by default.
- Header: `Authorization: Bearer <token>`.

### 7.2 Registration

`POST /api/auth/register` is public.

Request:

```json
{ "email": "ada@example.com", "password": "S3curePass!", "full_name": "Ada Lovelace" }
```

- Email: valid email, trimmed/lowercased, max 254 chars.
- Password: 8–128 characters.
- Full name: 1–100 characters after trimming.
- New accounts always receive role `user`.
- Duplicate email → `409`.
- Success → `201` with token + user (auto-login).

### 7.3 Login

`POST /api/auth/login` is public. Body: `{ "email", "password" }`.
Success → `200` with token + user. Wrong email or password → `401` with a generic message.

### 7.4 Current user

`GET /api/auth/me` (authenticated) returns the current user. This supports SPA session restore and
makes authorization testable without decoding JWT client-side.

### 7.5 Guards

- `get_current_user`: requires a valid, unexpired Bearer token; loads the user by `sub`; rejects
  missing/invalid tokens with `401`.
- `require_admin`: calls `get_current_user`, then requires `role == "admin"`, else `403`.
- All `/api/events*` and `/api/bookings*` routes require authentication (the brief labels Events as
  protected).
- Event create/update/delete and add-seats additionally require admin.
- Booking create, my-bookings, and cancel require any authenticated user; ownership is enforced in
  the service/query layer.
- Role checks are server-side and are not inferred from client state.

### 7.6 Admin provisioning

`python -m app.seed`:

- Creates the configured admin if missing.
- Promotes the configured email to `admin` if it already exists.
- Optionally creates demo events when `SEED_DEMO_EVENTS=true`.
- Is idempotent and safe to run repeatedly.

---

## 8. API contract

Base path: `/api`. All request/response bodies are JSON. All protected routes require
`Authorization: Bearer <token>`.

### 8.1 Shared schemas

```json
User {
  "id": 1,
  "email": "ada@example.com",
  "full_name": "Ada Lovelace",
  "role": "user",
  "created_at": "2026-12-10T18:00:00Z"
}

Event {
  "id": 12,
  "event_code": "JAZZ-2026",
  "name": "Winter Jazz Night",
  "venue": "Blue Hall",
  "category": "concert",
  "starts_at": "2027-01-15T19:30:00Z",
  "price": 49.99,
  "seats_available": 100,
  "created_at": "2026-12-10T18:00:00Z",
  "updated_at": "2026-12-10T18:00:00Z"
}

Booking {
  "id": 7,
  "user_id": 1,
  "event_id": 12,
  "tickets": 2,
  "unit_price": 49.99,
  "total_price": 99.98,
  "status": "confirmed",
  "booked_at": "2026-12-11T09:15:00Z",
  "cancelled_at": null,
  "event": { ...Event }
}
```

Bookings include the embedded event so the SPA can render "My Bookings" without N+1 requests.
The embedded event reflects **current** event details; `unit_price`/`total_price` remain the
historical snapshot.

### 8.2 Error envelope

FastAPI's standard `{"detail": "..."}` shape is used consistently. Validation errors keep
FastAPI's `422` structure.

| Status | Meaning |
|---|---|
| `200` | Successful read/update |
| `201` | Resource created |
| `204` | Deleted, no body |
| `400` | Semantically invalid request that is not a validation/conflict (rare) |
| `401` | Missing/invalid token, bad login |
| `403` | Authenticated but not allowed (non-admin on admin route) |
| `404` | Resource not found or intentionally hidden from non-owner |
| `409` | Business conflict: duplicate code/email, sold out, past event, double cancel, event has bookings |
| `422` | Pydantic validation error |
| `503` | Health check cannot reach the database |

Message style examples:

- `"An event with this event code already exists"`
- `"Not enough seats available"` / `"Event is sold out"`
- `"This event has already started"`
- `"Booking is already cancelled"`
- `"Event has bookings and cannot be deleted"`

### 8.3 Health

#### `GET /api/health` (alias: `GET /health`) — public

Runs `SELECT 1` against the file DB.

- `200`: `{ "status": "ok", "database": "connected" }`
- `503`: `{ "status": "error", "database": "unavailable" }` if the DB cannot be reached.

The `/health` alias exists for deployment probes that expect the conventional top-level path. It is
excluded from the OpenAPI schema. This proves the service is using a real, reachable persistent DB
rather than an in-memory one.

### 8.4 Auth endpoints

| Method | Path | Access | Success | Notes |
|---|---|---|---|---|
| POST | `/api/auth/register` | Public | `201` | Duplicate email `409` |
| POST | `/api/auth/login` | Public | `200` | Bad credentials `401` |
| GET | `/api/auth/me` | User/Admin | `200` | Used for session restore |

Response shape for register/login:

```json
{
  "access_token": "<jwt>",
  "token_type": "bearer",
  "user": { ...User }
}
```

### 8.5 Event endpoints

#### `GET /api/events` — authenticated

Returns all events with `starts_at > now`, sorted by `starts_at ASC`, then `id ASC`.
Includes sold-out events (`seats_available = 0`) so the UI can show "Sold out".

Optional admin-only query parameter `include_past=true`: includes all events. Non-admin callers
using it receive `403`. This is useful for after-the-fact admin cleanup; the default merges with
the brief's "upcoming events" requirement.

#### `GET /api/events/search` — authenticated

Query parameters (all optional, combinable with AND):

| Param | Type | Behavior |
|---|---|---|
| `name` | string | Case-insensitive substring match |
| `venue` | string | Case-insensitive substring match |
| `category` | string | Case-insensitive exact match (normalized) |
| `start_from` | datetime | `starts_at >= start_from` (timezone-aware) |
| `start_to` | datetime | `starts_at <= start_to` (timezone-aware) |
| `min_price` | decimal ≥ 0 | `price_cents >= min_price` |
| `max_price` | decimal ≥ 0 | `price_cents <= max_price` |
| `upcoming` | bool, default `true` | Only `starts_at > now` unless `false` |
| `include_past` | bool | Admin shortcut equivalent to `upcoming=false`; non-admin `403` |

- `min_price > max_price` → `422`.
- `start_from > start_to` → `422`.
- Empty string params are ignored.
- `LIKE` wildcards in user input (`%`, `_`) are escaped, so they match literally.
- Results sorted by `starts_at ASC`, `id ASC`.
- Search is authenticated, not admin-only; it is used by the public-facing dashboard (behind login).

#### `POST /api/events` — admin only

```json
{
  "event_code": "JAZZ-2026",
  "name": "Winter Jazz Night",
  "venue": "Blue Hall",
  "category": "concert",
  "starts_at": "2027-01-15T19:30:00Z",
  "price": 49.99,
  "seats_available": 100
}
```

Validation:

- `event_code`: 3–32 chars, letters/digits/`-`/`_`; trimmed and uppercased; unique
  case-insensitively → else `409`.
- `name`, `venue`: 1–150 chars, trimmed.
- `category`: 1–50 chars, trimmed; free-form but the SPA suggests concert/conference/sports/theatre.
- `starts_at`: timezone-aware ISO-8601.
- `price`: `Decimal`, `>= 0`, at most 2 decimals.
- `seats_available`: integer `>= 0` (zero is allowed; creates a sold-out event).

Past event dates are allowed to be created; they simply do not appear in the default upcoming list
and cannot be booked. This keeps the "no past booking" rule directly testable.

Success: `201` + `Event`.

#### `PUT /api/events/{id}` — admin only

Partial-update semantics despite using PUT: every field in `EventUpdate` is optional; only supplied
fields change. Unknown fields are rejected (`422`). Rejecting an empty body avoids accidental
no-ops (`422`).

- Changing `event_code` re-checks case-insensitive uniqueness → duplicate `409`.
- Changing `price` affects only future bookings.
- Changing `seats_available` sets the absolute remaining count; it must be `>= 0`. `add-seats` is the
  preferred additive operation. Admin may use this to correct inventory.
- `updated_at` is refreshed.
- Unknown id → `404`.

Success: `200` + updated `Event`.

#### `DELETE /api/events/{id}` — admin only

- Unknown id → `404`.
- Event with any bookings (confirmed or cancelled) → `409`; history is preserved.
- No bookings → deletes row, `204`.

### 8.6 Booking endpoints

#### `POST /api/events/{id}/book` — authenticated

Request:

```json
{ "tickets": 2 }
```

Rules (all within one `BEGIN IMMEDIATE` transaction):

1. Event must exist → else `404`.
2. `tickets` must be a whole number ≥ 1 → Pydantic `422` for strings/booleans/zero/negative/
   fractions.
3. Event must not have started: `starts_at > now` → else `409 "This event has already started"`.
4. `tickets <= seats_available` → else `409` (distinguish sold out vs not enough seats).
5. Atomically decrement remaining seats and insert the booking.
6. Booking stores `user_id`, `event_id`, `tickets`, `unit_price_cents` (snapshot),
   `total_price_cents = unit_price_cents * tickets`, `status = "confirmed"`, and `booked_at`.

Success: `201` + `Booking`.

Concurrency: two users racing for the last seat cannot both succeed; see §10.

#### `POST /api/events/{id}/add-seats` — admin only

Request:

```json
{ "seats": 50 }
```

- `seats`: integer ≥ 1 → else `422`.
- Unknown event → `404`.
- Adds to current `seats_available`, returns updated `Event` with `200`.
- Works even if zero were remaining, which re-opens booking (as long as the event has not started).

#### `GET /api/bookings/me` — authenticated

- Returns only the caller's bookings, newest `booked_at` first.
- Includes confirmed and cancelled records (so history is visible).
- Each booking embeds its current event.
- Empty list → `200 []`.

#### `POST /api/bookings/{id}/cancel` — booking owner only

Rules, in one `BEGIN IMMEDIATE` transaction:

1. Booking must exist **and belong to the caller** → otherwise `404` (do not reveal other users'
   booking IDs).
2. Status must be `confirmed` → double cancel is `409`.
3. Event must not have started: `starts_at > now` → else `409`.
4. Set `status = "cancelled"`, `cancelled_at = now`, and increment the event's
   `seats_available` by the booking's `tickets` exactly once.
5. Return `200` + the updated `Booking`.

Admins do **not** get an implicit cancel-any-booking override; the brief says only the user who
made it. This is intentionally strict. Deletion of an event with bookings is blocked for the same
reason.

### 8.7 Endpoint summary

| Method | Endpoint | Auth | Role |
|---|---|---|---|
| GET | `/api/health` | No | — |
| GET | `/health` | No | — |
| POST | `/api/auth/register` | No | — |
| POST | `/api/auth/login` | No | — |
| GET | `/api/auth/me` | Yes | user/admin |
| GET | `/api/events` | Yes | user/admin |
| GET | `/api/events/search` | Yes | user/admin |
| POST | `/api/events` | Yes | admin |
| PUT | `/api/events/{id}` | Yes | admin |
| DELETE | `/api/events/{id}` | Yes | admin |
| POST | `/api/events/{id}/book` | Yes | user/admin |
| POST | `/api/events/{id}/add-seats` | Yes | admin |
| GET | `/api/bookings/me` | Yes | user/admin |
| POST | `/api/bookings/{id}/cancel` | Yes | owner |

Admins are also users and may book/cancel their own bookings.

---

## 9. Business-rule edge-case matrix

| # | Scenario | Expected result |
|---|---|---|
| 1 | Register with existing email (different case) | `409`, no new user |
| 2 | Login with wrong password | `401`, generic message |
| 3 | Protected route with no/malformed/expired token | `401` |
| 4 | Non-admin creates/updates/deletes an event or adds seats | `403`, no mutation |
| 5 | Duplicate `event_code` on create (case-insensitive) | `409`, no event created |
| 6 | Duplicate `event_code` on update (case-insensitive) | `409`, original event unchanged |
| 7 | Event list excludes started events by default | Started events absent |
| 8 | `include_past=true` as non-admin | `403` |
| 9 | Search with no matches | `200 []` |
| 10 | Search date/price bounds inclusive | Boundary events included |
| 11 | `min_price > max_price` or `start_from > start_to` | `422` |
| 12 | Search text contains `%` or `_` | Treated literally |
| 13 | Book 0, negative, fractional, boolean, string, or missing tickets | `422`; seats unchanged |
| 14 | Book more than remaining seats | `409`; seats unchanged; no booking row |
| 15 | Book sold-out event | `409`; no booking |
| 16 | Book past event | `409`; seats unchanged |
| 17 | Successful booking of 2 seats | Seats −2; confirmed booking with frozen unit price and correct total |
| 18 | Admin raises price after a booking | Old total unchanged; new bookings use new price |
| 19 | Two concurrent requests for the last seat | Exactly one succeeds; inventory never negative |
| 20 | Add 0/negative/fractional seats | `422`; event unchanged |
| 21 | Add seats to sold-out future event | Succeeds; booking possible again |
| 22 | Add seats to past event | Allowed; still not bookable |
| 23 | `GET /api/bookings/me` | Only caller's bookings, confirmed + cancelled, newest first |
| 24 | Cancel another user's booking | `404`, no mutation |
| 25 | Cancel twice | Second call `409`; seats restored only once |
| 26 | Cancel after event started | `409`; booking stays confirmed, seats unchanged |
| 27 | Cancel before start | Status cancelled, `cancelled_at` set, seats restored by exactly `tickets` |
| 28 | Admin attempts to cancel someone else's booking | `404` (no override) |
| 29 | Delete event with bookings | `409` |
| 30 | Delete event without bookings | `204`; subsequent reads `404` |
| 31 | Update nonexistent event | `404` |
| 32 | `include_past`/filters with malformed types | `422` |

Seat invariants (checked by tests):

- `seats_available >= 0` always.
- For any event, `initial_seats - booked_confirmed_tickets == seats_available` when no manual admin
  seat edits occurred; tests that mix admin edits account for the delta explicitly.
- Each booking contributes its tickets back to inventory **at most once**.

---

## 10. Atomic seat updates and concurrency

SQLite in WAL mode allows concurrent readers but only one writer at a time. The app uses a
**`BEGIN IMMEDIATE`** transaction for every mutation that touches seat inventory. This acquires the
write lock up front and avoids the read-then-write race that a deferred transaction would allow.

Booking algorithm (service layer):

```text
BEGIN IMMEDIATE
  SELECT event
  if not found: rollback -> 404
  if starts_at <= now: rollback -> 409 started
  if seats_available == 0: rollback -> 409 sold out
  if tickets > seats_available: rollback -> 409 insufficient
  UPDATE events
     SET seats_available = seats_available - :tickets,
         updated_at = :now
   WHERE id = :event_id
     AND seats_available >= :tickets
  if rowcount != 1: rollback -> 409 conflict (defensive; lock should prevent this)
  INSERT booking (...)
COMMIT
```

Why both the pre-check and the conditional `UPDATE`: the pre-check produces precise error messages;
the conditional update is a defense-in-depth invariant guard and keeps the SQL correct even if the
service is refactored later.

Cancellation algorithm:

```text
BEGIN IMMEDIATE
  SELECT booking JOIN event WHERE booking.id = :id AND booking.user_id = :caller
  if missing: rollback -> 404
  if booking.status == 'cancelled': rollback -> 409
  if event.starts_at <= now: rollback -> 409
  UPDATE bookings SET status='cancelled', cancelled_at=:now
   WHERE id=:id AND status='confirmed'
  if rowcount != 1: rollback -> 409 (double-cancel race)
  UPDATE events SET seats_available = seats_available + :tickets, updated_at=:now
   WHERE id=:event_id
COMMIT
```

`database.py` exposes a context manager similar to `with transaction(conn): ...` that commits on
success, rolls back on any exception, and always closes the connection. A per-request connection is
used; there is no shared global connection. `busy_timeout=5000` gives brief writer contention room,
and lock errors are translated into a clean `409`/`503` rather than a raw 500.

Concurrency test strategy:

- Seed an event with exactly 1 seat.
- Fire two requests concurrently through the real app using separate threads/connections.
- Assert exactly one `201`, one `409`, `seats_available == 0`, and exactly one booking row.
- Repeat for cancellation: two concurrent cancels produce one `200`, one `409`, and exactly one
  seat restoration.

---

## 11. Backend TDD plan (strict slices)

Each slice follows the same gate:

1. **Red:** write the failing tests for the slice's behavior; run pytest; show the failures.
2. **Green:** write the minimum production code to pass; run pytest.
3. **Refactor:** clean up duplication/naming/structure with tests still green.
4. Stop, report results, and give the exact commit command with the AI trailer.

### Slice 1 — Project setup, DB connection, health check

Red tests:

- App starts and `GET /api/health` returns `200` and `{"status":"ok","database":"connected"}`.
- Database is a real file: booting the app creates the file on disk; the test uses `tmp_path`.
- Schema initialization is idempotent (running twice does not error or duplicate).
- Foreign keys are enabled.
- Missing/unreachable DB path yields a health `503` (or startup error captured cleanly).

Green:

- `requirements.txt`, app factory, settings, `database.py`, `models.py` DDL, health router, CORS.
- `conftest.py` fixture that creates a temp DB and configures the app.
- `.gitignore`, base project structure.

Refactor:

- Extract reusable connection/transaction helpers; keep health route thin.

### Slice 2 — Auth + JWT + role guards

Red tests:

- Register returns `201`, JWT, user with role `user`; password is hashed, not stored plaintext.
- Duplicate email (including case variants) → `409`.
- Invalid email/short password/missing full name → `422`.
- Login succeeds with correct credentials; wrong password/email → `401` generic.
- `/api/auth/me` requires a valid token and returns the current user.
- Missing/bad/expired token → `401`.
- Non-admin hitting an admin-only probe → `403`; admin succeeds.
- Seeded admin exists with role `admin`; registration cannot self-assign admin.

Green:

- Auth schemas, PBKDF2 hashing, JWT encode/decode, guards, auth router, seed command.

Refactor:

- Centralize token/user error handling; remove duplicated decode logic.

### Slice 3 — Events CRUD + search

Red tests:

- Admin create `201`; duplicate code (case-insensitive) `409`; non-admin `403`.
- Validation: bad code chars/length, blank name/venue/category, naive datetime, negative price, >2
  decimals, negative/fractional seats → `422`.
- Price stored/returned correctly (e.g. `49.99`).
- `GET /api/events` requires auth, returns only upcoming, sorted, includes sold-out.
- `include_past=true` admin-only.
- Update patches only supplied fields, refreshes `updated_at`, `404` unknown, duplicate code `409`.
- Delete `204`; second delete `404`; with booking `409`; non-admin `403`.
- Search by name/venue substring, category exact, date range inclusive, price range inclusive,
  combined filters, no-match `[]`, wildcard escaping, invalid range `422`, auth required.

Green:

- Event schemas, event service CRUD/search, events router, seed demo data for test convenience.

Refactor:

- Reuse the event row mapper and search filter builder; remove duplicate validation.

### Slice 4 — Booking + add-seats

Red tests:

- Successful booking decrements seats and stores tickets, unit/total price snapshot, `confirmed`,
  timestamp.
- 0/negative/fractional/boolean/string/missing tickets → `422` and unchanged seats.
- Tickets > remaining / sold out → `409` and unchanged seats.
- Past event → `409`.
- Unknown event → `404`; unauthenticated → `401`.
- `add-seats` admin-only, increments, validation (`>=1` whole), unknown `404`, reopens sold-out.
- Concurrent last-seat test: exactly one success, no negative inventory.
- Price change later does not alter existing totals.

Green:

- Booking schemas, booking service transaction, add-seats service, booking/additional event routes.

Refactor:

- Extract the inventory transaction helper; ensure all seat mutations share it.

### Slice 5 — My bookings + cancellation

Red tests:

- `GET /api/bookings/me` returns only caller's bookings, confirmed + cancelled, newest first,
  embedded current event, empty list works.
- Cancel own confirmed future booking: `200`, status cancelled, `cancelled_at`, seats restored once.
- Cancel other user's booking (including as admin): `404`, unchanged.
- Double cancel: `409`, seats not restored twice.
- Cancel after start: `409`, still confirmed, no seat change.
- Unknown booking: `404`; unauthenticated: `401`.
- Concurrent double cancel: one `200`, one `409`, seats restored exactly once.
- Deleting an event with a cancelled booking still `409`.

Green:

- My-bookings query + cancel service transaction/routes.

Refactor:

- Share row-to-Booking serialization between book, list, and cancel; final pass on error messages.

### Backend coverage target

- Aim for **≥ 90%** line coverage (`pytest --cov=app`) with meaningful assertions, not coverage
  theater.
- The generated test report is captured in the README (and optionally `docs/test-report.txt`).

---

## 12. Frontend plan

### 12.1 Stack and structure

- React 18 + Vite, React Router, native `fetch` wrapper, Tailwind CSS 3.4, `lucide-react` icons.
- Vitest + jsdom + Testing Library + `@testing-library/jest-dom`.
- `AuthContext` keeps `{ token, user, loading }`, persists token in `localStorage`, restores the
  session via `GET /api/auth/me`, and exposes login/register/logout helpers.
- `api/client.js` centralizes base URL, JSON headers, Bearer token injection, error parsing, and
  `401` handling (clear session and redirect to login).
- `ProtectedRoute` gates authenticated pages; `AdminRoute` additionally gates `/admin`.

### 12.2 Design direction

- Brand: **Eventide**.
- Visual language: deep midnight background with warm amber/coral accents, glassy cards, subtle
  gradients, generous spacing, and a ticket-stub motif.
- Fully responsive: mobile-first event cards, collapsible filters, usable modals at small widths.
- Accessible: semantic buttons/forms, labels, focus rings, keyboard-dismissable modals, visible
  loading/error states, `aria-live` toasts. Sufficient contrast; no color-only status meaning.
- Empty states and skeletons instead of blank screens.
- Dates shown in the user's local timezone; prices formatted with `Intl.NumberFormat` (USD).
- Ticket counts and seat availability always rendered from server responses, never guessed.

### 12.3 Pages and behaviors

| Route | Page | Key behavior |
|---|---|---|
| `/login` | Login | Email/password, validation, error banner, link to register; redirect authenticated users |
| `/register` | Register | Name/email/password/confirm, client validation, auto-login on success |
| `/events` | EventsDashboard | Upcoming grid; search/filter panel; loading/empty/error states; book action |
| `/bookings` | MyBookings | User's confirmed+cancelled bookings; cancel only when `confirmed` and event future |
| `/admin` | AdminPanel | Event table, create/edit forms/modals, delete confirmation, add-seats modal |
| `/` | Redirect | To `/events` (or `/login` when unauthenticated) |

`EventCard`:

- Shows name, code, category, venue, local date/time, price, remaining seats, sold-out badge.
- Book button disabled when `seats_available === 0` **or** event has started, with a visible reason.
- Admin sees quick links/actions only inside the Admin page, not mixed into the user dashboard.

`BookModal`:

- Numeric input, min 1, max remaining seats, whole numbers only.
- Shows computed total (`unit price × tickets`).
- Submits to `/api/events/:id/book`; on `409` (stale availability) displays the server message and
  refreshes the event in the background.
- Prevents double submit while pending.

`SearchFilters`:

- Text field for name, venue; category select; date-from/date-to; min/max price.
- Applies/clears filters; sends only non-empty values; invalid ranges are caught client-side and
  also enforced server-side.
- Responsive collapse on mobile.

`MyBookings`:

- Status badges (confirmed/cancelled), tickets, total paid, event date, booked date.
- Cancel opens a confirmation; disabled or hidden when the event has started or booking is cancelled.
- Refreshes list after cancellation and reflects restored seats on the events page when revisited.

`AdminPanel`:

- Create/edit event form with all event fields and client-side validation; surfaces duplicate-code
  `409` inline.
- Delete confirmation; surfaces `409` when bookings exist.
- Add-seats modal with integer ≥1; updates the row on success.
- Admin-only route and nav item; non-admin direct navigation shows a friendly forbidden state.

### 12.4 Frontend tests (Vitest)

- Auth: login form validation and successful submit callback; register mismatch/short password;
  token persistence/session restore; `401` logs out.
- `EventCard`: sold-out and started states disable Book and explain why; available state opens modal.
- `BookModal`: rejects 0/negative/fractional/>max; computes total; handles server `409`; no double
  submit.
- `SearchFilters`: emits only populated params; clears; validates min/max date and price ranges.
- `MyBookings`: renders both statuses; cancel visible only for cancellable bookings; confirm flow
  calls API and refreshes; started event hides cancel.
- `AdminPanel`: admin-only guard; create/edit/delete/add-seats API calls and error display.
- API client: attaches Bearer header; parses error detail; handles network failure.
- Tests use mocked `fetch`/API modules; no live backend required for `npm test`.

### 12.5 Frontend quality gates

- `npm test -- --run` passes.
- `npm run build` passes with no Tailwind/JSX warnings.
- Manual responsive check at 375 px, 768 px, and 1280 px.
- Lighthouse-style basics: sensible titles, alt text where applicable, focus states, no console
  errors.

---

## 13. Git and AI workflow

- Initialize a fresh repository (the brief requires a new repo for this kata).
- Commit order tells the TDD story. Each slice may produce multiple commits, e.g.:
  - `test: add failing auth registration tests` (Red)
  - `feat: implement registration and JWT login` (Green)
  - `refactor: extract credential verification helper` (Refactor)
- Frontend slices follow the same Red/Green/Refactor pattern.
- Every commit that involved AI assistance carries the required trailer, with **two blank lines**
  before it:

```text
type: short description

Optional body describing the change.


Co-authored-by: OpenCode <noreply@opencode.ai>
```

Use a non-GitHub address for the co-author trailer. GitHub's `users.noreply.github.com`
addresses are resolved to real accounts; the AI placeholder used in the first commits
pointed to an unrelated real user and falsely credited him. A `noreply@opencode.ai`
address keeps the disclosure as plain text without linking a real account.

- `prompts/` contains raw, unedited chat exports (or complete copies when export is unavailable),
  one per AI session. Credentials, personal info, and local absolute paths may be redacted; content
  must not be summarized or rewritten.
- README's **My AI Usage** section documents the tool (OpenCode), how it was used for each
  phase (spec, tests-first implementation, frontend, debugging), what was verified manually, and a
  reflection on benefits/limitations.

Delivered commit sequence:

1. `docs: add project specification`
2. `test:`/`feat:`/`refactor:` commits for Slice 1 (setup + DB + health)
3. Slice 2 (auth + JWT + RBAC)
4. Slice 3 (events CRUD + search)
5. Slice 4 (booking + add-seats + atomicity)
6. Slice 5 (my bookings + cancel)
7. Frontend test/feat/refactor commits
8. `docs: add README, AI usage, and screenshots`

---

## 14. Architecture tradeoffs and decisions

| Decision | Alternative | Why chosen / tradeoff |
|---|---|---|
| Raw `sqlite3` + explicit transactions | SQLAlchemy ORM | Precise `BEGIN IMMEDIATE`, conditional `UPDATE`, and easy concurrency tests; more manual SQL/row mapping. |
| File-backed SQLite + WAL | PostgreSQL | Zero-setup, matches brief, file persistence; limited multi-writer throughput, which `BEGIN IMMEDIATE` handles correctly for this scale. |
| Integer cents internally | Floats | Avoids floating-point money errors; conversion/validation code is small. |
| PBKDF2-HMAC-SHA256 (stdlib) | Argon2/bcrypt | No native dependency friction and secure with high iterations; not memory-hard like Argon2, documented as an acceptable kata tradeoff. |
| JWT access token only | Server sessions / refresh tokens | Simple, stateless, SPA-friendly; revocation only by expiry, acceptable for the kata. |
| Roles in DB, reloaded per request | Role only in JWT | Role changes take effect immediately and deleted users are rejected; adds one cheap indexed query per request. |
| Admin via seed CLI | First user becomes admin | Prevents privilege escalation through public registration; requires one documented setup command. |
| All event reads require auth | Public event browsing | Follows the brief's "Events (Protected)" label; simpler RBAC story. Could be relaxed later without schema changes. |
| Search defaults to upcoming | Search all events | Matches the user-facing dashboard; admins can opt into past events via `upcoming=false`/`include_past=true`. |
| Block event deletion with bookings | Cascade delete | Preserves booking/revenue history; adds friction for admins, explicit `409` message explains why. |
| No pagination | Cursor pagination | Kata dataset is small; avoiding premature complexity. A `LIMIT` cap can be added without breaking the API. |
| Booking returns embedded event | Separate event lookup | Removes N+1 calls for the My Bookings UI; slight payload duplication. |
| Owner-only cancel, no admin override | Admin can cancel any | Directly follows "only the user who made it"; avoids accidental admin-side seat changes. |
| UTC storage, local display | Store local times | Correct comparisons across timezones and DST; frontend handles display conversion. |
| Native `fetch` wrapper | Axios | No extra dependency; enough for the small API surface. |
| Tailwind utility-first design | Component library | Full visual control and small bundle; more markup, mitigated with a few reusable components. |
| Vitest + Testing Library | Playwright-only | Fast, deterministic unit/behavior tests in CI; manual screenshots cover final visual verification. |

---

## 15. Setup and runbook

The canonical, copy-paste runbook lives in [`README.md`](./README.md#setup). The short version:

Backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
pytest
```

Frontend:

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173
npm test -- --run
npm run build
```

Or run both together with the project helper:

```bash
./run.sh --dev
./run.sh --test
```

Demo credentials (local only):

- Admin: `admin@eventide.dev` / `AdminPass123!` (seeded on startup).
- User: register through the UI.

---

## 16. Deliverables checklist

- [x] `SPEC.md` approved and committed.
- [x] Backend implemented test-first in five gated slices.
- [x] File-backed SQLite DB created and used by tests.
- [x] JWT auth + user/admin RBAC with server-side guards.
- [x] Unique case-insensitive event codes.
- [x] Upcoming events + full search/filter.
- [x] Atomic booking, add-seats, owner-only cancel, seat restoration.
- [x] Concurrency tests for booking and cancellation.
- [x] React SPA with all required pages, responsive Tailwind design.
- [x] Vitest suite passing.
- [x] Raw AI chat exports in `prompts/`.
- [x] Final screenshots in `docs/screenshots/`.
- [x] README with setup, test report, screenshots, **My AI Usage**.
- [x] All commits carry the mandatory AI co-author trailer.
- [x] Fresh git history, no reused assessment code.

---

## 17. Final decisions

The implementation follows these decisions, all covered by tests:

1. **Protected event reads:** all `/api/events*` endpoints require login (per the brief's "Events
   (Protected)" heading); health and auth routes stay public.
2. **Search defaults to upcoming**, with admin-only `include_past=true` / `upcoming=false`.
3. **Admin provisioning via idempotent startup seeding** (`ADMIN_EMAIL` / `ADMIN_PASSWORD`), public
   registration always creates `user`.
4. **USD + two-decimal prices stored as integer cents.**
5. **Event deletion is blocked when bookings exist** (`409`) to preserve history.
6. **No admin override for cancellation**; only the booking owner can cancel.
7. **`GET /api/auth/me`** backs clean SPA session restore.
8. **Health checks** are exposed at `GET /api/health` and the probe-friendly `GET /health` alias.
9. **Slice gates:** each slice followed Red → Green → Refactor, with the `test:` commit allowed to
   fail and every other commit gated by `./run.sh --test`.
