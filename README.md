# TicketPilotChatBOT

A Python support ticket triage script built with the `google-genai` SDK that uses function calling (tools) to look up orders and customers, classify tickets, check refund eligibility, escalate tricky cases to a human, and draft short replies from local JSON files.

---

## Overview

`TicketPilotChatBOT` runs batch ticket triage using `gemini-3.5-flash-lite` (`order_tool_pattern`) with local lookup and triage helpers:
- **`lookup_order_status(order_id)`**: Checks an order ID (case-insensitive, e.g., `ORDER-003`) in `orders.json` and returns its status and email.
- **`lookup_customer(email)`**: Looks up an email (case-insensitive, e.g., `abc003@mail.com`) in `email.json` and returns the customer name.
- **`classify_ticket_category(text)`**: Classifies tickets into `return`, `billing`, `shipping`, `bug`, or `other`.
- **`check_refund_eligibility(ticket_id)`**: Checks refund eligibility for a ticket ID against `tickets.json`.
- **`escalate_to_human(reason)`**: Bumps the escalation counter and logs escalation reasons to `triage.log` and the console.

In `main.py`, the model calls tools over a capped round loop (with a fallback summary if the cap is hit), gets tool responses back via `types.Part.from_function_response`, and outputs a category plus a short draft reply for each ticket in `tickets.json`.

---

## Project Structure

```text
TicketPilotChatBOT/
├── main.py          # Tool declarations, local helpers, triage loop, and logging setup
├── store_to_json.py # Prepares/writes ticket, order, and customer data into JSON files
├── tickets.json     # Support tickets input data
├── orders.json      # Order records lookup data
├── email.json       # Customer records lookup data
├── triage.log       # Escalation and warning logs
├── .env             # API keys (e.g., GEMINI_API_KEY)
└── README.md        # Project notes
