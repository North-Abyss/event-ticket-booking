# Raw AI session exports

This directory contains the raw OpenCode session that produced Eventide, exported from the local
OpenCode database. The conversation is not summarized or rewritten.

- `2026-12-10-incubyte-event-booking-spec.jsonl` — the raw record: one JSON object per message,
  with its parts in order.
- `2026-12-10-incubyte-event-booking-spec.md` — a readable rendering of the same record, including
  user prompts, assistant messages, reasoning traces, and tool calls.

Only the following were redacted: local absolute paths and mount/device identifiers, the author's
email address/handle, credentials (bearer tokens/JWTs), and binary file payloads (the base64
contents of the assessment PDF and screenshots). The session metadata and conversation content are
otherwise unchanged.

The export was refreshed after the final hardening pass, so it includes the `/health` alias work,
the responsive-screenshot integration, and the submission review.

The export was generated from `~/.local/share/opencode/opencode.db` for session
`ses_d9f1652b5ffeE0qCDwfehiez28` (title: **Incubyte event booking spec**).
