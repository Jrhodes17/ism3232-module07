# database.py
# Author: James Rhodes

import sqlite3


def query_all(db_file, sql, values=()):
    """run a SELECT and return every row as a dictionary"""
    conn = sqlite3.connect(db_file)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(sql, values).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def query_one(db_file, sql, values=()):
    """run a SELECT and return the first row as a dictionary, or None"""
    rows = query_all(db_file, sql, values)
    if rows == []:
        return None
    return rows[0]


def change(db_file, sql, values=()):
    """run an INSERT or UPDATE, save it, and return the ID of the last row inserted"""
    conn = sqlite3.connect(db_file)
    cursor = conn.execute(sql, values)
    conn.commit()
    row_id = cursor.lastrowid
    conn.close()
    return row_id


def create_tables(db_file):
    """create the tables and the sample rows, unless they are already there"""
    with open("schema.sql") as f:
        script = f.read()
    conn = sqlite3.connect(db_file)
    conn.executescript(script)
    conn.commit()
    conn.close()


def find_event(db_file, event_id):
    """return one event, or None if there is no event with this exact ID"""
    return query_one(db_file, "SELECT * FROM events WHERE event_id = ?", (event_id,))


def all_events(db_file):
    """return all events ordered by date and ID"""
    return query_all(db_file, "SELECT * FROM events ORDER BY event_date, event_id")


def find_listing(db_file, listing_id):
    """return one ticket listing, or None if there is no listing with this exact ID"""
    return query_one(
        db_file, "SELECT * FROM ticket_listings WHERE listing_id = ?", (listing_id,)
    )


def listings_for_event(db_file, event_id):
    """return all ticket listings for one event, sorted lowest price first"""
    return query_all(
        db_file,
        "SELECT * FROM ticket_listings WHERE event_id = ? ORDER BY price_per_ticket ASC, listing_id ASC",
        (event_id,),
    )


def find_order(db_file, order_id):
    """return one order, or None if there is no order with this exact ID"""
    return query_one(db_file, "SELECT * FROM orders WHERE order_id = ?", (order_id,))


def all_orders(db_file):
    """return all orders ordered by order ID"""
    return query_all(db_file, "SELECT * FROM orders ORDER BY order_id")


def add_change_request(
    db_file, order_id, request_type, requested_value, reason, created_at="pending"
):
    """insert a pending change request and return its request_id"""
    next_number = len(query_all(db_file, "SELECT request_id FROM change_requests")) + 1
    request_id = f"REQ-{next_number:03d}"
    change(
        db_file,
        """
        INSERT INTO change_requests (
            request_id, order_id, request_type, requested_value, reason, status, created_at
        ) VALUES (?, ?, ?, ?, ?, 'pending', ?)
        """,
        (request_id, order_id, request_type, str(requested_value), reason, created_at),
    )
    return request_id


def find_request(db_file, request_id):
    """return one change request, or None if no request matches request_id"""
    return query_one(
        db_file, "SELECT * FROM change_requests WHERE request_id = ?", (request_id,)
    )


def waiting_requests(db_file):
    """return all change requests still waiting for staff review"""
    return query_all(
        db_file,
        "SELECT * FROM change_requests WHERE status = 'pending' ORDER BY request_id ASC",
    )


def approve_request(db_file, request_id):
    """approve a pending request once and apply its change to orders"""
    req = find_request(db_file, request_id)
    if req is None or req["status"] != "pending":
        return False

    order = find_order(db_file, req["order_id"])
    if order is None:
        return False

    req_type = req["request_type"]
    if req_type == "cancel":
        change(
            db_file,
            "UPDATE orders SET status = 'cancelled' WHERE order_id = ?",
            (req["order_id"],),
        )
    elif req_type == "price_match":
        new_price_per_ticket = float(req["requested_value"])
        new_total = round(new_price_per_ticket * order["quantity"], 2)
        change(
            db_file,
            "UPDATE orders SET total_price = ? WHERE order_id = ?",
            (new_total, req["order_id"]),
        )
    else:
        return False

    change(
        db_file,
        "UPDATE change_requests SET status = 'approved' WHERE request_id = ? AND status = 'pending'",
        (request_id,),
    )
    return True


def reject_request(db_file, request_id):
    """reject a pending request without changing the order"""
    req = find_request(db_file, request_id)
    if req is None or req["status"] != "pending":
        return False

    change(
        db_file,
        "UPDATE change_requests SET status = 'rejected' WHERE request_id = ? AND status = 'pending'",
        (request_id,),
    )
    return True


def status_report(db_file):
    """return how many orders have each status"""
    sql = (
        "SELECT status, COUNT(*) AS orders FROM orders GROUP BY status ORDER BY status"
    )
    return query_all(db_file, sql)


def listing_ids(db_file):
    """return all ticket listing IDs in sorted order"""
    rows = query_all(
        db_file, "SELECT listing_id FROM ticket_listings ORDER BY listing_id"
    )
    return [row["listing_id"] for row in rows]


def set_listing_qty(db_file, listing_id, available_qty):
    """set how many tickets are available for one listing"""
    change(
        db_file,
        "UPDATE ticket_listings SET available_qty = ? WHERE listing_id = ?",
        (available_qty, listing_id),
    )


def reset_database(db_file):
    """Delete all four tables, then build them again from schema.sql."""
    conn = sqlite3.connect(db_file)
    conn.execute("DROP TABLE IF EXISTS change_requests")
    conn.execute("DROP TABLE IF EXISTS orders")
    conn.execute("DROP TABLE IF EXISTS ticket_listings")
    conn.execute("DROP TABLE IF EXISTS events")
    conn.commit()
    conn.close()
    create_tables(db_file)
