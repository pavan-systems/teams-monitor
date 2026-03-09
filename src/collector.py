"""
Data collector — Fetches new activity from Microsoft Graph API per tenant.

For each authenticated account, queries all relevant Graph API endpoints
for activity since the last run timestamp. Collects:

- **Emails**: GET /me/messages with $filter on receivedDateTime
- **Teams Chats**: GET /me/chats with $expand=lastMessagePreview, then
  GET /me/chats/{id}/messages for chats with new activity
- **Teams Channels**: GET /me/joinedTeams → channels → messages with delta/filter
- **Calendar Events**: GET /me/calendarView for upcoming + recent events
- **Planner Tasks**: GET /me/planner/tasks (client-side filter, API doesn't support $filter)

Deep Link Generation:
   The collector generates a clickable deep link for EVERY collected item,
   using the IDs from the Graph API response + the account's tenant_id:

   - Teams channel message:
     https://teams.microsoft.com/l/message/{channelId}/{messageId}?tenantId={tenantId}&groupId={groupId}
   - Teams chat:
     https://teams.microsoft.com/l/chat/{chatId}/0?tenantId={tenantId}
   - Outlook email:
     https://outlook.office.com/mail/id/{messageId}
   - Calendar event:
     https://outlook.office.com/calendar/item/{eventId}
   - Planner task:
     https://tasks.office.com/{planId}/task/{taskId}

   Deep links are generated HERE (not in the analyzer) because the collector
   has direct access to all raw IDs needed for URL construction.

Traceability Metadata:
   Every collected item includes:
   - source.type: email | teams_chat | teams_channel | calendar | planner_task
   - source.sender: {name, email} of the author/sender
   - source.account: {name, email, tenant_id} of the account it came from
   - source.timestamp: when the item was created/received (ISO 8601 UTC)
   - source.deep_link: clickable URL to the original item

Pagination:
   All list endpoints are paginated via @odata.nextLink. The collector
   follows all pages until no nextLink is returned.

Rate Limiting:
   Implements retry with Retry-After header on HTTP 429.
   Exponential backoff (max 3 retries) on 5xx errors.

Key functions (to implement):
   - collect_account(account: dict, since: str) -> list[dict]: Collect all new activity
   - fetch_emails(token: str, since: str) -> list[dict]: Fetch new emails
   - fetch_chats(token: str, since: str) -> list[dict]: Fetch new chat messages
   - fetch_channels(token: str, since: str) -> list[dict]: Fetch new channel messages
   - fetch_events(token: str, since: str) -> list[dict]: Fetch upcoming events
   - fetch_tasks(token: str, since: str) -> list[dict]: Fetch planner tasks
   - build_deep_link(source_type: str, ids: dict, tenant_id: str) -> str: Construct deep link
"""
