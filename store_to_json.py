import json

ticket_data = {
    "TKT_1":{"SUBJECT":"Order has not been delivered","BODY":"The order was placed long back and it has not been shipped, let me know the issue faced for which by order is being delayed","EMAIL":"abc100@mail.com","ORDER_ID":"ORDER-001"},
    "TKT_2":{"SUBJECT":"Damaged item received","BODY":"The package arrived today, but the outer box was crushed and the product inside is broken. Please arrange a replacement or refund.","EMAIL":"abc101@mail.com","ORDER_ID":"ORDER-002"},
    "TKT_3":{"SUBJECT":"Payment deducted but order failed","BODY":"Money was debited from my account via UPI, yet the order status shows failed. Let me know when the amount will be credited back.","EMAIL":"abc103@mail.com","ORDER_ID":"ORDER-003"},
    "TKT_4":{"SUBJECT":"Wrong product delivered","BODY":"I ordered a black wireless mouse, but I received a wired keyboard instead. Kindly initiate a return pickup and send the right item.","EMAIL":"abc104@mail.com","ORDER_ID":"ORDER-004"},
    "TKT_5":{"SUBJECT":"Unable to apply promo code","BODY":"The discount coupon shown on the homepage is giving an invalid code error at checkout even though my cart meets the minimum value.","EMAIL":"abc105@mail.com","ORDER_ID":"ORDER-005"},
    "TKT_6":{"SUBJECT":"Request to cancel order before dispatch","BODY":"I placed an order by mistake an hour ago and want to cancel it immediately before it gets shipped from the warehouse.","EMAIL":"abc106@mail.com","ORDER_ID":"ORDER-006"},
    "TKT_7":{"SUBJECT":"Refund not received after return pickup","BODY":"The delivery agent picked up my returned item five days ago, but the refund has still not reflected in my bank account.","EMAIL":"abc107@mail.com","ORDER_ID":"ORDER-007"},
    "TKT_8":{"SUBJECT":"Change delivery address for active order","BODY":"I moved to a new flat today and need to update the shipping address for my current order before it goes out for delivery.","EMAIL":"abc108@mail.com","ORDER_ID":"ORDER-008"},
    "TKT_9":{"SUBJECT":"Missing item from multi-item order","BODY":"I ordered three shirts together, but the parcel only contained two of them. Please check and ship the missing item at the earliest.","EMAIL":"abc109@mail.com","ORDER_ID":"ORDER-009"},
    "TKT_10":{"SUBJECT":"Invoice copy needed for GST claim","BODY":"I cannot find the tax invoice download link in my order history. Could you email me the PDF invoice with the GST breakdown?","EMAIL":"abc110@mail.com","ORDER_ID":"ORDER-010"},
    "TKT_11":{"SUBJECT":"Tracking link not updating","BODY":"My tracking page has been stuck at 'In Transit' at the same hub for the past four days with no movement. Please look into this.","EMAIL":"ac111@mail.com","ORDER_ID":"ORDER-011"},
    "TKT_12":{"SUBJECT":"Unable to reset account password","BODY":"I am not receiving the OTP on my registered email address when trying to reset my password. Help me regain access to my account.","EMAIL":"abc112@mail.com","ORDER_ID":"ORDER-012"},
    "TKT_13":{"SUBJECT":"Duplicate charge on credit card","BODY":"My card statement shows two identical charges for a single order placed yesterday. Please verify and reverse the extra charge.","EMAIL":"abc113@mail.com","ORDER_ID":"ORDER-013"},
    "TKT_14":{"SUBJECT":"Warranty claim for faulty headphones","BODY":"The left earbud stopped working within two months of purchase. Let me know the process to claim the manufacturer warranty.","EMAIL":"abc114@mail.com","ORDER_ID":"ORDER-014"},
    "TKT_15":{"SUBJECT":"Delivery agent marked order as refused without calling","BODY":"I was home all day waiting for the parcel, yet the status says customer refused delivery and nobody called me.","EMAIL":"abc115@mail.com","ORDER_ID":"ORDER-015"},
    "TKT_16":{"SUBJECT": "Double charged + damaged item delivered late + login error for refund/replacement?","BODY": "Hi team, my card got debited twice for ORDER-099 (or maybe ORDER-019? I had two checkouts), the tracking said delivered to the wrong hub then showed up yesterday with a broken seal and missing item, and now the app throws an error code 502 when I try to log in to request a refund or exchange before my promo expires. Also please send the GST invoice to my work email if the personal one has an issue, or just cancel the whole thing if it already shipped.","EMAIL": "abc099@mail.com","ORDER_ID": "ORDER-099"},
    "TKT_17":{"SUBJECT": "Question about my order delivery, invoice, and account login","BODY": "Hi, I placed an order a few days ago—I think it was order-001 or maybe order-002? Actually my email might be listed as ABC101@mail.com or abc003@mail.com depending on which one I used at checkout. Before I decide whether to keep it, return it, or ask for a refund/invoice, can you check the delivery status, see if I'm eligible for a refund, and also tell me why my login OTP didn't come through? I'm not sure if I need human help yet, so please check everything first.","EMAIL": "ABC101@mail.com","ORDER_ID": "order-001"}

}

order_data = {
    "ORDER-001":{"STATUS":"SHIPPING","MAIL":"abc101@mail.com"},
    "ORDER-002":{"STATUS":"DELIVERED","MAIL":"abc102@mail.com"},
    "ORDER-003":{"STATUS":"BILLING","MAIL":"abc103@mail.com"},
    "ORDER-004":{"STATUS":"DELIVERED","MAIL":"abc104@mail.com"},
    "ORDER-005":{"STATUS":"BILLING","MAIL":"abc105@mail.com"},
    "ORDER-006":{"STATUS":"SHIPPING","MAIL":"abc106@mail.com"},
    "ORDER-007":{"STATUS":"RETURNED","MAIL":"abc107@mail.com"},
    "ORDER-008":{"STATUS":"SHIPPING","MAIL":"abc108@mail.com"},
    "ORDER-009":{"STATUS":"DELIVERED","MAIL":"abc109@mail.com"},
    "ORDER-010":{"STATUS":"DELIVERED","MAIL":"abc110@mail.com"},
    "ORDER-011":{"STATUS":"SHIPPING","MAIL":"abc111@mail.com"},
    "ORDER-012":{"STATUS":"BILLING","MAIL":"abc112@mail.com"},
    "ORDER-013":{"STATUS":"BILLING","MAIL":"abc113@mail.com"},
    "ORDER-014":{"STATUS":"DELIVERED","MAIL":"abc114@mail.com"},
    "ORDER-015":{"STATUS":"DELIVERED","MAIL":"abc115@mail.com"},
    "ORDER-099":{"STATUS":"","MAIL":"abc099@mail.com"}
}

email_data = {
    "abc101@mail.com":{"NAME":"abc001"},
    "abc102@mail.com":{"NAME":"abc002"},
    "abc103@mail.com":{"NAME":"abc003"},
    "abc104@mail.com":{"NAME":"abc004"},
    "abc105@mail.com":{"NAME":"abc005"},
    "abc106@mail.com":{"NAME":"abc006"},
    "abc107@mail.com":{"NAME":"abc007"},
    "abc108@mail.com":{"NAME":"abc008"},
    "abc109@mail.com":{"NAME":"abc009"},
    "abc110@mail.com":{"NAME":"abc010"},
    "abc111@mail.com":{"NAME":"abc011"},
    "abc112@mail.com":{"NAME":"abc012"},
    "abc113@mail.com":{"NAME":"abc013"},
    "abc114@mail.com":{"NAME":"abc014"},
    "abc115@mail.com":{"NAME":"abc015"},
    "abc099@mail.com":{"NAME":"abc099"}
}

with open("email.json", "w", encoding="utf-8") as f:
    json.dump(email_data, f)
with open("orders.json", "w", encoding="utf-8") as f:
    json.dump(order_data, f)
with open("tickets.json", "w", encoding="utf-8") as f:
    json.dump(ticket_data, f)

print("Files ready to be used")