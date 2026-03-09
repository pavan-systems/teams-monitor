# Teams Monitor

> Multi-tenant Microsoft 365 activity monitor & to-do generator

Teams Monitor watches activity across **4 Microsoft 365 tenants** and uses AI to generate actionable to-do items. It runs 4x/day via cron, fetches all new activity since the last run, and delivers results through a web dashboard and WhatsApp digest.

## Key Features

- **Multi-tenant**: One Azure AD app registration, four accounts (works without admin consent on other tenants)
- **AI-powered triage**: Automatically categorizes items as 🔴 Action Required, 🟡 Needs Attention, or 🟢 FYI
- **Smart urgency**: 4-level urgency system (🔴 CRITICAL → 🟢 LOW) based on deadline proximity + content analysis, with auto-escalation as deadlines approach
- **Deadline intelligence**: Extracts explicit deadlines from messages, calendar events, and Planner tasks — plus AI-inferred deadlines with confidence levels
- **Full traceability**: Every to-do includes source type, sender, account/tenant, timestamp, deep link to the original item, and an AI-generated context snippet — click any item to jump straight to the source
- **Delegated permissions**: Uses device code flow + refresh tokens — no admin consent needed on guest tenants
- **Dual output**: Interactive Canvas dashboard + WhatsApp summary digest

## Architecture

```
Microsoft Graph API (4 tenants)
        │
        ▼
┌─────────────────────────┐
│   Collection Script      │  Python + MSAL
│   - Auth via refresh     │  Fetches new data since last timestamp
│     tokens               │  Generates deep links per item
│   - Per-tenant fetch     │  Stores raw activity with full metadata
└───────────┬─────────────┘
            ▼
┌─────────────────────────┐
│   Analysis Engine        │  OpenClaw subagent (AI)
│   - Content interpret.   │  Reads raw activity
│   - Categorize items     │  Generates to-dos with:
│   - Extract implicit     │    • Source type & sender
│     action items         │    • Account/tenant badge
│                          │    • Clickable deep link
│                          │    • Context snippet
└───────────┬─────────────┘
            ▼
┌─────────────────────────┐
│   Persistence Layer      │  JSON files
│   - todos.json           │  Active items (with metadata)
│   - archive.json         │  Completed items
│   - state.json           │  Last-run timestamps per account
└───────────┬─────────────┘
            ▼
┌─────────────────────────┐
│   Output                 │
│   ├── Canvas Dashboard   │  HTML + JS, interactive
│   │   (source icons,     │  checkboxes, deep links,
│   │    account badges)   │  account filter
│   └── WhatsApp Digest    │  Summary via OpenClaw
└─────────────────────────┘
```

## Token Flow

```
Initial Setup (once per account):
  Device Code Flow → User logs in at microsoft.com/devicelogin
  → Access Token + Refresh Token stored locally

Ongoing (automated, 4x/day):
  Refresh Token → New Access Token (1h) + New Refresh Token
  
Failure:
  Refresh fails → WhatsApp alert to Patrick → Manual re-auth needed
```

## Quick Start

1. **Register Azure AD app** — See [docs/SETUP.md](docs/SETUP.md)
2. **Configure accounts** — Copy `config/config.example.json` → `config/config.json`
3. **Authenticate** — Run device code flow for each account
4. **Schedule** — Set up OpenClaw cron (4x/day)
5. **Monitor** — Check Canvas dashboard or WhatsApp digest

## Documentation

| Document | Description |
|----------|-------------|
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | Technical architecture, data model, deep link formats |
| [SETUP.md](docs/SETUP.md) | Step-by-step setup guide |
| [API-REFERENCE.md](docs/API-REFERENCE.md) | All Graph API endpoints, filters, response schemas |
| [TODO-CATEGORIES.md](docs/TODO-CATEGORIES.md) | To-do categorization rules, item schema with metadata |

## Project Structure

```
teams-monitor/
├── src/
│   ├── __init__.py
│   ├── main.py          # Entry point, orchestration
│   ├── auth.py          # MSAL authentication, token management
│   ├── collector.py     # Graph API data collection + deep link generation
│   ├── analyzer.py      # AI content analysis, to-do generation
│   ├── state.py         # Persistence (state.json, todos.json)
│   ├── dashboard.py     # Canvas HTML generation
│   ├── digest.py        # WhatsApp digest formatting
│   └── config.py        # Configuration management
├── config/
│   ├── config.example.json
│   └── .gitignore
├── tests/
│   ├── __init__.py
│   ├── test_auth.py
│   └── test_collector.py
├── docs/
│   ├── ARCHITECTURE.md
│   ├── SETUP.md
│   ├── API-REFERENCE.md
│   └── TODO-CATEGORIES.md
├── requirements.txt
└── .gitignore
```

## Security Considerations

- **Tokens are never committed to git** — `tokens/` and `config/config.json` are in `.gitignore`
- **Delegated permissions only** — the app can only access what the signed-in user can access
- **Refresh tokens** are stored locally on the OpenClaw host, encrypted at rest by the OS
- **No client secret needed** — public client (device code flow) doesn't require a secret
- **Token rotation** — each refresh produces a new refresh token, old one is invalidated

## Limitations & Known Issues

- **Refresh token lifetime**: 90 days max. If no run happens in 90 days, re-auth is needed
- **Rate limiting**: Graph API has per-tenant throttling. 4x/day is well within limits
- **Channel messages**: `ChannelMessage.Read.All` requires the user to be a member of the team
- **No real-time**: This is a polling solution (4x/day), not real-time webhooks. Phase 2 will add proactive WhatsApp alerts for escalating items
- **Delegated scope**: Can only see what the authenticated user has access to — no org-wide sweep

## License

Private project — Pavan Systems.
