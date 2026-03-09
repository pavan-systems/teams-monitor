# To-Do Categories & Item Schema

How Teams Monitor categorizes, prioritizes, and structures to-do items.

## Category System

### 🔴 Action Required

Items that need Patrick to **do something**. These have a clear action and often a deadline.

**Triggers**:
- Direct request to Patrick ("Can you review...", "Please approve...")
- Approval workflows waiting on Patrick
- Deadline approaching (<24h) on an assigned task
- Unanswered question directed at Patrick (>4h old)
- Escalation language ("urgent", "ASAP", "blocking")
- Meeting where Patrick is presenter/organizer and needs prep

**Examples**:
| Source | Item | Why Action Required |
|--------|------|-------------------|
| 📧 Email | "Approve Q1 budget before Friday" | Direct request + explicit deadline |
| 💬 Teams Chat | "@Patrick can you deploy the fix?" | Direct mention + request |
| 📋 Planner | "Review deployment checklist" (due tomorrow) | Assigned task approaching deadline |
| 📅 Calendar | "Client presentation" (in 2 hours, Patrick presenting) | Needs preparation |

---

### 🟡 Needs Attention

Items that Patrick should **be aware of** and may need to act on. Not a direct request, but ignoring them could cause problems.

**Triggers**:
- Discussion about Patrick's projects where decisions are being made
- Calendar conflicts (overlapping meetings)
- Replies in threads Patrick participated in
- Changes to shared documents/plans Patrick owns
- FYI messages that expect acknowledgment ("Letting you know that...")
- Messages from VIPs (manager, key stakeholders)

**Examples**:
| Source | Item | Why Needs Attention |
|--------|------|-------------------|
| 📢 Teams Channel | Discussion in #architecture about API redesign | Patrick owns the API |
| 📅 Calendar | Sprint Review overlaps with Client Call at 14:00 | Calendar conflict |
| 💬 Teams Chat | Manager shared a document "FY27 Planning" | VIP + likely needs review |
| 📧 Email | Reply-all thread about budget reallocation | Patrick's department affected |

---

### 🟢 FYI

Informational items. No action expected, but good to know.

**Triggers**:
- General announcements in channels Patrick follows
- Completed items by others (task marked done, PR merged)
- Meeting notes/summaries shared
- Status updates on projects
- Non-urgent newsletters or automated notifications

**Examples**:
| Source | Item | Why FYI |
|--------|------|---------|
| 📢 Teams Channel | "Sprint 23 completed — release notes attached" | Status update, no action |
| 📧 Email | Weekly digest from Jira | Automated, informational |
| 💬 Teams Chat | "FYI: server migration completed" | Informational, no response needed |
| 📋 Planner | Colleague completed "Update documentation" | Progress update |

---

## Urgency System

Orthogonal to categories — urgency is about **when**, categories are about **what**.

### Urgency Levels

| Level | Emoji | Criteria | Auto-Escalation Threshold |
|-------|-------|----------|--------------------------|
| CRITICAL | 🔴 | Deadline <4h, escalation, blocking others | — |
| HIGH | 🟠 | Deadline <24h, direct request to Patrick | Escalates to CRITICAL at <4h |
| MEDIUM | 🟡 | Deadline <72h, important but not blocking | Escalates to HIGH at <24h |
| LOW | 🟢 | No deadline, informational, FYI | Escalates to MEDIUM at <72h (if deadline exists) |

### Urgency × Category Matrix

| | 🔴 Action Required | 🟡 Needs Attention | 🟢 FYI |
|---|---|---|---|
| 🔴 CRITICAL | Approve budget (due in 2h) | Calendar conflict (meeting in 1h) | Rare |
| 🟠 HIGH | Reply to direct question (due today) | Decision being made (meeting tomorrow) | Rare |
| 🟡 MEDIUM | Review PR (due this week) | Thread about your project | Rare |
| 🟢 LOW | Task assigned (no deadline) | General discussion | Status update |

### Urgency Calculation Logic

```python
def calculate_urgency(item):
    """
    Calculate urgency from deadline proximity + content signals.
    The higher of the two signals wins.
    """
    deadline = item.deadline.explicit or item.deadline.inferred
    content_urgency = analyze_content_urgency(item)
    
    if deadline:
        hours_remaining = (deadline - now()).total_seconds() / 3600
        
        if hours_remaining < 4:
            time_urgency = "critical"
        elif hours_remaining < 24:
            time_urgency = "high"
        elif hours_remaining < 72:
            time_urgency = "medium"
        else:
            time_urgency = "low"
    else:
        time_urgency = "low"
    
    # Content signals can boost but never reduce urgency
    # e.g., "ASAP" language = at least HIGH even without deadline
    return max(time_urgency, content_urgency)
```

### Auto-Escalation

On every run (4x/day), all open items are re-evaluated:

1. Recalculate urgency based on current time vs deadline
2. If new urgency > current urgency → escalate
3. Record: `previous_level`, `escalated_at`
4. **Never auto-downgrade** — manual or contextual urgency is preserved
5. Phase 2: Trigger WhatsApp alert on escalation to CRITICAL

---

## Deadline Intelligence

### Deadline Fields

Every to-do carries structured deadline data:

| Field | Type | Description |
|-------|------|-------------|
| `explicit_deadline` | ISO timestamp or null | Deadline explicitly stated in source |
| `inferred_deadline` | ISO timestamp or null | AI-estimated deadline from context |
| `inferred_confidence` | `high` / `medium` / `low` | How sure the AI is about the inference |
| `deadline_source` | enum | How the deadline was determined |

### Deadline Sources

| Source | Example | Confidence |
|--------|---------|------------|
| `stated_in_message` | "Please reply before Friday 17:00" | Explicit |
| `planner_due_date` | `dueDateTime: 2026-03-12T00:00:00Z` | Explicit |
| `calendar_event` | Meeting at 14:00 → prep by 13:00 | Explicit (event) / Inferred (prep) |
| `ai_inferred` | "Can you confirm today?" → EOD today | High confidence |
| `ai_inferred` | 2nd follow-up message → likely urgent | Medium confidence |
| `ai_inferred` | Meeting tomorrow → should prep today | Medium confidence |
| `ai_inferred` | General request, no time pressure | Low confidence |

### Inference Examples

| Message | Explicit | Inferred | Confidence |
|---------|----------|----------|------------|
| "Approve before EOD Friday" | 2026-03-13T17:00:00Z | — | — |
| "Can you take a look when you get a chance?" | null | null | — |
| "We need this for the Monday standup" | null | 2026-03-09T09:00:00Z | high |
| "I'll follow up next week if I haven't heard back" | null | 2026-03-13T09:00:00Z | medium |
| Meeting invite for tomorrow 10:00 with Patrick presenting | 2026-03-10T10:00:00Z | 2026-03-09T17:00:00Z (prep) | medium |

---

## Complete Item Schema

The full JSON schema for a to-do item, including all metadata:

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  
  "category": "action_required",
  "title": "Approve Q1 budget — John Doe waiting for sign-off",
  "context_snippet": "John sent the Q1 budget spreadsheet for your approval. He mentioned the finance team needs it submitted by Friday EOD for the board meeting next week.",
  
  "source": {
    "type": "email",
    "sender": {
      "name": "John Doe",
      "email": "john@contoso.com"
    },
    "account": {
      "name": "Contoso",
      "email": "patrick@contoso.com",
      "tenant_id": "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
    },
    "timestamp": "2026-03-09T08:15:00Z",
    "deep_link": "https://outlook.office.com/mail/id/AAMkAGI2THVSAAA="
  },
  
  "deadline": {
    "explicit": "2026-03-13T17:00:00Z",
    "inferred": null,
    "inferred_confidence": null,
    "source": "stated_in_message",
    "raw_text": "before Friday EOD"
  },
  
  "urgency": {
    "level": "high",
    "emoji": "🟠",
    "reason": "Explicit deadline in 4 days, direct approval request from colleague",
    "auto_escalated": false,
    "previous_level": null,
    "escalated_at": null
  },
  
  "status": "open",
  "created_at": "2026-03-09T08:30:00Z",
  "completed_at": null,
  "dismissed_at": null,
  "run_id": "2026-03-09T08:00:00Z"
}
```

---

## How AI Interprets "Implicit" To-Dos

Not everything is a direct "Patrick, please do X." The AI looks for:

### Implicit Action Patterns

| Pattern | Example | Generated To-Do |
|---------|---------|----------------|
| **Question directed at Patrick** | "Patrick, what do you think about the new design?" | 🔴 Reply to design question |
| **Decision being made without Patrick** | "Let's go with option B unless someone objects" | 🟡 Review: team choosing option B for [project] |
| **Blocking language** | "We can't proceed until the API spec is finalized" (Patrick owns API) | 🔴 Finalize API spec — blocking deployment |
| **Deadline mention in thread** | "The client wants this by March 15th" (Patrick is in the thread) | 🟡 Client deadline March 15 for [project] |
| **Follow-up pattern** | Second message in 24h: "Just checking in on this..." | 🟠 Escalation: [person] following up on [topic] |
| **Meeting prep signals** | Calendar event tomorrow where Patrick presents | 🟡 Prepare for [meeting] tomorrow |
| **@mention in channel** | "@Patrick FYI the staging env is down" | 🟡 Staging environment down (you were notified) |

### Deduplication

The AI deduplicates across:
- **Same thread, multiple messages**: Group into one to-do for the thread, not per message
- **Same topic, multiple accounts**: If the same discussion appears in email AND Teams, create one to-do with both sources
- **Repeat notifications**: Planner task assignment + email notification about same task = one to-do
