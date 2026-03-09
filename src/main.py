"""
Entry point — Orchestrates the Teams Monitor pipeline.

Usage:
   python src/main.py --auth --account <name>    # Device code flow for one account
   python src/main.py --run                       # Full collection + analysis run
   python src/main.py --run --verbose             # With detailed logging
   python src/main.py --status                    # Show state summary
   python src/main.py --escalate                  # Re-check urgency levels only

Pipeline (--run):
   1. Load configuration (config.py)
   2. Load state — last-run timestamps (state.py)
   3. Escalate urgencies — recalculate for all open items based on current time (state.py)
   4. For each account:
      a. Refresh access token (auth.py)
         - On failure: log error, send WhatsApp alert, skip account
      b. Collect new activity since last timestamp (collector.py)
         - Emails, chats, channels, calendar, planner
         - Generate deep links for every item
      c. Update last-run timestamps (state.py)
   5. Analyze all collected items with AI (analyzer.py)
      - Categorize (Action Required / Needs Attention / FYI)
      - Extract/infer deadlines
      - Calculate urgency levels
      - Generate context snippets
      - Deduplicate across accounts
   6. Save new to-do items (state.py)
   7. Generate Canvas dashboard (dashboard.py)
   8. Send WhatsApp digest if new items warrant it (digest.py)
   9. Log run summary

Key functions (to implement):
   - main(): Parse args, dispatch to auth/run/status/escalate
   - run(): Execute full pipeline
   - auth(account_name: str): Interactive device code flow
   - status(): Print state summary
   - escalate(): Urgency-only recalculation (no collection)
"""

if __name__ == "__main__":
    pass  # TODO: implement CLI with argparse
