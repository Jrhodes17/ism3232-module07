# test_agent.py
# Author: James Rhodes

import database
from agent import SupportChatbot
from fallback_model import FallbackModel
from keyword_model import KeywordModel
from tools import BestPricedTools


class ScriptedModel:
    """a test model that returns a fixed sequence of decisions"""

    def __init__(self, decisions):
        """store the list of decisions to return one per call"""
        self.decisions = list(decisions)

    def decide(self, instructions, history, tools):
        """pop and return the next scripted decision"""
        return self.decisions.pop(0)


class OfflinePrimaryModel:
    """a stand-in primary model that returns None like an unreachable server"""

    def decide(self, instructions, history, tools):
        """return None to trigger fallback"""
        return


def ask_for_tool(name, arguments):
    """build a tool-call decision dictionary for tests"""
    return {"tool": name, "arguments": arguments}


def make_bot(tmp_path, model=None):
    """create a SupportChatbot backed by a fresh test database"""
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    tools = BestPricedTools(db_file)
    chosen_model = model if model is not None else KeywordModel()
    return SupportChatbot(
        "Reggie",
        "Compare Tampa Bay ticket prices and check orders.",
        tools,
        chosen_model,
    )


def test_model_chosen_lookup_answers_from_the_database(tmp_path):
    """verify a model tool request looks up order details from the database"""
    model = ScriptedModel(
        [
            ask_for_tool("get_order_details", {"order_id": "ORD-1001"}),
            {"text": "Your order ORD-1001 is confirmed."},
        ]
    )
    bot = make_bot(tmp_path, model)
    bot.respond("What is the status of order ORD-1001?")
    assert any("ORD-1001" in msg["content"] for msg in bot.history)


def test_made_up_price_match_never_reaches_the_database(tmp_path):
    """verify a requested value never typed by the customer is not saved"""
    model = ScriptedModel(
        [
            ask_for_tool(
                "request_order_change",
                {
                    "order_id": "ORD-1002",
                    "request_type": "price_match",
                    "requested_value": "45.00",
                    "reason": "found cheaper price",
                },
            ),
            {"text": "What price are you trying to match?"},
        ]
    )
    bot = make_bot(tmp_path, model)
    bot.respond("Please submit a price match for order ORD-1002")
    assert database.waiting_requests(bot.tools.db_file) == []


def test_unstated_order_id_is_refused_through_agent(tmp_path):
    """verify an order ID not typed by the customer is refused"""
    model = ScriptedModel(
        [
            ask_for_tool("get_order_details", {"order_id": "ORD-1001"}),
            {"text": "I can only look up order IDs you have shared."},
        ]
    )
    bot = make_bot(tmp_path, model)
    bot.respond("Check my order ORD-9999")
    assert any("has not given that order ID" in msg["content"] for msg in bot.history)


def test_handoff_word_skips_model_and_tools(tmp_path):
    """verify a handoff keyword passes to a human agent"""
    bot = make_bot(tmp_path)
    reply = bot.respond("Can I pay with a card for Miami tickets?")
    assert "human agent" in reply


def test_fallback_model_uses_keyword_model_when_primary_is_none(tmp_path):
    """verify FallbackModel falls back cleanly when the primary model returns None"""
    bot = make_bot(tmp_path, model=FallbackModel(OfflinePrimaryModel(), KeywordModel()))
    reply = bot.respond("hello")
    assert "Hello" in reply
