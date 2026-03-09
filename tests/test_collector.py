"""
Tests for data collector module.

Planned tests:
- test_email_collection: Mock Graph API /me/messages response, verify parsing
- test_chat_collection: Mock /me/chats response with lastMessagePreview
- test_channel_collection: Mock /teams/{id}/channels/{id}/messages
- test_calendar_collection: Mock /me/calendarView response
- test_planner_collection: Mock /me/planner/tasks response
- test_pagination: Verify @odata.nextLink is followed
- test_rate_limiting: Mock 429 response, verify retry with Retry-After
- test_deep_link_email: Verify deep link format for emails
- test_deep_link_teams_chat: Verify deep link format for Teams chats
- test_deep_link_teams_channel: Verify deep link format for channel messages
- test_deep_link_calendar: Verify deep link format for calendar events
- test_deep_link_planner: Verify deep link format for Planner tasks
- test_timestamp_filter: Verify $filter uses correct last-run timestamp
- test_metadata_completeness: Verify all traceability fields are populated
"""
