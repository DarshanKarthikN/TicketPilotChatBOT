# TicketPilotChatBOT

A lightweight conversational chatbot built with the Google GenAI SDK (`google-genai`) that uses **function calling (tools)** to look up order statuses and customer details from in-memory sample dictionaries.

---

## Overview

`TicketPilotChatBOT` connects a Gemini chat session (`gemini-3.5-flash-lite`) to two local Python lookup functions:
* **`lookup_order_status(order_id)`**: Checks an order ID (case-insensitive, e.g., `ORDER-003`) against `orders_db` and returns the order status and associated email address.
* **`lookup_costumer(email)`**: Looks up a customer email (case-insensitive, e.g., `abc003@mail.com`) in `costumer_db` and returns the customer name.

When a user asks a question that requires data lookup, the model requests tool calls via `order_tool_pattern`, `main.py` executes the matching Python function(s), sends the results back into the chat loop, and prints the final natural-language response.

---

## Project Structure

```text
TicketPilotChatBOT/
├── main.py        # Chat initialization, tool declarations, lookup functions, and tool-call loop
├── .env           # Environment variables (e.g., GEMINI_API_KEY)
└── README.md      # Project documentation
