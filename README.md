# TicketPilotChatBOT

A Python support ticket triage script built with the `google-genai` SDK that combines function calling (tools) with local policy retrieval (RAG) to look up orders and customers, classify tickets, check refund eligibility, search store policy documents, escalate tricky cases to a human, and draft policy-grounded replies from local JSON and text files.

---

## Overview

`TicketPilotChatBOT` runs batch ticket triage using `gemini-3.5-flash-lite` (`order_tool_pattern`) with local lookup, triage, and policy-search helpers:
- **`lookup_order_status(order_id)`**: Checks an order ID (case-insensitive, e.g., `ORDER-003`) in `orders.json` and returns its status and customer email.
- **`lookup_customer(email)`**: Looks up an email (case-insensitive, e.g., `abc003@mail.com`) in `email.json` and returns the customer name.
- **`classify_ticket_category(text)`**: Classifies tickets into `return`, `billing`, `shipping`, `bug`, or `other`.
- **`check_refund_eligibility(ticket_id)`**: Checks refund eligibility for a ticket ID against `tickets.json`.
- **`search_policy_docs(query, top_k=3)`**: Embeds the query with `gemini-embedding-001` (`RETRIEVAL_QUERY`) and retrieves the top matching policy chunks from `POLICY_INDEX` using cosine similarity.
- **`escalate_to_human(reason)`**: Bumps the escalation counter and logs escalation reasons to `triage.log` and the console.

In `main.py`, the model calls tools over a capped round loop (`MAX_TOOL_ROUNDS = 5`, with a fallback summary if the cap is hit), receives tool outputs via `types.Part.from_function_response`, and prints candidate policy chunks alongside a structured response (`Category`, `Policy Chunks Used`, and `Draft Reply`) with a 10-second pause between tickets in batch runs.

---

## Policy Indexing & Retrieval

- **Chunking (`chunk_text`)**: Splits each policy `.txt` file into chunks up to `300` characters with a `30`-character overlap and assigns IDs formatted as `<filename>#c<index>`.
- **Embedding Cache (`policy_embeddings_cache.json`)**: Computes a SHA-256 hash per chunk and reuses cached `gemini-embedding-001` (`RETRIEVAL_DOCUMENT`) vectors across runs, embedding only new or modified chunks.
- **Grounded Replies & Citations**: `SYSTEM_PROMPT` directs the agent to search relevant policy rules before stating timelines or policy terms, quote exact policy lines in the reply, list used chunk IDs under `Policy Chunks Used` (or `None`), and escalate when unsure or when no matching policy applies.

---

## Project Structure

```text
TicketPilotChatBOT/
├── main.py                                 # Tool declarations, RAG policy search, triage loop, and logging
├── policy_embeddings_cache.json            # SHA-256 cached embeddings for policy chunks
├── tickets.json                            # Support tickets input data
├── orders.json                             # Order records lookup data
├── email.json                              # Customer records lookup data
├── triage.log                              # Escalation and warning logs
├── .env                                    # API keys (e.g., GEMINI_API_KEY)
├── account_and_technical_support_policy.txt# Policy file
├── billing_and_invoice_policy.txt          # Policy file
├── escalation_policy.txt                   # Policy file
├── refund_policy.txt                       # Policy file
├── return_and_replacement_policy.txt       # Policy file
├── shipping_and_delivery_policy.txt        # Policy file
├── warranty_and_defective_item_policy.txt  # Policy file
└── README.md                               # Project documentation
