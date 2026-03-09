"""
AI-powered content analyzer — Interprets collected activity and generates to-do items.

Takes raw activity items from the collector and uses an AI model (via OpenClaw subagent)
to interpret, categorize, and generate actionable to-do items.

Analysis Pipeline:
   1. Context building — group items by account/type, include threading context
   2. AI interpretation — determine if actionable, who it's for, what's needed
   3. Deadline extraction — parse explicit + infer implicit deadlines
   4. Urgency calculation — compute urgency from deadline proximity + content
   5. To-do generation — create structured items with full metadata
   6. Deduplication — merge same-topic items across accounts/sources

Category Assignment:
   - 🔴 Action Required: direct requests, approvals, deadlines, blocking items
   - 🟡 Needs Attention: discussions about Patrick's projects, calendar conflicts,
     VIP messages, decisions being made without Patrick
   - 🟢 FYI: general updates, completed items, status reports, newsletters

Deadline Extraction:
   The analyzer extracts deadlines from multiple signals:

   Explicit deadlines (high confidence):
   - Date/time phrases in message body ("before Friday", "by March 15th", "EOD today")
   - Planner task dueDateTime field
   - Calendar event start time (the event itself is the deadline)

   Inferred deadlines (with confidence level):
   - "Can you confirm today?" → EOD today (high confidence)
   - Meeting tomorrow where Patrick presents → prep today (medium confidence)
   - Second follow-up message → likely urgent, ~24h (medium confidence)
   - "When you get a chance" → no deadline (low / none)

   Each deadline includes:
   - explicit_deadline: ISO timestamp if stated
   - inferred_deadline: ISO timestamp if AI-estimated
   - inferred_confidence: high | medium | low
   - deadline_source: stated_in_message | planner_due_date | calendar_event | ai_inferred
   - raw_text: the original text that triggered the deadline detection

Urgency Calculation:
   4-level system based on deadline proximity + content analysis:

   🔴 CRITICAL: deadline <4h, escalation language, blocking others
   🟠 HIGH:     deadline <24h, direct request to Patrick
   🟡 MEDIUM:   deadline <72h, important but not blocking
   🟢 LOW:      no deadline, informational, FYI

   Calculation:
   - time_urgency = f(hours until effective deadline)
   - content_urgency = f(escalation language, direct mention, VIP sender, blocking)
   - final_urgency = max(time_urgency, content_urgency)

   Content signals that boost urgency (regardless of deadline):
   - "ASAP", "urgent", "blocking", "critical" → at least HIGH
   - Manager/VIP sender → boost by one level
   - 2nd+ follow-up on same topic → boost by one level
   - "Can you do this now?" → CRITICAL

Implicit To-Do Detection:
   Not every to-do is a direct "please do X." The AI looks for:
   - Questions directed at Patrick (needs a reply)
   - Decisions being made without Patrick (needs awareness/input)
   - Blocking patterns ("can't proceed until...")
   - Meeting prep signals (upcoming presentation)
   - Follow-up escalation patterns

Key functions (to implement):
   - analyze_items(raw_items: list[dict]) -> list[dict]: Main analysis entry point
   - categorize_item(item: dict) -> str: Assign category
   - extract_deadline(item: dict) -> dict: Extract/infer deadline
   - calculate_urgency(item: dict, deadline: dict) -> dict: Compute urgency level
   - generate_context_snippet(item: dict) -> str: AI summary of why it matters
   - deduplicate(todos: list[dict]) -> list[dict]: Merge duplicates across sources
"""
