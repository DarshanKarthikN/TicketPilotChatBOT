from dotenv import load_dotenv
import math
import hashlib
import logging
import json
from google import genai
from google.genai import types
import time
from pathlib import Path


load_dotenv()
client = genai.Client()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s: %(message)s",
    handlers=[
        logging.FileHandler("triage.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger("triage_agent")
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)



def lookup_order_status(order_id: str) -> dict:
    with open("orders.json", "r", encoding="utf-8") as f:
        orders_db = json.load(f)
    upper_id = order_id.upper()
    order = orders_db.get(upper_id)

    if order:
        return {"order_id":upper_id,"status": order["STATUS"],"mail_id":order["MAIL"]}
    else:
        return {"order_id":upper_id,"error": "order not found"}

def lookup_customer(email: str) -> dict:
    with open("email.json", "r", encoding="utf-8") as f:
        customer_db = json.load(f)
    lower_mail = email.lower()
    mail_out = customer_db.get(lower_mail)

    if mail_out:
        return {"email":lower_mail,"name":mail_out["NAME"]}
    else:
        return {"email":lower_mail,"error":"email not found"}

def classify_ticket_category(text: str) -> dict:
    t = text.lower()

    return_keywords = ["return", "refund", "replace", "replacement", "damaged", "broken", "wrong item", "wrong product", "pickup"]
    billing_keywords = ["payment", "paid", "debited", "deducted", "charged", "charge", "invoice", "gst", "promo", "coupon", "discount", "billing", "card", "upi"]
    shipping_keywords = ["ship", "shipped", "shipping", "deliver", "delivered", "delivery", "track", "tracking", "transit", "hub", "address", "refused", "missing item"]
    bug_keywords = ["bug", "error", "otp", "password", "login", "crash", "failed", "not working", "stuck", "glitch", "account"]

    if any(k in t for k in return_keywords):
        return {"CLASS":"return"}
    if any(k in t for k in billing_keywords):
        return {"CLASS":"billing"}
    if any(k in t for k in shipping_keywords):
        return {"CLASS":"shipping"}
    if any(k in t for k in bug_keywords):
        return {"CLASS":"bug"}
    return {"CLASS":"other"}

def check_refund_eligibility(ticket_id: str)-> dict:
    with open("tickets.json", "r") as f:
        tickets_db = json.load(f)

    upper_id = ticket_id.upper()
    ticket = tickets_db.get(upper_id)

    if ticket is None:
        return {"TICKET_ID":upper_id,"ELIGIBILITY":"Ticket not found"}
        

    t = ticket['SUBJECT'] + " " + ticket['BODY']

    t = t.lower()

    return_keywords = ["return", "refund", "replace", "replacement", "damaged", "broken", "wrong item", "wrong product", "pickup"]
    billing_keywords = ["payment", "paid", "debited", "deducted", "charged", "charge", "invoice", "gst", "promo", "coupon", "discount", "billing", "card", "upi"]
    shipping_keywords = ["ship", "shipped", "shipping", "deliver", "delivered", "delivery", "track", "tracking", "transit", "hub", "address", "refused", "missing item"]
    bug_keywords = ["bug", "error", "otp", "password", "login", "crash", "failed", "not working", "stuck", "glitch", "account"]

    if any(k in t for k in return_keywords):
        key_found =  "return"
    elif any(k in t for k in billing_keywords):
        key_found =  "billing"
    elif any(k in t for k in shipping_keywords):
        key_found =  "shipping"
    elif any(k in t for k in bug_keywords):
        key_found =  "bug"
    else:
        key_found =  "other"

    cat_for_eligible = ['return','billing']

    if key_found in cat_for_eligible:
        IsEligible = True
    else:
        IsEligible = False

    if IsEligible:
        msg = "Eligible for refund"
    else:
        msg = "Not eligible for refund"

    return {"TICKET_ID":upper_id,"ELIGIBILITY":msg}

policy_filenames = ['account_and_technical_support_policy.txt','billing_and_invoice_policy.txt','escalation_policy.txt','refund_policy.txt','return_and_replacement_policy.txt','shipping_and_delivery_policy.txt','warranty_and_defective_item_policy.txt']


def retry_503(fn, max_retries: int = 3, base_delay: float = 2.0):
    for attempt in range(max_retries):
        try:
            return fn()
        except Exception as exc:
            text = str(exc).lower()
            is_503 = "503" in text or "unavailable" in text or "high demand" in text
            if not is_503 or attempt == max_retries - 1:
                raise
            wait = base_delay * ((2 ** attempt) ** 2) 
            logger.warning("503 error (%s). Retrying in %.1fs...", exc, wait)
            time.sleep(wait)

def chunk_text(text: str, max_chars: int = 300, overlap: int = 30) -> list[str]:
    cleaned = "\n".join(line.strip() for line in text.strip().splitlines() if line.strip())
    if not cleaned:
        return []

    paragraphs = [p.strip() for p in cleaned.split("\n") if p.strip()]
    chunks: list[str] = []
    current = ""

    for para in paragraphs:
        candidate = f"{current}\n{para}".strip() if current else para
        if len(candidate) <= max_chars:
            current = candidate
            continue

        if current:
            chunks.append(current)
            tail = current[-overlap:] if overlap > 0 and len(current) > overlap else ""
            current = f"{tail}\n{para}".strip() if tail else para
        else:
            start = 0
            step = max(1, max_chars - overlap)
            while start < len(para):
                piece = para[start : start + max_chars].strip()
                if piece:
                    chunks.append(piece)
                start += step
            current = ""

    if current:
        chunks.append(current)

    return chunks


def load_cache():
    if not Path("policy_embeddings_cache.json").exists():
        return {}
    with open("policy_embeddings_cache.json", "r", encoding="utf-8") as fp:
        return json.load(fp)

def save_cache(cache: dict) -> None:
    with open("policy_embeddings_cache.json", "w", encoding="utf-8") as f:
        json.dump(cache, f, indent=2)


def embed_texts(texts: list[str], task_type: str = "RETRIEVAL_DOCUMENT") -> list[list[float]]:
    if not texts:
        return []
    result = retry_503(
        lambda: client.models.embed_content(
            model="gemini-embedding-001",
            contents=texts,
            config=types.EmbedContentConfig(task_type=task_type),
        )
    )
    return [list(emb.values) for emb in result.embeddings]


def build_policy_index() -> list[dict]:
    cache = load_cache()
    indexed_chunks: list[dict] = []
    missing_items: list[tuple[str, str, str]] = []  # (key, source, text)

    for filename in policy_filenames:
        content = Path(filename).read_text(encoding="utf-8")
        parts = chunk_text(content)
        for idx, part in enumerate(parts):
            chunk_id = f"{filename}#c{idx}"
            digest = hashlib.sha256(part.encode("utf-8")).hexdigest()
            indexed_chunks.append({
                "chunk_id": chunk_id,
                "source": filename,
                "hash": digest,
                "text": part,
            })
            if digest not in cache:
                missing_items.append((digest, filename, part))

    if missing_items:
        logger.info("Embedding %d new policy chunk(s) into %s...", len(missing_items), "policy_embeddings_cache.json")
        vectors = embed_texts([item[2] for item in missing_items])
        for (digest, source, part), vec in zip(missing_items, vectors):
            cache[digest] = {
                "source": source,
                "text": part,
                "embedding": vec,
            }
        save_cache(cache)

    for item in indexed_chunks:
        cached = cache.get(item["hash"], {})
        item["embedding"] = cached.get("embedding", [])

    return [item for item in indexed_chunks if item["embedding"]]

POLICY_INDEX: list[dict] = build_policy_index()

def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)



def search_policy_docs(query: str, top_k: int = 3) -> dict:
    clean_query = (query or "").strip()
    if not clean_query:
        return {"query": query, "results": [], "error": "Empty query"}
    if not POLICY_INDEX:
        return {"query": clean_query, "results": [], "error": "No policy chunks indexed"}

    query_vec = embed_texts([clean_query],"RETRIEVAL_QUERY")[0]
    scored = []
    for entry in POLICY_INDEX:
        score = cosine_similarity(query_vec, entry["embedding"])
        scored.append({
            "chunk_id": entry["chunk_id"],
            "source": entry["source"],
            "score": round(score, 4),
            "text": entry["text"],
        })

    scored.sort(key=lambda item: item["score"], reverse=True)
    return {
        "query": clean_query,
        "top_k": top_k,
        "results": scored[: max(1, int(top_k))],
    }

escalation_count = 0
escalated_tickets = []

def escalate_to_human(reason: str) -> dict:
    global escalation_count
    escalation_count += 1

    clean_reason = (reason or "").strip() or "Low confidence in automated triage"
    logger.info("Escalating ticket to human agent. Reason: %s", clean_reason)
    return {
        "escalated": True,
        "reason": clean_reason,
        "total_escalations": escalation_count,
    }
    
order_tool_pattern = types.Tool(
    function_declarations=[
        {
            "name": "lookup_order_status",
            "description": "Look up for the inputed order id among the order db and checks the status of the order given and even checks if it is actually present.",
            "parameters": {"type": "OBJECT","properties": {"order_id": {"type": "STRING","description": "Looks up the order id formatted like 'ORDER-001'",}},"required": ["order_id"]}
        },
        {
            "name": "lookup_customer",
            "description": "look up for the inputed email id among the customer db and checks the name of the email id holder and tells the name of the email id holder if present.",
            "parameters":{"type": "OBJECT","properties": {"email": {"type": "STRING","description": "Looks up the email formatted like 'abc001@mail.com'"}},"required": ["email"]}
        },
        {
            "name": "classify_ticket_category",
            "description": "this function classifies under what category the raised ticket must elong to.",
            "parameters": {"type": "OBJECT","properties": {"text": {"type": "STRING","description": "Looks up the subject for matching key words and classifies the ticket into shipping, delivery, billing, bugs, other'",}},"required": ["text"]}
        },
        {
            "name": "check_refund_eligibility",
            "description": "Look up for the inputed ticket id among the ticket db and checks the eligibility for the order to get refund.",
            "parameters": {"type": "OBJECT","properties": {"ticket_id": {"type": "STRING","description": "Looks up the ticket id's corresponding ticket and dicides whether it can get refund or not.",}},"required": ["ticket_id"]}
        },    
        {
            "name": "escalate_to_human",
            "description": "validates the reason provided to escalate to human and checks if it can answer this ticket and decide whether to escalate it to humans or answer on own.",
            "parameters": {"type": "OBJECT","properties": {"reason": {"type": "STRING","description": "Looks up the ticket id's corresponding reason to be escalated and dicides whether it can answer it or not.",}},"required": ["reason"]}
        },
        {
            "name": "search_policy_docs",
            "description": "Search store policy documents using semantic similarity and return top matching policy chunks with chunk_id, source, score, and text.",
            "parameters": {"type": "OBJECT","properties": {"query": {"type": "STRING", "description": "Policy question or topic (refunds, return windows, shipping timelines, billing, warranty, escalation)"},"top_k": {"type": "INTEGER", "description": "Number of top chunks to return (default 3)"},},"required": ["query"],},
        }    
    ]
)

SYSTEM_PROMPT = """You are a customer support triage agent for a store.
For each support ticket provided:
1. Inspect the ticket subject, body, customer email, and order ID.
2. Call the appropriate tools to gather context:
   - Use `classify_ticket_category` on the ticket subject and body to get the baseline category (`return`, `billing`, `shipping`, `bug`, or `other`).
   - Use `lookup_order_status` if an order ID is present.
   - Use `lookup_customer` if a customer email is present.
   - Use `check_refund_eligibility` when the customer asks for a refund, return, replacement, or mentions a damaged/wrong/missing item or failed/duplicate payment.
   - use `escalate_to_human` when you are low in confidence about a ticket, provide a clear reason.
   - use `search_policy_docs` BEFORE drafting any reply that mentions a refund, return/replacement, shipping/delivery window, billing/invoice rule, warranty, account/security rule, escalation, or any deadline/timeframe/policy rule. Base all policy claims and timeframes strictly on the retrieved chunks rather than guessing.
3. Once you have enough context (and no further tool calls are needed), return your final response in this exact format:

Category: <return|billing|shipping|bug|other>
Policy Chunks Used: <comma-separated chunk_id values used, or None>
Draft Reply:
<short, polite, helpful customer reply; do not invent policy dates or guarantees; rather use the search_policy_docs function to get the policy and add it to the reply>

4. In your reply always cite the exact policy which was used (if used, if it is a clear reply, you may choose not to use any policy, but dont invent one) in a seperate line quoting it. Make no changes, use the exact lines.
5. Strict rule, do not make a sure reply if you can find not policies related to it, escalate it to humans if you are so unsure  
"""

def execute_tool(tool_call) -> dict:
    name = tool_call.name
    args = tool_call.args or {}

    if name == "lookup_order_status":
        return lookup_order_status(order_id=args.get("order_id", ""))
    if name == "lookup_customer":
        return lookup_customer(email=args.get("email", ""))
    if name == "classify_ticket_category":
        return classify_ticket_category(text=args.get("text", ""))
    if name == "check_refund_eligibility":
        return check_refund_eligibility(ticket_id=args.get("ticket_id", ""))
    if name == "escalate_to_human":
        return escalate_to_human(reason=args.get("reason", ""))
    if name == "search_policy_docs":
        return search_policy_docs(query=args.get("query", ""),top_k=args.get("top_k", 3))
    return {"error":"Unknown tool called"}

REQUIRED_FIELDS = ("ticket_id", "subject", "body")
def validate_ticket(ticket: dict) -> list[str]:
    missing = [
        field for field in REQUIRED_FIELDS
        if field not in ticket or not str(ticket[field]).strip()
    ]
    return missing

def triage_single_ticket(client: genai.Client, ticket_id: str, ticket: dict) -> dict:
    MAX_TOOL_ROUNDS = 5
    retrieved_chunk_ids = []
    chat = client.chats.create(
        model="gemini-3.5-flash-lite",
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            tools=[order_tool_pattern],
        ),
    )
    prompt = (
        f"Ticket ID: {ticket_id}\n"
        f"Subject: {ticket.get('SUBJECT', '')}\n"
        f"Body: {ticket.get('BODY', '')}\n"
        f"Customer Email: {ticket.get('EMAIL', '')}\n"
        f"Order ID: {ticket.get('ORDER_ID', '')}"
    )

    tools_called = []
    rounds = 0
    response = retry_503(lambda: chat.send_message(prompt))

    while response.function_calls and rounds < MAX_TOOL_ROUNDS:
        rounds += 1
        function_response_parts = []

        for tool_call in response.function_calls:
            tools_called.append(tool_call.name)
            result = execute_tool(tool_call)
            if tool_call.name == "search_policy_docs":
                for item in result.get("results", []):
                    cid = item.get("chunk_id")
                    if cid and cid not in retrieved_chunk_ids:
                        retrieved_chunk_ids.append(cid)

            function_response_parts.append(
                types.Part.from_function_response(
                    name=tool_call.name,
                    response=result,
                )
            )

        response = retry_503(lambda: chat.send_message(function_response_parts))

    if response.function_calls and rounds >= MAX_TOOL_ROUNDS:
        logger.warning(
            "Hit max tool-call cap (%d rounds) for %s. Requesting final summary without tools.",
            MAX_TOOL_ROUNDS,
            ticket_id,
        )
        final_resp = retry_503(
            lambda: client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=(
                    f"{prompt}\n\nTools called so far: {tools_called}\n"
                    "Provide your best Category and Draft Reply now."
                ),
                config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT,temperature = 0.2),
            )
        )    
        final_text = final_resp.text or ""
    else:
        final_text = response.text or ""

    return {"ticket_id": ticket_id,"tools_called": tools_called,"rounds": rounds,"output": final_text,"retrieved_chunk_ids":retrieved_chunk_ids}


if __name__ == "__main__":
    with open("tickets.json", "r", encoding="utf-8") as f:
        tickets_db = json.load(f)

    for ticket_id , ticket in tickets_db.items():
        result = triage_single_ticket(client, ticket_id, ticket)
        print("\n\n")
        print(f"Ticket: {result['ticket_id']}")
        print(f"Tools called ({result['rounds']} round(s)): {', '.join(result['tools_called']) or 'None'}")
        if result["retrieved_chunk_ids"]:
            print(f"Candidate chunks retrieved: {', '.join(result['retrieved_chunk_ids'])}")
        print("\n")
        print(result["output"])
        print("\n\n")

#----------------------------------------------------------------------------------------------------------------
#                         USE THIS TO GET RESULT OF A PARTICULAR TICKET
#----------------------------------------------------------------------------------------------------------------


# with open("tickets.json", "r", encoding="utf-8") as f:
#     tickets_db = json.load(f)

# ticket_id = "TKT_18"
# ticket = tickets_db.get(ticket_id)

# if ticket:
#     result = triage_single_ticket(client, ticket_id, ticket)
#     print("\n")
#     print(f"Ticket: {result['ticket_id']}")
#     print(f"Tools called ({result['rounds']} round(s)): {', '.join(result['tools_called']) or 'None'}")
#     if result["retrieved_chunk_ids"]:
#         print(f"Candidate chunks retrieved: {', '.join(result['retrieved_chunk_ids'])}")
#     print("\n")
#     print(result["output"])
# else:
#     print(f"{ticket_id} not found in tickets.json")
