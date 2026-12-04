import time
import json
import logging
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field, field_validator
from main import client, escalate_to_human, triage_single_ticket

req_logger = logging.getLogger("triage_api_requests")
req_logger.setLevel(logging.INFO)
req_logger.propagate = False
if not req_logger.handlers:
    fh = logging.FileHandler("triage_requests.log", encoding="utf-8")
    fh.setFormatter(logging.Formatter("%(message)s"))
    req_logger.addHandler(fh)

def log_triage_request(ticket_id: str, category: str, tools_used: list[str]) -> None:
    entry = {"timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime()),"ticket_id": ticket_id,"category": category,"tools_used": tools_used}
    req_logger.info(json.dumps(entry))

app = FastAPI(title="Support Ticket Triage API", version="1.0.00")
VALID_CATEGORIES = {"return", "billing", "shipping", "bug", "other", "escalated"}
POLICY_TRIGGER_KEYWORDS = ("refund","return","replace","replacement","damaged","broken","warranty","defective","ship","shipping","delivery","deliver","track","tracking","billing","invoice","gst","payment","charged","debited","account","password","otp","login","escalate","human","manager","policy","window","days",)

class TicketRequest(BaseModel):
    ticket_id: str = Field(..., min_length=1, description="Ticket ID (non-empty)")
    subject: str = Field(..., min_length=1, description="Ticket subject (non-empty)")
    body: str = Field(..., min_length=1, description="Ticket body (non-empty)")
    email: str = Field(default="", description="Customer email")
    order_id: str = Field(default="", description="Order ID")
    @field_validator("subject", "body")
    @classmethod
    def must_not_be_blank(cls, value: str, info) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError(f"{info.field_name} must not be empty or whitespace")
        return cleaned

class TriageResponse(BaseModel):
    status: str = "ok"
    ticket_id: str
    category: str
    drafted_reply: str
    tools_used: list[str]
    policy_chunks_used: list[str] = []
    escalated: bool = False

def is_policy_related_ticket(subject: str, body: str) -> bool:
    combined = f"{subject} {body}".lower()
    return any(kw in combined for kw in POLICY_TRIGGER_KEYWORDS)

def parse_triage_output(raw_output: str) -> tuple[str, str, list[str]]:
    raw_cat = "other"
    chunks: list[str] = []
    drafted_reply: str | None = None
    in_draft_reply = False
    reply_lines: list[str] = []
    for line in raw_output.splitlines():
        if in_draft_reply:
            reply_lines.append(line)
            continue
        stripped = line.strip()
        lower = stripped.lower()
        if lower.startswith("category:"):
            val = stripped.split(":", 1)[1].strip().lower()
            if val:
                raw_cat = val.split()[0].strip(".,:;()[]")
        elif lower.startswith("policy chunks used:"):
            chunk_str = stripped.split(":", 1)[1].strip()
            if chunk_str.lower() not in {"none", "n/a", ""}:
                chunks = [c.strip() for c in chunk_str.split(",") if c.strip()]
        elif lower.startswith("draft reply:"):
            after_colon = stripped.split(":", 1)[1].strip()
            if after_colon:
                reply_lines.append(after_colon)
            in_draft_reply = True
    category = raw_cat if raw_cat in VALID_CATEGORIES else "other"
    if reply_lines:
        drafted_reply = "\n".join(reply_lines).strip()
    else:
        drafted_reply = raw_output.strip()

    return category, drafted_reply, chunks

def apply_guardrail(payload: TicketRequest,category: str,drafted_reply: str,tools_used: list[str],retrieved_chunk_ids: list[str]) -> tuple[str, str, list[str], bool]:
    low_confidence = category == "other"
    zero_tools_on_policy = is_policy_related_ticket(payload.subject, payload.body) and (len(tools_used) == 0 and len(retrieved_chunk_ids) == 0)
    if low_confidence or zero_tools_on_policy:
        reasons = []
        if low_confidence:
            reasons.append("low category confidence ('other')")
        if zero_tools_on_policy:
            reasons.append("zero tools called on a policy-related ticket")
        reason_text = "; ".join(reasons)
        esc_result = escalate_to_human(reason=reason_text)
        updated_tools = list(tools_used)
        if "escalate_to_human" not in updated_tools:
            updated_tools.append("escalate_to_human")
        guarded_reply = (
            "I have escalated this ticket to a human support specialist so we can "
            f"review your request accurately ({esc_result['reason']})."
        )
        return "escalated", guarded_reply, updated_tools, True
    already_escalated = "escalate_to_human" in tools_used
    return category, drafted_reply, tools_used, already_escalated

@app.post("/triage", response_model=TriageResponse)
def triage_endpoint(payload: TicketRequest):
    ticket_id = payload.ticket_id
    ticket_data = {"SUBJECT": payload.subject,"BODY": payload.body,"EMAIL": payload.email,"ORDER_ID": payload.order_id}
    try:
        result = triage_single_ticket(client, ticket_id, ticket_data)
        raw_output = result.get("output", "")
        if not raw_output.strip():
            raise RuntimeError("Empty response received from triage agent")
        category, drafted_reply, parsed_chunks = parse_triage_output(raw_output)
        tools_used = list(result.get("tools_called", []))
        retrieved_chunks = parsed_chunks or list(result.get("retrieved_chunk_ids", []))
        final_category, final_reply, final_tools, escalated = apply_guardrail(payload=payload,category=category,drafted_reply=drafted_reply,tools_used=tools_used,retrieved_chunk_ids=retrieved_chunks)
        log_triage_request(ticket_id, final_category, final_tools)
        return TriageResponse(status="ok",ticket_id=ticket_id,category=final_category,drafted_reply=final_reply,tools_used=final_tools,policy_chunks_used=retrieved_chunks,escalated=escalated)
    except HTTPException:
        raise
    except Exception as exc:
        err_msg = f"Triage processing failed: {exc}"
        log_triage_request(ticket_id, "error", [])
        return JSONResponse(status_code=503, content={"status": "error","ticket_id": ticket_id,"detail": err_msg,})

@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return "<h1>Support Ticket Triage API</h1><p>Use <code>POST /triage</code> or visit <a href='/docs'>/docs</a>.</p>"