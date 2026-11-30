from dotenv import load_dotenv
from google import genai
from google.genai import types

def lookup_order_status(order_id: str) -> dict:
    orders_db = {"ORDER-001":{"STATUS":"DELIVERED","MAIL":"abc001@mail.com"},"ORDER-002":{"STATUS":"SHIPPED","MAIL":"abc002@mail.com"},"ORDER-003":{"STATUS":"RETURNED","MAIL":"abc003@mail.com"},"ORDER-004":{"STATUS":"CANCELLED","MAIL":"abc004@mail.com"}}

    upper_id = order_id.upper()
    order = orders_db.get(upper_id)

    if order:
        return {"order_id":upper_id,"status": order["STATUS"],"mail_id":order["MAIL"]}
    else:
        return {"order_id":upper_id,"error": "order not found"}

def lookup_costumer(email: str) -> dict:
    costumer_db = {"abc001@mail.com":{"NAME":"abc001"},"abc002@mail.com":{"NAME":"abc002"},"abc003@mail.com":{"NAME":"abc003"},"abc004@mail.com":{"NAME":"abc004"}}

    lower_mail = email.lower()
    mail_out = costumer_db.get(lower_mail)

    if mail_out:
        return {"email":lower_mail,"name":mail_out["NAME"]}
    else:
        return {"email":lower_mail,"error":"email not found"}

    
order_tool_pattern = types.Tool(
    function_declarations=[
        {
            "name": "lookup_order_status",
            "description": "Look up for the inputed order id among the order db and checks the status of the order given and even checks if it is actually present.",
            "parameters": {"type": "OBJECT","properties": {"order_id": {"type": "STRING","description": "Looks up the order id formatted like 'ORDER-001'",}},"required": ["order_id"]}
        },
        {
            "name": "lookup_costumer",
            "description": "look up for the inputed email id among the costumer db and checks the name of the email id holder and tells the name of the email id holder if present.",
            "parameters":{"type": "OBJECT","properties": {"email": {"type": "STRING","description": "Looks up the email formatted like 'abc001@mail.com'"}},"required": ["email"]}
        }
    ]
)

load_dotenv()
client = genai.Client()

chat = client.chats.create(
    model="gemini-3.5-flash-lite",
    config=types.GenerateContentConfig(
        tools=[order_tool_pattern],
        )
)

response = chat.send_message("what is the status of my order-003, and what mail was used to order it and costumer name?")

while response.function_calls:
    print("Raw tool-call response:", response)
    function_response_parts = []
    for tool_call in response.function_calls:
        if tool_call.name == "lookup_order_status":
            result = lookup_order_status(
                order_id = tool_call.args.get("order_id","")
            )
        elif tool_call.name == "lookup_costumer":
            result = lookup_costumer(
                email = tool_call.args.get("email", "")
            )
        else:
            result = {"error": f"unknown tool call : {tool_call.name}"}

        function_response_parts.append(
            types.Part.from_function_response(
                name = tool_call.name,
                response = result,
            )
        )
    response = chat.send_message(function_response_parts)
print(response.text)