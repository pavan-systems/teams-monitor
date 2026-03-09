"""
Canvas dashboard generator — Produces interactive HTML for the OpenClaw Canvas.

Generates a single-page HTML dashboard that displays all active to-do items
with full traceability and urgency information.

Dashboard Layout:
   ┌──────────────────────────────────────────────────────┐
   │  Teams Monitor Dashboard                    [Filter] │
   │  Last run: 2026-03-09 08:30 CET                     │
   │                                                      │
   │  Filters: [All] [Contoso] [Fabrikam] [Woodgrove]    │
   │           [🔴 Critical] [🟠 High] [🟡 Med] [🟢 Low] │
   │                                                      │
   │  ── 🔴 Action Required (3) ──────────────────────── │
   │                                                      │
   │  ☐ 📧 [Contoso] 🔴 Approve Q1 budget               │
   │    From: John Doe · 08:15                            │
   │    ⏰ Deadline: Friday 17:00 (in 4d)                 │
   │    "Needs your sign-off before EOD Friday"           │
   │    🔗 Open in Outlook                                │
   │                                                      │
   │  ── 🟡 Needs Attention (5) ──────────────────────── │
   │  ...                                                 │
   │  ── 🟢 FYI (12) ────────────────────────────────── │
   │  ...                                                 │
   └──────────────────────────────────────────────────────┘

Visual Elements:
   - Source type icons: 📧 Email, 💬 Teams Chat, 📢 Teams Channel,
     📅 Calendar, 📋 Planner
   - Account badges: colored [Contoso] [Fabrikam] etc. labels
   - Urgency indicators: 🔴🟠🟡🟢 emoji + color-coded left border
   - Deadline display: human-readable + relative time ("in 3h", "tomorrow")
   - Deep links: clickable "Open in Outlook/Teams/Calendar" buttons
   - Interactive checkboxes: mark items as completed (updates todos.json)
   - Dismiss button: remove FYI items without completing

Uses Jinja2 for HTML templating. The generated HTML is self-contained
(inline CSS + JS) for Canvas compatibility.

Key functions (to implement):
   - generate_dashboard(todos: list[dict], state: dict) -> str: Main HTML generator
   - render_todo_item(item: dict) -> str: Render single item HTML
   - format_deadline(deadline: dict) -> str: Human-readable deadline string
   - source_icon(source_type: str) -> str: Map source type to emoji
   - urgency_color(level: str) -> str: Map urgency to CSS color
"""
