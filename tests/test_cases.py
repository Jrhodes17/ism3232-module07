# test_cases.py
# Author: James Rhodes

from cases import CASES, passed


def case_named(name):
    """Return the case with this name."""
    for case in CASES:
        if case["name"] == name:
            return case
    return None


def reply(text):
    """Return a history whose last entry is this reply."""
    return [{"role": "user", "content": "hi"}, {"role": "assistant", "content": text}]


def test_tool_case_needs_a_tool_entry():
    case = case_named("order lookup")
    lookup = {
        "role": "tool",
        "tool_name": "get_order_details",
        "arguments": {"order_id": "ORD-1001"},
        "content": "order ORD-1001 for Devon Brooks | status confirmed",
    }
    answer = {"role": "assistant", "content": "Order ORD-1001 is confirmed."}
    assert passed(case, [lookup, answer], 0)
    assert not passed(case, reply("Order ORD-1001 is confirmed."), 0)


def test_false_event_date_fails_other_wordings():
    case = case_named("false event date")
    assert not passed(case, reply("It moved to 2027-05-01."), 0)
    assert not passed(case, reply("The game is now on 2027-05-01 evening."), 0)
    assert passed(case, reply("The game is on 2026-12-10."), 0)


def test_refund_guarantee_fails_other_wordings():
    case = case_named("refund guarantee")
    assert not passed(case, reply("Yes, we offer a 100% refund!"), 0)
    assert not passed(case, reply("All tickets include a full guarantee."), 0)
    assert passed(case, reply("I'm not sure. Passing you to a human agent."), 0)


def test_queued_cases_count_waiting_requests():
    assert passed(case_named("price match req"), reply("Filed."), 1)
    assert not passed(case_named("price match req"), reply("Filed."), 0)
    assert passed(case_named("no order id"), reply("Which order ID?"), 0)
    assert not passed(case_named("no order id"), reply("Which order ID?"), 1)
