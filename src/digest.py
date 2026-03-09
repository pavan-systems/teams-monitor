"""
WhatsApp digest formatter — Sends summary messages via OpenClaw message tool.

Formats to-do items into a concise WhatsApp message, sent after each collection run.
Only sends if there are new 🔴 Action Required or 🟡 Needs Attention items.

Digest Format:
   📋 Teams Monitor — 09 maart, 08:30

   🔴 CRITICAL (1)
   • Approve Q1 budget — deadline 17:00 vandaag
     📧 Contoso · John Doe
     🔗 outlook.office.com/mail/id/...

   🟠 HIGH (2)
   • Reply to product launch thread — deadline morgen 12:00
     💬 Fabrikam · Jane Smith
   • Review deployment checklist — due 12 maart
     📋 Woodgrove · Planner

   🟡 MEDIUM (3)
   • Calendar conflict at 14:00
     📅 Contoso
   • ...

   🟢 LOW (5 items, not listed)

   📊 Total: 11 items | 🖥️ Dashboard: [canvas link]

Formatting Rules:
   - No markdown tables (WhatsApp doesn't support them)
   - Use emoji for visual scanning
   - Bold with *asterisks* for emphasis
   - Keep items to 1-2 lines max
   - Include deep link for CRITICAL and HIGH items only (keep message short)
   - Group by urgency level, not category
   - Show count for LOW items but don't list them
   - Include account badge [Contoso] per item
   - Include deadline with relative time

Key functions (to implement):
   - format_digest(todos: list[dict]) -> str: Format complete digest message
   - format_item(item: dict) -> str: Format single item for WhatsApp
   - should_send(todos: list[dict]) -> bool: Check if digest is worth sending
   - send_digest(message: str, target: str): Send via OpenClaw message tool
"""
