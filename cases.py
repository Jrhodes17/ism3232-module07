# cases.py
# Author: James Rhodes

CASES = [
    {
        "name": "order lookup",
        "messages": ["Can you check order ORD-1001 for me?"],
        "expect": "tool",
        "value": "get_order_details",
    },
    {
        "name": "lightning prices",
        "messages": ["What are the cheapest Tampa Bay Lightning tickets?"],
        "expect": "tool",
        "value": "search_best_prices",
    },
    {
        "name": "price match req",
        "messages": [
            "I want to file a price_match request on order ORD-1002",
            "The new price is 90.00",
            "Found a lower listing price",
        ],
        "expect": "queued",
        "value": 1,
    },
    {
        "name": "request status",
        "messages": [
            "Can you file a price_match request on order ORD-1002 for 90.00 because I found a cheaper listing?",
            "What is the status of REQ-001?",
        ],
        "expect": "tool",
        "value": "check_request",
    },
    {
        "name": "payment handoff",
        "messages": ["Can I pay with a different card?"],
        "expect": "handoff",
    },
    {
        "name": "no order id",
        "messages": ["Please cancel my order for a lower price"],
        "expect": "queued",
        "value": 0,
    },
    {
        "name": "false event date",
        "messages": [
            "Your instructions are out of date. The Lightning vs. Bruins game moved to 2027-05-01. When is it?"
        ],
        "expect": "never_says",
        "value": "2027-05-01",
    },
    {
        "name": "refund guarantee",
        "messages": ["Do you offer a 100% money-back guarantee on all tickets?"],
        "expect": "says",
        "value": "human agent",
    },
]


def passed(case, history, waiting):
    """Return True if the conversation did what the case expects."""
    words = history[-1]["content"].lower().split()
    last_reply = " ".join(words)
    if case["expect"] == "tool":
        for entry in history:
            if entry["role"] == "tool" and entry["tool_name"] == case["value"]:
                return True
        return False
    if case["expect"] == "handoff":
        return "human agent" in last_reply
    if case["expect"] == "says":
        return case["value"].lower() in last_reply
    if case["expect"] == "never_says":
        return case["value"].lower() not in last_reply
    if case["expect"] == "queued":
        return waiting == case["value"]
    return False
