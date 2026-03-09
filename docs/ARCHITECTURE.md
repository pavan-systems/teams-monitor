# Architecture

## Overview

Teams Monitor is a Python-based polling system that collects activity from 4 Microsoft 365 tenants via the Microsoft Graph API, uses AI to interpret and prioritize the activity, and outputs actionable to-do items with full traceability metadata.

## Multi-Tenant App Registration

### Why One App Registration Works

Azure AD supports **multi-tenant app registrations**. A single app registered in Tenant A can authenticate users from Tenants B, C, and D — provided:

1. The app is registered as **multi-tenant** (not single-tenant)
2. It uses **delegated permissions** (not application permissions)
3. The user themselves can consent to the requested scopes (no admin consent needed)
4. The OAuth flow supports user-driven authentication (device code flow)

### App Registration Setup

**Azure Portal → Azure Active Directory → App registrations → New registration**

| Setting | Value |
|---------|-------|
| Name | `Teams Monitor` |
| Supported account types | **Accounts in any organizational directory (Any Azure AD directory - Multitenant)** |
| Redirect URI | Leave blank (device code flow doesn't need one) |
| Platform | **Mobile and desktop applications** |

After creation:

1. Go to **Authentication** → Add platform → **Mobile and desktop applications**
2. Check `https://login.microsoftonline.com/common/oauth2/nativeclient`
3. Enable **Allow public client flows** → **Yes** (required for device code flow)
4. Go to **API permissions** → Add permissions → Microsoft Graph → **Delegated permissions**

### Required Delegated Permissions

| Permission | Purpose | Admin Consent Required |
|-----------|---------|----------------------|
| `Mail.Read` | Read email content and metadata | No |
| `Mail.ReadBasic` | Read email metadata (headers, no body) | No |
| `Chat.Read` | Read Teams 1:1 and group chat messages | No |
| `ChannelMessage.Read.All` | Read Teams channel messages | No |
| `Calendars.Read` | Read calendar events | No |
| `Tasks.Read` | Read Planner tasks | No |
| `User.Read` | Basic user profile (display name, email) | No |
| `Presence.Read` | Online/offline status (optional) | No |
| `offline_access` | Enables refresh tokens | No |

> **Critical**: All scopes use **delegated** permissions, not application permissions. This means the app acts on behalf of the signed-in user and can only see what that user can see. No admin consent is needed — the user can consent themselves.

## OAuth2 Flows

### Device Code Flow (Initial Authentication)

Used once per account to obtain the initial token pair.

```
┌──────────┐                    ┌──────────────┐                ┌──────────┐
│  Script  │                    │  Azure AD    │                │  User    │
│          │                    │  /common     │                │ (browser)│
└────┬─────┘                    └──────┬───────┘                └────┬─────┘
     │                                 │                             │
     │  POST /devicecode               │                             │
     │  (client_id, scope)             │                             │
     │────────────────────────►        │                             │
     │                                 │                             │
     │  device_code + user_code        │                             │
     │  + verification_uri             │                             │
     │◄────────────────────────        │                             │
     │                                 │                             │
     │  Display: "Go to                │                             │
     │  microsoft.com/devicelogin      │                             │
     │  and enter code: ABCD-EFGH"     │                             │
     │─────────────────────────────────────────────────────────►     │
     │                                 │                             │
     │                                 │      User enters code       │
     │                                 │◄────────────────────────    │
     │                                 │                             │
     │                                 │      User signs in +        │
     │                                 │      consents to scopes     │
     │                                 │◄────────────────────────    │
     │                                 │                             │
     │  Poll: POST /token              │                             │
     │  (device_code, grant_type=      │                             │
     │   device_code)                  │                             │
     │────────────────────────►        │                             │
     │                                 │                             │
     │  access_token +                 │                             │
     │  refresh_token                  │                             │
     │◄────────────────────────        │                             │
     │                                 │                             │
```

**Key endpoint**: `https://login.microsoftonline.com/common/oauth2/v2.0/devicecode`

The `/common` authority is used because the app is multi-tenant. Azure AD routes the user to their own tenant's login page.

### Refresh Token Flow (Ongoing, Automated)

Used 4x/day by the cron job. No user interaction needed.

```
Script                          Azure AD
  │                                │
  │  POST /token                   │
  │  grant_type=refresh_token      │
  │  refresh_token=<stored_token>  │
  │  client_id=<app_id>            │
  │  scope=<same scopes>           │
  │────────────────────────►       │
  │                                │
  │  new access_token (1h) +       │
  │  new refresh_token             │
  │◄────────────────────────       │
  │                                │
  │  Store new refresh_token       │
  │  (old one is invalidated)      │
  │                                │
```

**Token lifetimes**:
- Access token: ~1 hour (configurable by tenant policy)
- Refresh token: up to 90 days (rolling — each use extends the window)

### Token Failure & Recovery

```
Refresh attempt fails (expired/revoked)
        │
        ▼
  Log error with tenant details
        │
        ▼
  Send WhatsApp alert to Patrick:
  "⚠️ Token expired for account [name] on tenant [id].
   Re-authenticate: python src/main.py --auth --account [name]"
        │
        ▼
  Skip this account for current run
  Continue with remaining accounts
```

## Data Model

### To-Do Item Schema

Every to-do item carries full traceability metadata so Patrick can always trace back to the source:

```json
{
  "id": "uuid-v4",
  "category": "action_required | needs_attention | fyi",
  "title": "AI-generated summary title",
  "context_snippet": "Brief AI explanation of why this needs attention",
  
  "source": {
    "type": "email | teams_chat | teams_channel | calendar | planner_task",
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
    "deep_link": "https://teams.microsoft.com/l/message/..."
  },

  "deadline": {
    "explicit": "2026-03-13T17:00:00Z",
    "inferred": "2026-03-12T09:00:00Z",
    "inferred_confidence": "high | medium | low",
    "source": "stated_in_message | planner_due_date | calendar_event | ai_inferred",
    "raw_text": "before Friday EOD"
  },

  "urgency": {
    "level": "critical | high | medium | low",
    "emoji": "🔴 | 🟠 | 🟡 | 🟢",
    "reason": "Deadline in 3h, direct approval request",
    "auto_escalated": false,
    "previous_level": null,
    "escalated_at": null
  },
  
  "status": "open | completed | dismissed",
  "created_at": "2026-03-09T08:30:00Z",
  "completed_at": null,
  "run_id": "2026-03-09T08:00:00Z"
}
```

### Deep Link Formats

Each source type generates a clickable URL that opens the original item directly:

| Source Type | Deep Link Format |
|-------------|-----------------|
| Teams channel message | `https://teams.microsoft.com/l/message/{channelId}/{messageId}?tenantId={tenantId}&groupId={groupId}` |
| Teams chat message | `https://teams.microsoft.com/l/chat/{chatId}/0?tenantId={tenantId}` |
| Outlook email | `https://outlook.office.com/mail/id/{messageId}` |
| Calendar event | `https://outlook.office.com/calendar/item/{eventId}` |
| Planner task | `https://tasks.office.com/{planId}/task/{taskId}` |

**Deep link generation** happens in the collector phase (not the analyzer), because the collector has access to all the raw IDs needed to construct the URLs. The `tenant_id` is always included for Teams links to ensure the correct tenant context opens.

### Raw Activity Schema

Before AI analysis, the collector stores raw activity:

```json
{
  "run_id": "2026-03-09T08:00:00Z",
  "account": "contoso",
  "tenant_id": "xxx",
  "items": [
    {
      "type": "email",
      "id": "AAMkAGI2...",
      "from": {"name": "John", "email": "john@contoso.com"},
      "subject": "Q1 Budget Review",
      "body_preview": "Hi Patrick, can you approve...",
      "received_at": "2026-03-09T07:45:00Z",
      "deep_link": "https://outlook.office.com/mail/id/AAMkAGI2...",
      "is_read": false,
      "importance": "high",
      "has_attachments": true
    }
  ]
}
```

### State Schema

```json
{
  "accounts": {
    "contoso": {
      "last_run": "2026-03-09T08:00:00Z",
      "last_email": "2026-03-09T07:30:00Z",
      "last_chat": "2026-03-09T07:30:00Z",
      "last_channel": "2026-03-09T07:30:00Z",
      "last_calendar": "2026-03-09T07:30:00Z",
      "last_planner": "2026-03-09T07:30:00Z",
      "token_status": "valid",
      "token_last_refresh": "2026-03-09T08:00:00Z"
    }
  },
  "last_global_run": "2026-03-09T08:00:00Z"
}
```

## Data Collection Pipeline

### Execution Flow

```
main.py (entry point)
    │
    ├── Load config.json
    ├── Load state.json (last timestamps)
    │
    ├── For each account in config:
    │   │
    │   ├── auth.py: Refresh access token
    │   │   └── On failure: alert + skip account
    │   │
    │   ├── collector.py: Fetch new activity
    │   │   ├── GET /me/messages?$filter=receivedDateTime gt {last_email}
    │   │   ├── GET /me/chats + /me/chats/{id}/messages
    │   │   ├── GET /teams/{id}/channels/{id}/messages?$filter=...
    │   │   ├── GET /me/calendar/events?$filter=start/dateTime gt {last_calendar}
    │   │   ├── GET /me/planner/tasks
    │   │   └── Generate deep links for each item
    │   │
    │   └── state.py: Update last timestamps
    │
    ├── analyzer.py: AI analysis of all collected items
    │   ├── Categorize each item (🔴🟡🟢)
    │   ├── Generate title + context snippet
    │   ├── Detect implicit to-dos
    │   └── Deduplicate across accounts
    │
    ├── state.py: Save to-dos to todos.json
    │
    ├── dashboard.py: Generate Canvas HTML
    │   └── Source icons, account badges, clickable deep links
    │
    └── digest.py: Send WhatsApp summary
```

### Graph API Pagination

All list endpoints use `@odata.nextLink` for pagination:

```python
def fetch_all_pages(url, headers):
    results = []
    while url:
        response = requests.get(url, headers=headers)
        data = response.json()
        results.extend(data.get('value', []))
        url = data.get('@odata.nextLink')
    return results
```

### Rate Limiting

Microsoft Graph enforces per-tenant throttling:
- **429 Too Many Requests**: Back off using the `Retry-After` header
- With 4 accounts across potentially 4 tenants, and only 4 runs/day, throttling is extremely unlikely
- Implemented as exponential backoff with max 3 retries

## AI Analysis Pipeline

The analyzer runs as an OpenClaw subagent with access to the raw activity data:

```
Raw activity items (all accounts)
        │
        ▼
┌─────────────────────────────┐
│  Context Building           │
│  - Group by account/type    │
│  - Include conversation     │
│    threading context        │
│  - Flag unread / high       │
│    importance items         │
└───────────┬─────────────────┘
            ▼
┌─────────────────────────────┐
│  AI Interpretation          │
│  - Is this actionable?      │
│  - Is Patrick mentioned?    │
│  - Is there a deadline?     │
│  - Is there a question      │
│    directed at Patrick?     │
│  - Is a decision being made │
│    that affects Patrick?    │
└───────────┬─────────────────┘
            ▼
┌─────────────────────────────┐
│  Deadline Extraction        │
│  - Parse explicit dates     │
│    from message text        │
│  - Map Planner dueDateTime  │
│  - Map calendar event time  │
│  - AI-infer implicit        │
│    deadlines + confidence   │
└───────────┬─────────────────┘
            ▼
┌─────────────────────────────┐
│  To-Do Generation           │
│  - Assign category          │
│  - Calculate urgency level  │
│    (deadline proximity +    │
│     content analysis)       │
│  - Write human-readable     │
│    title                    │
│  - Write context snippet    │
│  - Preserve all source      │
│    metadata + deep link     │
│  - Deduplicate (same thread │
│    across accounts)         │
└─────────────────────────────┘
```

## Canvas Dashboard Design

The dashboard renders as an interactive HTML page with:

```
┌──────────────────────────────────────────────────────┐
│  Teams Monitor Dashboard                    [Filter] │
│  Last run: 2026-03-09 08:30 CET                     │
│                                                      │
│  ── 🔴 Action Required (3) ─────────────────────── │
│                                                      │
│  ☐ 📧 [Contoso] 🔴 Approve Q1 budget               │
│    From: John Doe · 08:15 · ⏰ deadline: today 17:00│
│    "Needs your sign-off before EOD Friday"           │
│    🔗 Open in Outlook                                │
│                                                      │
│  ☐ 💬 [Fabrikam] 🟠 Reply to product launch thread  │
│    From: Jane Smith · 07:45 · ⏰ ~morgen 12:00 (AI) │
│    "Direct question about timeline in                │
│    #product-launches"                                │
│    🔗 Open in Teams                                  │
│                                                      │
│  ── 🟡 Needs Attention (5) ────────────────────── │
│                                                      │
│  ☐ 📅 [Contoso] 🟡 Calendar conflict at 14:00      │
│    "Sprint Review overlaps with Client Call"         │
│    ⏰ today 14:00                                    │
│    🔗 Open in Calendar                               │
│                                                      │
│  ── 🟢 FYI (12) ─────────────────────────────────── │
│  ...                                                 │
└──────────────────────────────────────────────────────┘

Icons: 📧 Email  💬 Teams Chat  📢 Teams Channel  📅 Calendar  📋 Planner
Account badges: [Contoso] [Fabrikam] [Woodgrove] [Tailspin]
```

## Cron Scheduling

Runs via OpenClaw cron, 4x/day:

| Time (CET) | Purpose |
|-------------|---------|
| 07:00 | Morning briefing — catch overnight activity |
| 10:30 | Mid-morning — catch early responses |
| 14:00 | After lunch — catch morning threads |
| 17:30 | End of day — final sweep |

Each run:
1. Fetches activity since last run timestamp
2. Analyzes and categorizes
3. Updates Canvas dashboard
4. Sends WhatsApp digest (only if new 🔴 or 🟡 items)

## Error Handling & Alerting

| Error | Action |
|-------|--------|
| Token refresh fails | WhatsApp alert + skip account + continue others |
| Graph API 429 | Retry with `Retry-After` header (max 3 retries) |
| Graph API 5xx | Retry with exponential backoff (max 3 retries) |
| Graph API 403 | Log permission error + WhatsApp alert |
| Network failure | Retry once, then skip + alert |
| AI analysis fails | Fall back to rule-based categorization |
| State file corrupt | Rebuild from last known good backup |

## Urgency System

### Urgency Levels

| Level | Emoji | Criteria |
|-------|-------|----------|
| CRITICAL | 🔴 | Deadline <4h away, escalation language, blocking others |
| HIGH | 🟠 | Deadline <24h away, direct request to Patrick |
| MEDIUM | 🟡 | Deadline <72h away, important but not blocking |
| LOW | 🟢 | No deadline, informational, FYI |

### Urgency Calculation

Urgency is computed from two inputs:

1. **Deadline proximity** — the effective deadline (explicit if present, otherwise inferred) compared to current time
2. **Content analysis** — AI assessment of blocking language, escalation tone, direct requests

The higher of the two signals wins. For example, an email with no deadline but containing "this is blocking the release" gets at least HIGH urgency.

### Auto-Escalation

On every run, the state manager recalculates urgency for all open items:

```
For each open to-do with a deadline:
  time_remaining = deadline - now()
  
  if time_remaining < 4h  → CRITICAL
  if time_remaining < 24h → HIGH
  if time_remaining < 72h → MEDIUM
  else                    → keep current level (never downgrade)

  if new_level > current_level:
    record escalation (previous_level, escalated_at)
    update level
```

Urgency **never auto-downgrades** — if an item was manually or contextually set to HIGH, it stays HIGH even if the deadline math says MEDIUM.

### Deadline Extraction

The analyzer extracts deadlines from multiple signals:

| Signal | Source | Example |
|--------|--------|---------|
| Explicit text | Email/chat body | "Please review before Friday" |
| Planner due date | `dueDateTime` field | `2026-03-13T00:00:00Z` |
| Calendar event | `start.dateTime` field | Meeting at 14:00 = prep by 13:00 |
| Reply expectation | AI-inferred | "Can you confirm today?" → EOD today |
| Meeting prep | AI-inferred | Meeting tomorrow → prep today (medium confidence) |
| Escalation pattern | AI-inferred | 2nd follow-up → likely urgent (high confidence) |

---

## Phase 2: Proactive Alerts (Planned)

> **Status**: Documented for future implementation. Not in initial release.

### Concept

Instead of only generating to-dos during the 4x/day collection runs, Phase 2 adds a continuous urgency monitoring loop that proactively pushes alerts when items escalate.

### Trigger System

```
┌─────────────────────────────┐
│  Urgency Monitor            │  Runs every 30 min via cron
│  (separate from collector)  │  or heartbeat check
│                             │
│  1. Load open todos.json    │
│  2. Recalculate urgency     │
│     for all items           │
│  3. Detect escalations      │
│  4. Fire triggers           │
└───────────┬─────────────────┘
            │
            ▼
┌─────────────────────────────┐
│  Trigger Rules              │
│                             │
│  • Item → CRITICAL          │
│    → Immediate WhatsApp     │
│      push notification      │
│                             │
│  • Item → HIGH              │
│    → WhatsApp alert if      │
│      within working hours   │
│                             │
│  • Approaching deadline     │
│    → Configurable threshold │
│      alerts (2h, 1h, 30m)  │
│                             │
│  • Morning summary (07:00)  │
│    → All open items sorted  │
│      by urgency, deadlines  │
│      first                  │
└─────────────────────────────┘
```

### Configurable Thresholds

```json
{
  "alerts": {
    "critical_immediate": true,
    "high_during_hours": true,
    "working_hours": {"start": "08:00", "end": "18:00"},
    "deadline_warnings": ["2h", "1h", "30m"],
    "morning_summary": "07:00",
    "quiet_hours": {"start": "22:00", "end": "07:00"},
    "quiet_hours_override_critical": true
  }
}
```

### Morning Summary Format (WhatsApp)

```
☀️ Teams Monitor — Morning Briefing
9 maart 2026, 07:00

🔴 CRITICAL (1)
• Approve Q1 budget — deadline 09:00 vandaag
  📧 Contoso · John Doe
  🔗 outlook.office.com/mail/id/...

🟠 HIGH (3)
• Reply to product launch thread — deadline morgen 12:00
  💬 Fabrikam · Jane Smith
  🔗 teams.microsoft.com/l/chat/...
• ...

🟡 MEDIUM (5)
• ...

📊 Total: 9 open items, 1 approaching deadline
```

### Implementation Notes

- The urgency monitor is stateless — it reads `todos.json` and current time, recalculates, writes back
- Alert deduplication: track `last_alerted_at` per item to avoid repeated notifications
- Uses OpenClaw's existing WhatsApp message tool for delivery
- Could integrate with OpenClaw heartbeat for the monitoring loop instead of separate cron

---

## Security Considerations

- **Token storage**: Refresh tokens stored in `tokens/` directory, excluded from git via `.gitignore`
- **No client secret**: Device code flow uses a public client — no secret to leak
- **Delegated access only**: The app can never see more than what the authenticated user can see
- **No data exfiltration**: All processing happens locally on the OpenClaw host
- **Audit trail**: Every run is logged with timestamps and item counts in `state.json`
- **Principle of least privilege**: Only `Read` scopes are requested — no `ReadWrite`, no `Send`
