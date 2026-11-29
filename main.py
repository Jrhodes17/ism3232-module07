# main.py
# Author: James Rhodes

import database
from agent import SupportChatbot
from fallback_model import FallbackModel
from keyword_model import KeywordModel
from ollama_model import OllamaModel
from settings import DB_FILE, INSTRUCTIONS, MODEL_NAME
from tools import BestPricedTools


def main():
    """initialize the database, run the chat loop, and run staff review"""
    database.create_tables(DB_FILE)
    tools = BestPricedTools(DB_FILE)
    model = FallbackModel(OllamaModel(MODEL_NAME), KeywordModel())
    bot = SupportChatbot("Reggie", INSTRUCTIONS, tools, model)

    print("Type a message, or type quit to stop.")
    user_message = input("You: ")
    while user_message != "quit":
        print(f"{bot.name}: {bot.respond(user_message)}")
        user_message = input("You: ")

    print(f"Messages in this conversation: {len(bot.history)}")

    print("Staff review")
    for request in database.waiting_requests(DB_FILE):
        req_id = request["request_id"]
        print(
            f"Request {req_id}: order {request['order_id']} "
            f"({request['request_type']} -> {request['requested_value']})"
        )
        answer = input("Approve? yes or no: ").strip().lower()
        if answer == "yes":
            print(database.approve_request(DB_FILE, req_id))
        else:
            print(database.reject_request(DB_FILE, req_id))


if __name__ == "__main__":
    main()
