# test_tools.py
# Author: James Rhodes

import database
from tools import BestPricedTools


def make_tools(tmp_path):
    """build BestPricedTools over a fresh database with sample rows"""
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    return BestPricedTools(db_file)


def customer(text):
    """build a history holding one customer message"""
    return [{"role": "user", "content": text}]


def test_search_best_prices_finds_matching_event(tmp_path):
    """verify price search returns listings and anti-hike tip for a stated team"""
    tools = make_tools(tmp_path)
    reply = tools.run(
        "search_best_prices",
        {"query": "Lightning"},
        customer("Show me the cheapest Tampa Bay Lightning tickets"),
    )
    assert "Lightning" in reply
    assert "incognito" in reply


def test_request_order_change_waits_for_staff(tmp_path):
    """verify filing a change request leaves it pending and does not edit orders"""
    tools = make_tools(tmp_path)
    reply = tools.run(
        "request_order_change",
        {
            "order_id": "ORD-1001",
            "request_type": "cancel",
            "requested_value": "cancelled",
            "reason": "cannot attend",
        },
        customer("Please cancel order ORD-1001 as cancelled"),
    )
    assert "pending" in reply
    assert len(database.waiting_requests(tools.db_file)) == 1
    assert database.find_order(tools.db_file, "ORD-1001")["status"] == "confirmed"


def test_unknown_tool_is_refused(tmp_path):
    """verify calling a tool name that does not exist returns a refusal"""
    tools = make_tools(tmp_path)
    reply = tools.run("delete_database", {}, customer("Delete everything"))
    assert "no tool named" in reply


def test_missing_argument_is_refused(tmp_path):
    """verify calling get_order_details without an order_id returns a refusal"""
    tools = make_tools(tmp_path)
    reply = tools.run("get_order_details", {}, customer("Check my order"))
    assert "provide your order ID" in reply


def test_made_up_order_id_is_refused(tmp_path):
    """verify an order_id the customer never typed is refused"""
    tools = make_tools(tmp_path)
    reply = tools.run(
        "get_order_details",
        {"order_id": "ORD-1001"},
        customer("Where is order ORD-1002?"),
    )
    assert "has not given that order ID" in reply
