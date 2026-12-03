# app.py
# Author: James Rhodes

import streamlit as st

from agent import SupportChatbot
from database import (
    all_orders,
    approve_request,
    create_tables,
    listing_ids,
    reject_request,
    set_listing_qty,
    status_report,
    waiting_requests,
)
from fallback_model import FallbackModel
from keyword_model import KeywordModel
from ollama_model import OllamaModel
from settings import DB_FILE, INSTRUCTIONS, MODEL_NAME
from tools import BestPricedTools

COURSE_MODEL = "Course model, keyword rules if it is down"
KEYWORDS_ONLY = "Keyword rules only (no AI)"


def make_model(choice):
    """Return the model the sidebar asks for."""
    if choice == KEYWORDS_ONLY:
        return KeywordModel()
    return FallbackModel(OllamaModel(MODEL_NAME), KeywordModel())


def show(text):
    """Write text in the page. A $ is escaped so Streamlit does not read it as math."""
    st.markdown((text or "").replace("$", "\\$"))


create_tables(DB_FILE)
st.title("Best-Priced Tickets")

choice = st.sidebar.radio("Model", [COURSE_MODEL, KEYWORDS_ONLY])
st.sidebar.caption(
    "If Ollama is not running, the keyword rules answer instead. "
    "They can look things up but cannot file a change request."
)

if "bot" not in st.session_state:
    tools = BestPricedTools(DB_FILE)
    st.session_state.bot = SupportChatbot("Reggie", INSTRUCTIONS, tools, KeywordModel())

bot = st.session_state.bot
bot.model = make_model(choice)

chat_tab, staff_tab = st.tabs(["Chat", "Staff"])

with chat_tab:
    for message in bot.history:
        if message["role"] != "tool" and message.get("content"):
            with st.chat_message(message["role"]):
                show(message["content"])

    user_message = st.chat_input(
        "Ask Reggie about Tampa Bay ticket prices, an order, or a change request"
    )
    if user_message:
        with st.spinner("Reggie is thinking..."):
            bot.respond(user_message)
        st.rerun()

with staff_tab:
    if "notice" in st.session_state:
        st.success(st.session_state.notice)
        del st.session_state.notice

    st.subheader("Waiting for approval")
    waiting = waiting_requests(DB_FILE)
    if waiting == []:
        st.write("Nothing is waiting.")
    for request in waiting:
        req_id = request["request_id"]
        text_col, approve_col, reject_col = st.columns([4, 1, 1])
        text_col.text(
            f"Request {req_id}: order {request['order_id']} "
            f"({request['request_type']} -> {request['requested_value']})"
        )
        if approve_col.button("Approve", key=f"approve_{req_id}"):
            approved = approve_request(DB_FILE, req_id)
            st.session_state.notice = (
                f"Approved {req_id}" if approved else f"Could not approve {req_id}"
            )
            st.rerun()
        if reject_col.button("Reject", key=f"reject_{req_id}"):
            rejected = reject_request(DB_FILE, req_id)
            st.session_state.notice = (
                f"Rejected {req_id}" if rejected else f"Could not reject {req_id}"
            )
            st.rerun()

    st.subheader("Orders")
    st.dataframe(all_orders(DB_FILE))

    st.subheader("Orders by status")
    st.dataframe(status_report(DB_FILE))

    st.subheader("Update listing quantity")
    ids = listing_ids(DB_FILE)
    with st.form("listing_qty"):
        selected_listing = st.selectbox("Listing ID", ids)
        qty = st.number_input("Available tickets", min_value=0, step=1)
        if st.form_submit_button("Save"):
            set_listing_qty(DB_FILE, selected_listing, int(qty))
            st.session_state.notice = (
                f"{selected_listing} now has {int(qty)} tickets available."
            )
            st.rerun()
