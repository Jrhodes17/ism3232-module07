# test_database.py
# Author: James Rhodes

import database


def make_db(tmp_path):
    """create a fresh database with the sample rows for one test"""
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    return db_file


def test_create_tables_twice_adds_no_duplicate_rows(tmp_path):
    """verify calling create_tables twice does not duplicate rows"""
    db_file = make_db(tmp_path)
    first_count = len(database.all_orders(db_file))
    database.create_tables(db_file)
    second_count = len(database.all_orders(db_file))
    assert first_count == second_count


def test_find_order_needs_the_exact_id(tmp_path):
    """verify order lookup requires an exact order_id match"""
    db_file = make_db(tmp_path)
    assert database.find_order(db_file, "ord-1001") is None
    order = database.find_order(db_file, "ORD-1001")
    assert order is not None
    assert order["order_id"] == "ORD-1001"


def test_sql_in_an_order_id_is_just_text(tmp_path):
    """verify SQL injection text in order_id does not return rows"""
    db_file = make_db(tmp_path)
    result = database.find_order(db_file, "ORD-1001' OR '1'='1")
    assert result is None


def test_change_requests_get_ids_and_wait(tmp_path):
    """verify a filed change request gets a pending status and appears in waiting_requests"""
    db_file = make_db(tmp_path)
    req_id = database.add_change_request(
        db_file, "ORD-1001", "cancel", "cancelled", "plans changed"
    )
    req = database.find_request(db_file, req_id)
    assert req is not None
    assert req["status"] == "pending"
    assert len(database.waiting_requests(db_file)) == 1


def test_approve_once_and_reject_leaves_order_alone(tmp_path):
    """verify approving applies once and rejecting leaves the order untouched"""
    db_file = make_db(tmp_path)

    approve_id = database.add_change_request(
        db_file, "ORD-1001", "cancel", "cancelled", "customer requested cancellation"
    )
    assert database.approve_request(db_file, approve_id) is True
    assert database.find_order(db_file, "ORD-1001")["status"] == "cancelled"
    assert database.approve_request(db_file, approve_id) is False

    reject_id = database.add_change_request(
        db_file, "ORD-1002", "price_match", "96.00", "lower listing found"
    )
    original_total = database.find_order(db_file, "ORD-1002")["total_price"]
    assert database.reject_request(db_file, reject_id) is True
    assert database.find_order(db_file, "ORD-1002")["total_price"] == original_total
    assert database.approve_request(db_file, reject_id) is False


def test_status_report_counts_orders(tmp_path):
    """verify order status counts match seeded rows"""
    db_file = make_db(tmp_path)
    report = database.status_report(db_file)
    assert report == [
        {"status": "cancelled", "orders": 1},
        {"status": "confirmed", "orders": 4},
    ]


def test_set_listing_qty(tmp_path):
    """verify updating available_qty changes the target listing"""
    db_file = make_db(tmp_path)
    database.set_listing_qty(db_file, "LST-201", 10)
    assert database.find_listing(db_file, "LST-201")["available_qty"] == 10


def test_set_listing_qty_leaves_other_listings_unchanged(tmp_path):
    """verify updating one listing does not change other listings"""
    db_file = make_db(tmp_path)
    database.set_listing_qty(db_file, "LST-201", 10)
    assert database.find_listing(db_file, "LST-202")["available_qty"] == 4
