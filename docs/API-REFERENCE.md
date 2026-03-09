# API Reference

All Microsoft Graph API endpoints used by Teams Monitor, with exact query parameters, OData filters, and response schemas.

**Base URL**: `https://graph.microsoft.com/v1.0`

**Authorization**: `Bearer {access_token}` header on every request.

---

## Mail

### List Messages (New Since Last Run)

```http
GET /me/messages
  ?$filter=receivedDateTime gt {last_timestamp}
  &$orderby=receivedDateTime desc
  &$top=50
  &$select=id,subject,bodyPreview,from,receivedDateTime,isRead,importance,hasAttachments,conversationId,internetMessageId,webLink
```

**Parameters**:

| Parameter | Value | Purpose |
|-----------|-------|---------|
| `$filter` | `receivedDateTime gt 2026-03-09T06:00:00Z` | Only messages since last run |
| `$orderby` | `receivedDateTime desc` | Newest first |
| `$top` | `50` | Page size (paginate with `@odata.nextLink`) |
| `$select` | See above | Limit response fields for performance |

**Response Schema** (relevant fields):

```json
{
  "value": [
    {
      "id": "AAMkAGI2THVSAAA=",
      "subject": "Q1 Budget Review",
      "bodyPreview": "Hi Patrick, can you approve the Q1 budget before Friday...",
      "from": {
        "emailAddress": {
          "name": "John Doe",
          "address": "john@contoso.com"
        }
      },
      "receivedDateTime": "2026-03-09T07:45:00Z",
      "isRead": false,
      "importance": "high",
      "hasAttachments": true,
      "conversationId": "AAQkAGI2...",
      "webLink": "https://outlook.office365.com/owa/?ItemID=AAMkAGI2..."
    }
  ],
  "@odata.nextLink": "https://graph.microsoft.com/v1.0/me/messages?$skip=50&..."
}
```

**Deep Link Construction**:
```
https://outlook.office.com/mail/id/{id}
```

> **Note**: The `webLink` field in the response can also be used directly, but the constructed deep link format is more predictable. The `id` is URL-safe base64 and can be used as-is.

---

### Get Message by ID

```http
GET /me/messages/{message-id}
  ?$select=id,subject,body,from,receivedDateTime,isRead,importance,hasAttachments,toRecipients,ccRecipients
```

Used when the analyzer needs the full message body (not just `bodyPreview`) for better AI analysis.

---

## Teams Chats

### List Chats

```http
GET /me/chats
  ?$expand=lastMessagePreview
  &$top=50
  &$orderby=lastMessagePreview/createdDateTime desc
  &$filter=lastMessagePreview/createdDateTime gt {last_timestamp}
```

**Parameters**:

| Parameter | Value | Purpose |
|-----------|-------|---------|
| `$expand` | `lastMessagePreview` | Include latest message inline |
| `$filter` | `lastMessagePreview/createdDateTime gt ...` | Only chats with new activity |
| `$orderby` | `lastMessagePreview/createdDateTime desc` | Most recently active first |
| `$top` | `50` | Page size |

**Response Schema**:

```json
{
  "value": [
    {
      "id": "19:abc123@thread.v2",
      "chatType": "oneOnOne",
      "topic": null,
      "tenantId": "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx",
      "lastMessagePreview": {
        "id": "1678234567890",
        "createdDateTime": "2026-03-09T07:30:00Z",
        "body": {
          "content": "Hey Patrick, can you look at the deployment?",
          "contentType": "text"
        },
        "from": {
          "user": {
            "displayName": "Jane Smith",
            "id": "user-guid"
          }
        }
      }
    }
  ]
}
```

**Deep Link Construction**:
```
https://teams.microsoft.com/l/chat/{chatId}/0?tenantId={tenantId}
```

Where `{chatId}` is the `id` field (e.g., `19:abc123@thread.v2`) — URL-encode it.

---

### List Chat Messages

```http
GET /me/chats/{chat-id}/messages
  ?$top=50
  &$orderby=createdDateTime desc
  &$filter=createdDateTime gt {last_timestamp}
```

Used to get all messages in a chat since last run (not just the last message preview).

**Response Schema**:

```json
{
  "value": [
    {
      "id": "1678234567890",
      "messageType": "message",
      "createdDateTime": "2026-03-09T07:30:00Z",
      "body": {
        "contentType": "html",
        "content": "<p>Hey Patrick, can you look at the deployment?</p>"
      },
      "from": {
        "user": {
          "displayName": "Jane Smith",
          "id": "user-guid"
        }
      },
      "attachments": [],
      "mentions": [
        {
          "id": 0,
          "mentionText": "Patrick",
          "mentioned": {
            "user": {
              "displayName": "Patrick",
              "id": "patrick-guid"
            }
          }
        }
      ]
    }
  ]
}
```

---

## Teams Channel Messages

### List User's Joined Teams

```http
GET /me/joinedTeams
  ?$select=id,displayName,description
```

**Response Schema**:

```json
{
  "value": [
    {
      "id": "team-guid",
      "displayName": "Product Team",
      "description": "Product development team"
    }
  ]
}
```

### List Channels in a Team

```http
GET /teams/{team-id}/channels
  ?$select=id,displayName,membershipType
```

### List Channel Messages (Delta)

```http
GET /teams/{team-id}/channels/{channel-id}/messages/delta
  ?$filter=lastModifiedDateTime gt {last_timestamp}
  &$top=50
```

> **Note**: The `/delta` endpoint is preferred for channel messages as it handles threading and replies. If delta is not available or returns errors, fall back to:

```http
GET /teams/{team-id}/channels/{channel-id}/messages
  ?$top=50
  &$orderby=createdDateTime desc
```

**Response Schema**:

```json
{
  "value": [
    {
      "id": "1678234567890",
      "messageType": "message",
      "createdDateTime": "2026-03-09T07:15:00Z",
      "lastModifiedDateTime": "2026-03-09T07:15:00Z",
      "body": {
        "contentType": "html",
        "content": "<p>The deployment is ready for review.</p>"
      },
      "from": {
        "user": {
          "displayName": "Bob Wilson",
          "id": "user-guid"
        }
      },
      "channelIdentity": {
        "teamId": "team-guid",
        "channelId": "channel-guid"
      },
      "mentions": [],
      "attachments": []
    }
  ]
}
```

**Deep Link Construction**:
```
https://teams.microsoft.com/l/message/{channelId}/{messageId}?tenantId={tenantId}&groupId={teamId}
```

Where:
- `{channelId}` = `channelIdentity.channelId` (URL-encode, it contains colons)
- `{messageId}` = `id`
- `{tenantId}` = from account config
- `{teamId}` = `channelIdentity.teamId`

---

## Calendar

### List Events (Upcoming + Recent)

```http
GET /me/calendar/events
  ?$filter=start/dateTime gt {last_timestamp}
  &$orderby=start/dateTime asc
  &$top=50
  &$select=id,subject,bodyPreview,start,end,organizer,attendees,location,isAllDay,isCancelled,webLink,onlineMeeting
```

**Alternative**: Use calendarView for a time window:

```http
GET /me/calendarView
  ?startDateTime={last_timestamp}
  &endDateTime={now + 48h}
  &$orderby=start/dateTime asc
  &$top=50
  &$select=id,subject,bodyPreview,start,end,organizer,attendees,location,isAllDay,isCancelled,webLink,onlineMeeting
```

**Response Schema**:

```json
{
  "value": [
    {
      "id": "AAMkAGI2...",
      "subject": "Sprint Review",
      "bodyPreview": "Agenda: 1. Demo new features...",
      "start": {
        "dateTime": "2026-03-10T13:00:00.0000000",
        "timeZone": "UTC"
      },
      "end": {
        "dateTime": "2026-03-10T14:00:00.0000000",
        "timeZone": "UTC"
      },
      "organizer": {
        "emailAddress": {
          "name": "Alice Brown",
          "address": "alice@contoso.com"
        }
      },
      "attendees": [
        {
          "emailAddress": {
            "name": "Patrick",
            "address": "patrick@contoso.com"
          },
          "status": {
            "response": "accepted"
          }
        }
      ],
      "location": {
        "displayName": "Teams Meeting"
      },
      "isAllDay": false,
      "isCancelled": false,
      "webLink": "https://outlook.office365.com/owa/?itemid=...",
      "onlineMeeting": {
        "joinUrl": "https://teams.microsoft.com/l/meetup-join/..."
      }
    }
  ]
}
```

**Deep Link Construction**:
```
https://outlook.office.com/calendar/item/{id}
```

Or use the `webLink` field directly from the response.

---

## Planner Tasks

### List My Tasks

```http
GET /me/planner/tasks
  ?$select=id,title,percentComplete,dueDateTime,createdDateTime,assignments,planId,bucketId,priority,orderHint
  &$orderby=dueDateTime asc
```

> **Note**: The Planner API does not support `$filter` on most fields. Filter client-side by `createdDateTime` or check for changes since last run by comparing with cached state.

**Response Schema**:

```json
{
  "value": [
    {
      "id": "task-guid",
      "planId": "plan-guid",
      "bucketId": "bucket-guid",
      "title": "Review deployment checklist",
      "percentComplete": 0,
      "dueDateTime": "2026-03-12T00:00:00Z",
      "createdDateTime": "2026-03-08T10:00:00Z",
      "priority": 3,
      "assignments": {
        "patrick-guid": {
          "assignedDateTime": "2026-03-08T10:00:00Z",
          "orderHint": "...",
          "assignedBy": {
            "user": {
              "displayName": "Alice Brown",
              "id": "alice-guid"
            }
          }
        }
      }
    }
  ]
}
```

**Priority Mapping**:

| Value | Meaning |
|-------|---------|
| 0, 1 | Urgent |
| 2, 3, 4 | Important |
| 5, 6, 7 | Medium |
| 8, 9, 10 | Low / Best effort |

**Deep Link Construction**:
```
https://tasks.office.com/{planId}/task/{taskId}
```

### Get Task Details

```http
GET /planner/tasks/{task-id}/details
  ?$select=description,references,checklist
```

For additional context (description, checklist items) when the AI needs more detail.

---

## User Profile

### Get My Profile

```http
GET /me
  ?$select=displayName,mail,userPrincipalName,id
```

Used during authentication to verify which account was signed in and to get the user's display name for matching mentions.

---

## Presence (Optional)

### Get My Presence

```http
GET /me/presence
```

**Response Schema**:

```json
{
  "availability": "Available",
  "activity": "InACall"
}
```

Could be used to suppress notifications during meetings (Phase 2).

---

## Common Patterns

### Pagination

All list endpoints may return `@odata.nextLink` for additional pages:

```python
def fetch_all_pages(url: str, headers: dict) -> list:
    """Fetch all pages from a paginated Graph API response."""
    results = []
    while url:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        data = response.json()
        results.extend(data.get('value', []))
        url = data.get('@odata.nextLink')
    return results
```

### Error Responses

| Status | Meaning | Action |
|--------|---------|--------|
| 400 | Bad request (malformed query) | Log error, skip endpoint |
| 401 | Token expired | Refresh token, retry once |
| 403 | Insufficient permissions | Log + alert, skip endpoint |
| 404 | Resource not found | Skip (team/chat may have been deleted) |
| 429 | Rate limited | Wait `Retry-After` seconds, retry |
| 500+ | Server error | Exponential backoff, max 3 retries |

### DateTime Handling

- Graph API uses ISO 8601 format: `2026-03-09T08:00:00Z`
- Always use UTC in API queries
- Convert to `Europe/Brussels` (CET/CEST) only for display
- The `$filter` operator for dates: `gt`, `ge`, `lt`, `le`
- Example filter: `receivedDateTime gt 2026-03-09T06:00:00Z`

### Batch Requests (Optional Optimization)

For reducing round-trips, Graph supports JSON batching:

```http
POST https://graph.microsoft.com/v1.0/$batch
Content-Type: application/json

{
  "requests": [
    {"id": "1", "method": "GET", "url": "/me/messages?$filter=...&$top=50"},
    {"id": "2", "method": "GET", "url": "/me/chats?$expand=lastMessagePreview"},
    {"id": "3", "method": "GET", "url": "/me/calendar/events?$filter=..."},
    {"id": "4", "method": "GET", "url": "/me/planner/tasks"}
  ]
}
```

Max 20 requests per batch. Can reduce 4 API calls to 1 per account, or 16 total calls to 4.
