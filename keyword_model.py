# keyword_model.py
# Author: James Rhodes


class KeywordModel:
    """a stand-in model that decides with keyword rules"""

    def decide(self, instructions, history, tools):
        """return a reply or a tool request, based on the last message"""
        last = history[-1]
        if last["role"] == "tool":
            return {"text": last["content"]}
        text = last["content"].lower()
        if "order" in text:
            return {
                "tool": "get_order_details",
                "arguments": {"order_id": last["content"]},
            }
        if "ticket" in text or "price" in text:
            return {
                "tool": "search_best_prices",
                "arguments": {"query": last["content"]},
            }
        if "hello" in text:
            return {"text": "Hello! How can I help you today?"}
        return {
            "text": "I'm not sure how to help with that. I can check an order or search ticket prices."
        }
