from dotenv import load_dotenv
import logging
import json
from google import genai
from google.genai import types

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
   - use `escalate_to_human` when you are low in confidence about a ticket, provide a clear reason  .
3. Once you have enough context (and no further tool calls are needed), return your final response in this exact format:

Category: <return|billing|shipping|bug|other>
Draft Reply:
<short, polite, helpful customer reply; do not invent policy dates or guarantees>
"""

load_dotenv()
client = genai.Client()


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
    return {"error":"Unknown tool called"}

def triage_single_ticket(client: genai.Client, ticket_id: str, ticket: dict) -> dict:
    MAX_TOOL_ROUNDS = 5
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
    response = chat.send_message(prompt)

    while response.function_calls and rounds < MAX_TOOL_ROUNDS:
        rounds += 1
        function_response_parts = []

        for tool_call in response.function_calls:
            tools_called.append(tool_call.name)
            result = execute_tool(tool_call)
            function_response_parts.append(
                types.Part.from_function_response(
                    name=tool_call.name,
                    response=result,
                )
            )

        response = chat.send_message(function_response_parts)

    if response.function_calls and rounds >= MAX_TOOL_ROUNDS:
        logger.warning(
            "Hit max tool-call cap (%d rounds) for %s. Requesting final summary without tools.",
            MAX_TOOL_ROUNDS,
            ticket_id,
        )
        final_resp = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=(
                f"{prompt}\n\nTools called so far: {tools_called}\n"
                "Provide your best Category and Draft Reply now."
            ),
            config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT,temperature = 0.2),
        )
        final_text = final_resp.text or ""
    else:
        final_text = response.text or ""

    return {"ticket_id": ticket_id,"tools_called": tools_called,"rounds": rounds,"output": final_text}


with open("tickets.json", "r", encoding="utf-8") as f:
    tickets_db = json.load(f)


for ticket_id, ticket in tickets_db.items():
    result = triage_single_ticket(client, ticket_id, ticket)
    print("\n\n")
    print(f"Ticket: {result['ticket_id']}")
    print(f"Tools called ({result['rounds']} round(s)): {', '.join(result['tools_called']) or 'None'}")
    print("\n")
    print(result["output"])
    print("\n\n")


print(escalation_count, " is the total no of ecsalated tickets")
