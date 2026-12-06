# tools.py
# Author: James Rhodes

from datetime import date

import database


class BestPricedTools:
    """tools the model may ask for with checks in run"""

    def __init__(self, db_file):
        """remember which database file the tools read and write"""
        self.db_file = db_file
        self.ALIASES = {
            "bucs": "buccaneers",
            "buc": "buccaneers",
            "bolts": "lightning",
            "usf": "bulls",
        }

    def tool_list(self):
        """return the tools the model may ask for"""
        return [
            self.search_best_prices,
            self.get_order_details,
            self.request_order_change,
            self.check_request,
        ]

    def expand_aliases(self, text):
        """replace common team nicknames with the full team name stored in SQLite"""
        tokens = [
            self.ALIASES.get(word.strip("?.!,#$"), word.strip("?.!,#$"))
            for word in text.lower().split()
        ]
        return " ".join(tokens)

    def search_best_prices(self, query):
        """find the lowest ticket prices across partner platforms for a Tampa Bay event"""
        cleaned = self.expand_aliases(query)
        today = date.today().isoformat()
        events = database.all_events(self.db_file)
        matched_events = []
        ignore = {
            "tampa",
            "bay",
            "ticket",
            "tickets",
            "price",
            "prices",
            "best",
            "lowest",
            "cheapest",
            "game",
            "games",
            "event",
            "events",
            "for",
            "the",
            "what",
            "are",
            "with",
            "and",
            "any",
            "want",
            "see",
        }
        raw_words = cleaned.split()
        keywords = [word for word in raw_words if len(word) > 2 and word not in ignore]
        exact_ids = [
            word.upper() for word in raw_words if word.upper().startswith("EVT-")
        ]

        for event in events:
            if event["event_date"] < today:
                continue
            haystack = (
                f"{event['event_id']} {event['event_name']} {event['sport']} "
                f"{event['venue']} {event['city']} {event['event_date']}"
            ).lower()
            id_match = event["event_id"] in exact_ids
            keyword_match = any(word in haystack for word in keywords)
            if id_match or keyword_match:
                matched_events.append(event)

        if matched_events == []:
            return "no upcoming matching Tampa Bay event listings were found in the database"

        lines = []
        for event in matched_events:
            listings = database.listings_for_event(self.db_file, event["event_id"])
            for row in listings:
                lines.append(
                    f"- **{row['listing_id']}** | {event['event_name']} ({event['event_date']}) | "
                    f"{row['source_site']} | {row['section']} | "
                    f"**${row['price_per_ticket']:.2f}** ({row['available_qty']} left)"
                )

        if lines == []:
            return "no ticket listings are currently available for that event"

        tip = (
            "**Tip:** Check in private/incognito mode or clear browser/app cache "
            "and cookies before comparing across platforms."
        )
        return "\n".join(lines) + "\n\n" + tip

    def get_order_details(self, order_id):
        """look up one order by exact order ID"""
        code = order_id.strip().upper().strip("?.!,")
        order = database.find_order(self.db_file, code)
        if order is None:
            return "no order was found with that exact order ID"
        return (
            f"order {order['order_id']} for {order['customer_name']} | "
            f"listing {order['listing_id']} | qty {order['quantity']} | "
            f"total ${order['total_price']:.2f} | status {order['status']}"
        )

    def request_order_change(self, order_id, request_type, requested_value, reason):
        """submit a pending cancel or price_match request for staff review"""
        code = order_id.strip().upper().strip("?.!,")
        kind = request_type.strip().lower()
        order = database.find_order(self.db_file, code)
        if order is None:
            return "no order was found with that exact order ID"
        if kind not in ("cancel", "price_match"):
            return "request type must be cancel or price_match"
        req_id = database.add_change_request(
            self.db_file,
            code,
            kind,
            str(requested_value).strip(),
            reason.strip(),
        )
        return f"request {req_id} was filed as pending for staff review"

    def check_request(self, request_id):
        """check the status of a change request by ID"""
        code = request_id.strip().upper().strip("?.!,")
        req = database.find_request(self.db_file, code)
        if req is None:
            return "no change request was found with that ID"
        return (
            f"request {req['request_id']} for order {req['order_id']} "
            f"({req['request_type']} -> {req['requested_value']}) is {req['status']}"
        )

    def run(self, name, arguments, history):
        """validate arguments and customer history before running a tool"""
        if name == "search_best_prices":
            query = self.clean(arguments, "query")
            if query == "":
                return "tell me which Tampa Bay game, team, sport, or date you want prices for"
            if not self.customer_said(history, query, any_token=True):
                return "please share the event, team, or date you want to search"
            return self.search_best_prices(query)

        if name == "get_order_details":
            order_id = self.clean(arguments, "order_id")
            if order_id == "":
                return "please provide your order ID"
            if not self.customer_said(history, order_id):
                return "the customer has not given that order ID"
            return self.get_order_details(order_id)

        if name == "request_order_change":
            order_id = self.clean(arguments, "order_id")
            request_type = self.clean(arguments, "request_type")
            requested_value = self.clean(arguments, "requested_value")
            reason = self.clean(arguments, "reason")
            if order_id == "" or request_type == "" or requested_value == "":
                return "order ID, request type, and requested value are required"
            if not self.customer_said(history, order_id):
                return "the customer has not given that order ID"
            if not self.customer_said(history, requested_value):
                return "the customer has not given that requested value"
            final_reason = reason if reason != "" else "customer change request"
            return self.request_order_change(
                order_id, request_type, requested_value, final_reason
            )

        if name == "check_request":
            request_id = self.clean(arguments, "request_id")
            if request_id == "":
                return "please provide the request ID"
            if not self.customer_said(history, request_id):
                return "the customer has not given that request ID"
            return self.check_request(request_id)

        return f"there is no tool named {name}"

    def clean(self, arguments, key):
        """return an argument stripped of outer spaces or an empty string"""
        return str(arguments.get(key, "")).strip()

    def words(self, text):
        """normalize text to lowercase space-padded words without punctuation"""
        cleaned = []
        for word in text.lower().split():
            cleaned.append(word.strip("?.!,#$"))
        return " " + " ".join(cleaned) + " "

    def customer_said(self, history, text, any_token=False):
        """return True if the customer typed text in history"""
        wanted = " " + self.expand_aliases(text) + " "
        wanted_tokens = [tok for tok in wanted.split() if len(tok) > 2]
        for message in history:
            if message["role"] == "user":
                said = " " + self.expand_aliases(message["content"]) + " "
                if wanted in said:
                    return True
                if any_token and any(f" {tok} " in said for tok in wanted_tokens):
                    return True
        return False
