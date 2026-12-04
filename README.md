# Support Ticket Triage API & Evaluation Suite

A FastAPI-based customer support ticket triage service powered by `google-genai` (`gemini-3.5-flash-lite`), local JSON store lookups, SHA-256 cached semantic policy retrieval (`gemini-embedding-001`), and a safety guardrail that escalates low-confidence or ungrounded policy tickets to a human specialist.

---

## Features

- **`POST /triage` Endpoint:** Accepts support ticket JSON payloads, runs multi-round tool calling, and returns the predicted category, drafted customer reply, tools used, cited policy chunks, and escalation status.
- **Strict Input Validation & Error Handling:** Uses Pydantic (`TicketRequest`) to reject empty or whitespace-only `subject` and `body` fields with HTTP `422`, and wraps agent execution in `try/except` to return structured HTTP `503` responses rather than unhandled `500` crashes.
- **Semantic Policy RAG (`search_policy_docs`):** Chunks policy documents with overlap, caches embeddings in `policy_embeddings_cache.json` keyed by SHA-256 hash, and retrieves top-k relevant policy chunks via cosine similarity.
- **Escalation Guardrail (`apply_guardrail`):** Automatically forces `escalate_to_human` when category confidence is low (`other`) or when zero tools/policy chunks are used on a policy-related ticket.
- **Request Audit Logging:** Appends structured JSON entries (`timestamp`, `ticket_id`, `category`, `tools_used`) to `triage_requests.log` for every request.
- **Automated Evaluation (`evaluate.py`):** Runs evaluation tickets from `tricky_eval_ticket.json` against `POST /triage`, validates required fields, checks both category and expected policy topic matches, and reports overall accuracy.

---

## Project Structure

```text
.
├── api.py                                   # FastAPI app, validation, output parser, guardrail & request logger
├── main.py                                  # Gemini agent loop, tool declarations, RAG indexer & retry wrapper
├── evaluate.py                              # Evaluation runner against POST /triage
├── tricky_eval_ticket.json                  # Evaluation dataset with expected categories & policy topics
├── tickets.json                             # Sample store support tickets
├── orders.json                              # Local order status database
├── email.json                               # Local customer email database
├── policy_embeddings_cache.json             # Auto-generated SHA-256 embedding cache
├── account_and_technical_support_policy.txt # Policy document
├── billing_and_invoice_policy.txt           # Policy document
├── escalation_policy.txt                    # Policy document
├── refund_policy.txt                        # Policy document
├── return_and_replacement_policy.txt        # Policy document
├── shipping_and_delivery_policy.txt         # Policy document
└── warranty_and_defective_item_policy.txt   # Policy document
```

---

## Setup

1. **Create and activate a virtual environment:**

   ```bash
   python -m venv .venv
   # Windows
   .venv\Scripts\activate
   # macOS / Linux
   source .venv/bin/activate
   ```

2. **Install dependencies:**

   ```bash
   pip install fastapi uvicorn pydantic python-dotenv google-genai
   ```

3. **Configure environment variables:**

   Create a `.env` file in the project root with your Gemini API key:

   ```env
   GEMINI_API_KEY=your_api_key_here
   ```

---

## Running the API

Start the FastAPI server from the project root:

```bash
uvicorn api:app --host 127.0.0.1 --port 8000 --reload
```

- **Landing page:** `http://127.0.0.1:8000/`
- **Interactive Swagger UI:** `http://127.0.0.1:8000/docs`

### Example Valid Request

```bash
curl -X POST http://127.0.0.1:8000/triage \
  -H "Content-Type: application/json" \
  -d '{
    "ticket_id": "TKT_DEMO_01",
    "subject": "Damaged item delivered",
    "body": "My order arrived with a cracked screen. How many days do I have to request a replacement?",
    "email": "customer@example.com",
    "order_id": "ORDER-001"
  }'
```

### Example Invalid Request (Validation Check)

Sending an empty or whitespace-only `body` returns a clean HTTP `422 Unprocessable Entity` validation error:

```bash
curl -X POST http://127.0.0.1:8000/triage \
  -H "Content-Type: application/json" \
  -d '{
    "ticket_id": "TKT_BAD_01",
    "subject": "Help",
    "body": "   "
  }'
```

---

## Running the Evaluation Script

1. Ensure the FastAPI server is running on `http://127.0.0.1:8000`.
2. In a second terminal, run:

   ```bash
   python evaluate.py
   ```

3. `evaluate.py` validates each row in `tricky_eval_ticket.json`, posts valid tickets to `POST /triage`, verifies both `expected_category` and `expected_policy_topic`, and prints per-ticket `[PASS]` / `[FAIL]` results along with an overall accuracy summary.

---

## Logs

- **`triage_requests.log`:** One JSON object per line recording `timestamp`, `ticket_id`, `category`, and `tools_used` for every `POST /triage` call.
- **`triage.log`:** Detailed agent and retry execution logs from `main.py`.

---

## Known Limitations

- **Free-Tier API Rate Limits:** Running many tickets back-to-back in `evaluate.py` may hit `429 RESOURCE_EXHAUSTED` quota limits on `gemini-3.5-flash-lite` or `gemini-embedding-001`. Setting `SLEEP_SECONDS = 2.0` in `evaluate.py` helps pace requests.
- **Keyword-Based Heuristics:** `classify_ticket_category`, `check_refund_eligibility`, and `is_policy_related_ticket` rely on keyword lists, which may miss unusual phrasing or slang.
- **Local JSON Storage & In-Memory State:** `orders.json`, `email.json`, and `tickets.json` are read from disk on each tool call, and `escalation_count` in `main.py` is stored in memory (resetting when the server restarts).
- **Synchronous Endpoint Execution:** `POST /triage` processes Gemini tool rounds synchronously per request, so response latency depends on the number of tool rounds and upstream Gemini API latency.
