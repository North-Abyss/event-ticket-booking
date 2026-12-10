# Eventide — Event Ticket Booking System

**Author:** Yuvanesh KS ([@North-Abyss](https://github.com/North-Abyss))

An event discovery and ticket-booking SPA built for the Incubyte TDD Kata.

> **Status:** v0 — repository initialized, specification approved. Backend and frontend are being
> delivered in strict Red → Green → Refactor slices. This README is updated as slices land.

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
| Email | `admin@eventide.test` |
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

Backend setup and commands will be finalized with Slice 1:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Frontend setup will be finalized after the backend slices:

```bash
cd frontend
npm install
npm run dev
```

API documentation will be available at `http://localhost:8000/docs` once the backend is running.

---

## Testing

```bash
# Backend
cd backend
pytest

# Frontend
cd frontend
npm test -- --run
```

A test report will be added here after the backend and frontend suites are green.

---

## Screenshots

Final screenshots will be stored in [`docs/screenshots/`](./docs/screenshots/) and embedded here.

---

## My AI Usage

### Tools used

- **OpenCode** (AI coding agent) — used throughout the assessment.

### How AI was used

- Extracted and organized the requirements from the assessment PDF.
- Produced the first draft of `SPEC.md`: architecture, schema, API contracts, edge cases, test
  strategy, atomic inventory design, and tradeoffs.
- Will be used to help write failing tests first, then the smallest implementation that passes,
  for each backend and frontend slice.
- Will assist with debugging, refactoring, and documentation review.

All AI-assisted commits include the required co-author trailer. Raw, unedited session exports are
stored in [`prompts/`](./prompts/) as required by the assessment. AI output is reviewed, tested,
and adjusted manually; the design decisions and verification remain my responsibility.

### Reflection

_(To be completed at the end of the assessment: what worked well, where AI needed correction, and
how the tool affected speed and code quality.)_

---

## License

This project is submitted as an assessment deliverable. All rights reserved by the author.
