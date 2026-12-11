# Eventide — Engineering Decisions

This is the interview cheat-sheet for the "why" behind the implementation. The full contract and
edge-case matrix are in [`SPEC.md`](./SPEC.md); this file focuses on the decisions a reviewer is
most likely to question.

## 1. Architecture: thin HTTP, testable services

- **Routers** (`backend/app/routers/`) parse HTTP, enforce authentication/authorization
  dependencies, and translate service exceptions into status codes.
- **Services** (`backend/app/services/`) own business rules and all SQL transactions.
- **Security primitives** (`backend/app/security.py`) own password hashing and JWT encoding/decoding.
- **Auth dependencies** (`backend/app/auth.py`) turn a Bearer token into a database-backed user.

Why: the concurrency-critical booking and cancellation logic can be tested without HTTP, and the
HTTP layer has no duplicated business rules. The tradeoff is a little more module plumbing and
manual row-to-schema mapping.

The auth refactor is a good example: `routers/auth.py` now only translates HTTP, while
`services/users.py` owns registration and credential checks and `security.py` owns cryptography.
The route module no longer contains password or token logic.

## 2. Booking concurrency: `BEGIN IMMEDIATE` plus a conditional `UPDATE`

`database.transaction()` opens a connection, runs `BEGIN IMMEDIATE`, commits on success, and
rolls back on any exception. SQLite also runs with `foreign_keys = ON`, WAL journaling,
`synchronous = NORMAL`, and a 5-second busy timeout.

The booking flow (`services/bookings.py`) is:

1. Read the event and return precise errors for missing, started, sold-out, or insufficient-seat
   cases.
2. Decrement inventory with a conditional update:

   ```sql
   UPDATE events
      SET seats_available = seats_available - ?, updated_at = ?
    WHERE id = ? AND seats_available >= ?
   ```

3. Reject if `cursor.rowcount != 1` as a defence-in-depth guard.
4. Insert the booking with the event's current price snapshot and
   `total_price_cents = unit_price_cents * tickets`.

Why: `BEGIN IMMEDIATE` acquires the write lock before the read/check/write sequence, so two
concurrent requests cannot both see the last seat as available. The conditional update is a second
guard if the pre-check and the write ever diverge. The tradeoff is that writers are serialized;
that is correct and cheap at this scale, but it is not a high-throughput multi-writer design.

Tests exercise the race with concurrent threads and assert that one booking succeeds, the other
fails with `409`, and the final seat count is correct.

## 3. Cancellation: owner-only, exactly-once seat restoration

`cancel_booking()` uses one transaction to:

- Load the booking and return `404` if it is missing **or belongs to another user** (hides other
  users' booking IDs rather than confirming they exist).
- Reject an already-cancelled booking with `409`.
- Reject if the event has already started.
- Flip `status = 'cancelled'` with `WHERE id = ? AND status = 'confirmed'` and verify `rowcount`.
- Increment `seats_available` by the booked ticket count.

Why: the conditional status update ensures seats are restored exactly once even if two cancels
race. The tradeoff is no admin override, no refunds, and no partial cancellation; those are
deliberately out of scope.

## 4. Money: integer cents, decimal validation at the edge

- API prices are validated as `Decimal` with at most two decimal places.
- `money.to_cents()` converts to integer cents; `from_cents()` converts back for JSON.
- `bookings.unit_price_cents` freezes the price at booking time; later event edits do not rewrite
  past totals.
- The database enforces `total_price_cents = unit_price_cents * tickets`.

Why: floats can produce visible rounding errors in totals. Integer cents avoid that. The tradeoff
is a small conversion layer and the need to keep the public API's `price` number separate from the
stored cents.

## 5. Time: UTC storage, aware inputs, local display

- Incoming datetimes must include a timezone offset (`Z` or `+05:30`); naive values are `422`.
- `utils.to_iso_utc()` normalizes to UTC ISO-8601 with a `Z` suffix.
- Comparisons and sorting use the normalized strings; the SPA formats for the user's locale.

Why: storing local times breaks comparisons across timezones and DST. The tradeoff is that the
database stores text rather than a native timestamp type; the format is fixed and lexicographically
sortable.

## 6. Authentication and authorization

- **Passwords:** PBKDF2-HMAC-SHA256, 600,000 iterations, random 16-byte salt, constant-time
  comparison with `hmac.compare_digest`. No plaintext or reversible storage.
- **Tokens:** HS256 JWT with `sub` (string user id), `role`, `iat`, and `exp`; 60-minute default.
- **Role checks:** `get_current_user` verifies the token and reloads the user from the database on
  every request. `require_admin` then requires the current database role to be `admin`.
- **Registration:** public registration always creates a `user`; it can never self-assign admin.
- **Admin provisioning:** the configured admin is seeded on startup (and by `python -m app.seed`).
  Existing matching accounts are promoted, but their password is never overwritten.
- **Login errors:** unknown email and bad password return the same generic `401` to avoid account
  enumeration.

Why the database reload: a role change takes effect immediately, and a deleted user is rejected
even if their JWT has not expired. The tradeoff is one indexed query per authenticated request and
no refresh-token/revocation list. Expiry is the only revocation mechanism, which is acceptable for
this assessment.

The JWT algorithm is fixed to HS256 rather than read from an environment variable, so a
misconfiguration cannot downgrade token verification.

## 7. Events, search, and deletion

- Upcoming events are the default; `include_past=true` (or the search endpoint's `upcoming=false`)
  lets admins see history.
- Search filters are combined with `AND`. Text filters escape `%`, `_`, and `\` so user input is
  matched literally; category matching is case-insensitive.
- Price filters compare integer cents; date ranges are inclusive.
- Deleting an event with bookings is rejected with `409`. History is preserved instead of
  cascading deletes.
- Event codes and emails are normalized and protected by case-insensitive unique indexes.

Why: these rules keep the storefront predictable and preserve booking/revenue records. The tradeoff
is that an admin must cancel bookings before deleting an event, and search is not paginated.

## 8. Seat inventory

- `POST /api/events/{id}/add-seats` is admin-only, validates a positive whole number, and increments
  inventory inside a transaction.
- It reopens an event that was sold out without touching existing bookings.
- `PUT /api/events/{id}` can set an absolute `seats_available` value; `add-seats` is the safer
  incremental operation for day-to-day admin use.

## 9. Frontend decisions

- **One fetch wrapper** (`src/api/client.js`): builds URLs from `VITE_API_URL`, injects the Bearer
  token, serializes JSON, normalizes API errors, and emits a single `401` event.
- **AuthContext** restores the persisted token through `GET /api/auth/me`, stores the token in
  `localStorage`, and logs out on any `401`.
- **ProtectedRoute / AdminRoute** keep route protection declarative and keep the admin page out of
  the attendee navigation.
- **Local state over a global store:** the app is small enough that page-level state plus context
  is simpler than adding Redux/Zustand. The tradeoff is some refetching after mutations.
- **SearchFilters** is a controlled form that only emits populated filters and validates an
  inverted date range client-side.
- **Booking modal** validates ticket count and remaining seats before calling the API; the backend
  remains the final authority.
- **MyBookings** shows confirmed and cancelled status, offers cancel only for a confirmed future
  booking, and refreshes after cancellation so restored seats are visible.
- **AdminPanel** provides create/edit/delete/add-seats flows with inline error surfaces.
- **Tailwind** gives full visual control and a small dependency footprint; the cost is more markup,
  mitigated by reusable components and shared CSS classes.

## 10. Environment and deployment

- Backend settings are environment-backed in `app/config.py`.
- `CORS_ORIGINS` is a comma-separated allow-list; the development default covers both
  `localhost:5173` and `127.0.0.1:5173`.
- In development, the SPA leaves `VITE_API_URL` empty and Vite proxies `/api` to
  `http://127.0.0.1:8000`.
- For a split deployment, set `VITE_API_URL` to the backend origin **without** `/api` and add the
  SPA origin to `CORS_ORIGINS`.
- `backend/.env.example` and `frontend/.env.example` document the available values; real `.env`
  files are ignored.

Why: the dev setup is zero-configuration, while production origins are explicit rather than
wildcarded. The tradeoff is that a deployed frontend needs one build-time variable and one backend
allow-list entry.

## 11. Testing strategy

- Backend: pytest + httpx `TestClient`, a temporary file-backed SQLite database per test, and
  focused concurrency tests. Final result: **115 passed, 96% statement coverage**.
- Frontend: Vitest + React Testing Library. Final result: **43 passed**.
- Production build: `npm run build` passes.
- Process: strict RED test commit → GREEN feature commit → refactor commit, with the test-gated
  `scripts/ai-commit.sh` helper.

Why: these tests are fast and deterministic and cover the business rules that matter. The tradeoff
is no automated browser E2E suite; responsive screenshots and a manual pass cover the final visual
verification.

## 12. Deliberate omissions

- No pagination: the assessment dataset is small; a `LIMIT` can be added without changing the API
  shape.
- No refunds, taxes, fees, multi-currency, or partial cancellation.
- No refresh tokens or server-side session revocation.
- No admin override for cancellation; the brief says the booking owner cancels.
- No cascading event deletion; history is preserved.
- No payment integration or email notifications.
- No ORM; raw parameterized SQL keeps the concurrency behavior explicit.

## 13. Likely interview questions

**How do you prevent double-booking the last seat?**
`BEGIN IMMEDIATE` serializes the write transaction; the conditional
`UPDATE ... WHERE seats_available >= ?` plus the `rowcount` check is a second guard. Concurrency
tests assert one success, one `409`, and no oversell.

**Why not use an ORM or PostgreSQL?**
The brief calls for a file-backed, zero-setup database. Raw `sqlite3` makes the transaction
boundaries and conditional updates visible and testable. PostgreSQL would be the natural next step
for higher write concurrency.

**Why reload the user from the database on every request?**
It makes role changes and account deletion take effect immediately instead of waiting for JWT
expiry. The cost is one indexed lookup per request.

**Why PBKDF2 instead of Argon2/bcrypt?**
It is in the Python standard library, so there is no native build dependency, and 600k iterations
with a random salt is a defensible kata tradeoff. Argon2 is the better production choice if the
deployment can support it.

**Why integer cents?**
To avoid floating-point rounding in prices and totals. The API still exposes a normal decimal
number, but storage and arithmetic are exact.

**What would you change with more time?**
Add pagination, refresh/revocation, automated browser E2E coverage, structured logging/metrics, and
a migration path to PostgreSQL for multi-writer scale.
