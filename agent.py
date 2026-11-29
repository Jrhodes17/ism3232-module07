# agent.py
# Author: James Rhodes

HANDOFF_WORDS = [
    "payment",
    "card",
    "miami",
    "orlando",
    "jacksonville",
    "concert",
    "flight",
    "hotel",
]
MAX_TOOL_ROUNDS = 3


class SupportChatbot:
    """a support chatbot where the model decides and the toolbox checks every tool request"""

    def __init__(self, name, instructions, tools, model):
        """set up one chatbot with its own name, instructions, tools, model, and history"""
        self.name = name
        self.instructions = instructions
        self.tools = tools
        self.model = model
        self.history = []

    def respond(self, user_message):
        """record the user message, choose a reply, record it, and return it"""
        self.history.append({"role": "user", "content": user_message})
        reply = self.choose_reply(user_message)
        self.history.append({"role": "assistant", "content": reply})
        return reply

    def choose_reply(self, user_message):
        """pass out-of-scope or payment questions to a person and send everything else to the model"""
        if self.needs_human(user_message.lower()):
            return "I can't help with that here. I'm passing you to a human agent."
        return self.model_reply()

    def needs_human(self, text):
        """return True if the message is about something a person must handle"""
        for word in HANDOFF_WORDS:
            if word in text:
                return True
        return False

    def model_reply(self):
        """ask the model, run each tool it asks for, and ask again up to a limit"""
        rounds = 0
        while rounds < MAX_TOOL_ROUNDS:
            tool_list = self.tools.tool_list()
            decision = self.model.decide(self.instructions, self.history, tool_list)
            if decision is None:
                return "Sorry, I can't answer that right now. Please try again in a moment."
            if "text" in decision:
                return decision["text"]
            name = decision["tool"]
            arguments = decision["arguments"]
            result = self.tools.run(name, arguments, self.history)
            self.history.append(
                {
                    "role": "tool",
                    "tool_name": name,
                    "arguments": arguments,
                    "content": result,
                }
            )
            rounds += 1
        return "Sorry, I couldn't finish that. I'm passing you to a human agent."

    def count_user_messages(self):
        """return how many messages the user has sent so far"""
        count = 0
        for message in self.history:
            if message["role"] == "user":
                count += 1
        return count
