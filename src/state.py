"""
Persistence layer — Manages state.json, todos.json, and archive.json.

State Management:
   - state.json: Tracks last-run timestamps per account and per endpoint type.
     Updated after each successful collection run. Used by the collector to
     determine the $filter parameter for "since last run" queries.

   - todos.json: Active to-do items with full metadata (source, deadline, urgency).
     Items are appended by the analyzer and removed when completed/dismissed.

   - archive.json: Completed and dismissed items, kept for history/audit.
     Moved here from todos.json when status changes to completed/dismissed.

Urgency Auto-Escalation:
   On EVERY run (before new items are added), this module recalculates urgency
   for all open to-do items based on current time vs. their deadlines:

   For each open item with a deadline (explicit or inferred):
     1. Calculate hours_remaining = effective_deadline - now()
     2. Determine new urgency level:
        - <4h remaining  → CRITICAL (🔴)
        - <24h remaining → HIGH (🟠)
        - <72h remaining → MEDIUM (🟡)
        - else           → keep current (never downgrade)
     3. If new_level > current_level:
        - Set urgency.auto_escalated = true
        - Record urgency.previous_level
        - Record urgency.escalated_at = now()
        - Update urgency.level and urgency.emoji
     4. Urgency NEVER auto-downgrades — manual/contextual urgency is preserved

   This ensures that even between AI analysis runs, items naturally become
   more urgent as their deadlines approach.

   Phase 2 integration: When an item escalates to CRITICAL, the trigger system
   (see ARCHITECTURE.md Phase 2) will fire a WhatsApp push notification.

File Format:
   All files are JSON. State and todos are read/written atomically (write to
   temp file, then rename) to prevent corruption from interrupted runs.

Key functions (to implement):
   - load_state() -> dict: Load state.json (or create default)
   - save_state(state: dict): Write state.json atomically
   - get_last_timestamp(account: str, endpoint: str) -> str: Get last run time
   - update_timestamp(account: str, endpoint: str, ts: str): Update after fetch
   - load_todos() -> list[dict]: Load active to-do items
   - save_todos(todos: list[dict]): Write todos.json atomically
   - add_todos(new_items: list[dict]): Append new to-dos
   - complete_todo(todo_id: str): Move to archive with completed status
   - dismiss_todo(todo_id: str): Move to archive with dismissed status
   - escalate_urgencies(): Recalculate urgency for all open items (called each run)
   - load_archive() -> list[dict]: Load archived items
"""
