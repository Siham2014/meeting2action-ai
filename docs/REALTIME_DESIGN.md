# MEETING2ACTION AI — Real-time meeting assistant: design & safe migration

Branch: `feature/realtime-meeting-assistant` (never merged automatically).

## 1. Existing architecture (verified, unchanged)

- **Backend** FastAPI + SQLAlchemy 2 + SQLite (`backend/data/*.db`). Tables: `meetings`,
  `proposals`, `actions`, `history_events`. Lifecycle: transcript -> `POST /extract` ->
  PROPOSED proposals -> human approve/reject -> `Action` (TODO) -> IN_PROGRESS/BLOCKED ->
  IN_REVIEW -> APPROVED. Demo roles via `X-Demo-Role` (organizer / collaborator / viewer).
- **Extraction** `EXTRACTION_MODE=rules` (deterministic) or `llm` (Ollama, default model
  `qwen2.5:1.5b-instruct`) with an application-level validation layer and a rules safety net.
- **n8n** `M2A_ACTION_EVENT` (+`_DEMO`) and `M2A_ACTION_REMINDER`: simulation only
  (`email_sent:false`). Backend emits `action.created/submitted/approved/blocked` to
  `N8N_WEBHOOK_URL` with optional `X-M2A-Webhook-Token`, fire-and-forget.
- **Frontend** React 18 + Vite + react-router, hand-written CSS (`main.css`), `api/index.ts`.
- **Baseline before this work:** 180 backend tests pass (`.venv`), `tsc -b` clean,
  `n8n/scripts/validate_workflows.py` PASS.

## 2. Migration safety

- **Additive only.** New tables are created by `Base.metadata.create_all`; no existing table or
  column is altered, dropped or rewritten. Existing `.db` files keep all records and simply gain
  empty new tables on next start. No database file is ever deleted or overwritten.
- Existing endpoints, schemas, statuses and events are untouched. New code lives in new
  modules/routers (`live*.py`, `team.py`, `notifications.py`, `stt.py`, `agent.py`).
- Live proposals are ordinary `Proposal` rows (`PROPOSED`); live-only data (evidence,
  confidence, dedupe key) lives in a side table. Approval still goes through the existing
  `POST /proposals/{id}/approve`, so nothing becomes a task without a human click.
- `meetings.transcript` is kept in sync with the live segments so existing screens work.

## 3. New tables

`live_sessions`, `transcript_segments`, `live_proposal_meta`, `live_insights`,
`agent_questions`, `meeting_participants`, `notification_log`.

## 4. Data flow

1. Browser captures microphone (explicit consent) -> 16 kHz mono PCM -> WAV chunk cut on silence.
2. `POST .../live/audio` -> local STT (faster-whisper, optional) -> segment (dedupe by
   `client_id` and near-duplicate text; agent-echo filter).  Manual input uses `.../live/segments`.
3. `POST .../live/analyze` (debounced, single-flight): new segments -> existing extraction
   pipeline (Ollama Qwen, rules fallback) -> deduplicated PROPOSED proposals + evidence.
4. Agent (`agent.py`) may open ONE pending clarification question (rate-limited, max attempts).
   Answers update the proposal fields but never approve it.
5. Humans approve/reject proposals -> existing Actions. Participants (name, email, role,
   attendance) are managed per meeting; review screen groups approved tasks by assignee.
6. Notification preview -> explicit confirm -> backend posts to n8n (`M2A_MEETING_NOTIFY`) with
   the token held server-side; every attempt is logged in `notification_log` (idempotent).

## 5. Safety defaults

- Notifications: `NOTIFICATIONS_MODE=simulation_only` (default). Real email requires
  `NOTIFICATIONS_MODE=real_email` AND a non-empty `NOTIFY_ALLOWED_RECIPIENTS` allowlist
  (test inboxes) AND the n8n workflow's own switch.
- Audio is processed in memory and **never written to disk**; no consent -> no session.
- No credential, token or `.env` is committed.
