"""Flask support tool for Daily Brew ('Where is my order?')."""
from datetime import datetime, timedelta
import os
import re
import sqlite3
from flask import Flask, redirect, render_template, request, url_for
from load_db import DEFAULT_DB, init_db

app = Flask(__name__)

# Fixed reference date so delayed-shipment flags are reproducible; override via ?today=YYYY-MM-DD
DEFAULT_TODAY = "2026-11-28"
SENT_REPLIES: dict[str, dict] = {}


def parse_today(raw_today: str | None) -> tuple[str, str]:
    """Return (today_str, cutoff_iso_for_7d) for delayed-shipment checks."""
    candidate = (raw_today or DEFAULT_TODAY).strip()
    try:
        today_dt = datetime.strptime(candidate, "%Y-%m-%d")
    except ValueError:
        today_dt = datetime.strptime(DEFAULT_TODAY, "%Y-%m-%d")
    cutoff_iso = (today_dt - timedelta(days=7)).strftime("%Y-%m-%dT00:00:00")
    return today_dt.strftime("%Y-%m-%d"), cutoff_iso


def get_conn() -> sqlite3.Connection:
    if not os.path.exists(DEFAULT_DB):
        init_db()
    conn = sqlite3.connect(DEFAULT_DB)
    conn.row_factory = sqlite3.Row
    return conn


def build_suggested_reply(order: dict | None, is_delayed: bool = False) -> str:
    """Generate an editable template reply based on the customer's latest order status."""
    if not order:
        return (
            "Hi there, thanks for reaching out! We couldn't locate an order on this "
            "phone number. Could you please share your order ID (e.g. DB10231) so we can check?"
        )

    name = order["customer_name"]
    oid = order["order_id"]
    items = order["items"]
    courier = order["courier"] or "our courier partner"
    awb = order["awb"] or "N/A"
    status = order["status"]

    if status == "packed":
        return (
            f"Hi {name}, your order {oid} ({items}) is packed and ready for dispatch. "
            "Orders ship in 1–2 business days, and you'll receive tracking details once picked up."
        )
    if status == "shipped":
        if is_delayed:
            return (
                f"Hi {name}, we're sorry for the delay on order {oid} ({items})! "
                f"It shipped via {courier} (AWB: {awb}) on {order['created_at'][:10]} and is past "
                "our usual 3–7 business day window. We're escalating this with the courier and "
                "will update you within 24 hours."
            )
        return (
            f"Hi {name}, your order {oid} ({items}) has been shipped via {courier} "
            f"(AWB: {awb}). Delivery takes 3–7 business days depending on your pin code."
        )
    if status == "delivered":
        return (
            f"Hi {name}, our records show order {oid} ({items}) was delivered via {courier} "
            f"(AWB: {awb}). If you didn't receive it or have any issue, please reply with details "
            "(and a photo within 48h if damaged) so we can help immediately."
        )
    if status == "returned":
        return (
            f"Hi {name}, order {oid} ({items}) was marked as returned with {courier} "
            f"(AWB: {awb}). Please confirm if you prefer a refund (5–7 business days to original "
            "payment method) or a fresh re-shipment, and we'll process it right away."
        )
    return f"Hi {name}, we're checking order {oid} and will update you shortly."


def lookup_customer(conn: sqlite3.Connection, query: str, cutoff_iso: str) -> dict | None:
    """Resolve phone, order_id, or AWB to a customer's full order history (newest first)."""
    q = query.strip()
    if not q:
        return None

    matched_by = None
    matched_order_id = None
    phone = None

    q_upper = q.upper()
    row = conn.execute(
        "SELECT order_id, customer_phone FROM orders WHERE order_id = ?", (q_upper,)
    ).fetchone()
    if row:
        phone = row["customer_phone"]
        matched_by = "order_id"
        matched_order_id = row["order_id"]
    else:
        row = conn.execute(
            "SELECT order_id, customer_phone FROM orders WHERE awb = ?", (q_upper,)
        ).fetchone()
        if row:
            phone = row["customer_phone"]
            matched_by = "awb"
            matched_order_id = row["order_id"]
        else:
            digits = re.sub(r"\D", "", q)
            phone = digits[-10:] if len(digits) >= 10 else q
            matched_by = "phone"

    orders_raw = conn.execute(
        "SELECT * FROM orders WHERE customer_phone = ? ORDER BY created_at DESC", (phone,)
    ).fetchall()
    tickets_raw = conn.execute(
        "SELECT * FROM tickets WHERE customer_phone = ? ORDER BY created_at DESC", (phone,)
    ).fetchall()

    orders = []
    for o in orders_raw:
        od = dict(o)
        od["is_delayed"] = od["status"] == "shipped" and od["created_at"] < cutoff_iso
        orders.append(od)

    tickets = [dict(t) for t in tickets_raw]
    open_count = sum(1 for t in tickets if t["status"] == "open")
    customer_name = orders[0]["customer_name"] if orders else "Unknown Customer"

    return {
        "query": q,
        "matched_by": matched_by,
        "matched_order_id": matched_order_id,
        "phone": phone,
        "customer_name": customer_name,
        "orders": orders,
        "tickets": tickets,
        "open_ticket_count": open_count,
    }


@app.route("/", methods=["GET"])
def index():
    today_str, cutoff_iso = parse_today(request.args.get("today"))
    q = request.args.get("q", "").strip()
    sent_id = request.args.get("sent", "").strip()

    conn = get_conn()
    try:
        search_result = lookup_customer(conn, q, cutoff_iso) if q else None

        # Flag 1: orders shipped > 7 days ago and still not delivered
        delayed_orders = [
            dict(r)
            for r in conn.execute(
                """
                SELECT * FROM orders
                WHERE status = 'shipped' AND created_at < ?
                ORDER BY created_at ASC
                """,
                (cutoff_iso,),
            ).fetchall()
        ]

        # Open ticket counts per customer
        open_counts_rows = conn.execute(
            """
            SELECT customer_phone, COUNT(*) AS cnt, GROUP_CONCAT(ticket_id, ', ') AS ticket_ids
            FROM tickets
            WHERE status = 'open'
            GROUP BY customer_phone
            """
        ).fetchall()
        open_counts = {r["customer_phone"]: dict(r) for r in open_counts_rows}

        # Flag 2: customers with > 1 open ticket
        repeat_customers = []
        for phone, info in open_counts.items():
            if info["cnt"] > 1:
                cust = conn.execute(
                    "SELECT customer_name FROM orders WHERE customer_phone = ? LIMIT 1", (phone,)
                ).fetchone()
                repeat_customers.append({
                    "customer_phone": phone,
                    "customer_name": cust["customer_name"] if cust else "Unknown",
                    "open_count": info["cnt"],
                    "ticket_ids": info["ticket_ids"],
                })
        repeat_customers.sort(key=lambda x: (-x["open_count"], x["customer_phone"]))

        # Open tickets with customer's latest order + status-based suggested reply
        open_tickets_raw = conn.execute(
            "SELECT * FROM tickets WHERE status = 'open' ORDER BY created_at DESC"
        ).fetchall()
        open_tickets = []
        for t in open_tickets_raw:
            td = dict(t)
            latest = conn.execute(
                "SELECT * FROM orders WHERE customer_phone = ? ORDER BY created_at DESC LIMIT 1",
                (td["customer_phone"],),
            ).fetchone()
            latest_dict = dict(latest) if latest else None
            is_delayed = bool(
                latest_dict
                and latest_dict["status"] == "shipped"
                and latest_dict["created_at"] < cutoff_iso
            )
            td["latest_order"] = latest_dict
            td["is_delayed"] = is_delayed
            td["open_count"] = open_counts.get(td["customer_phone"], {}).get("cnt", 1)
            td["suggested_reply"] = build_suggested_reply(latest_dict, is_delayed)
            td["sent_info"] = SENT_REPLIES.get(td["ticket_id"])
            open_tickets.append(td)

        return render_template(
            "index.html",
            today=today_str,
            cutoff_date=cutoff_iso[:10],
            q=q,
            sent_id=sent_id,
            search_result=search_result,
            delayed_orders=delayed_orders,
            repeat_customers=repeat_customers,
            open_tickets=open_tickets,
        )
    finally:
        conn.close()


@app.route("/reply", methods=["POST"])
def send_reply():
    ticket_id = request.form.get("ticket_id", "").strip()
    reply_text = request.form.get("reply_text", "").strip()
    q = request.form.get("q", "").strip()
    today = request.form.get("today", DEFAULT_TODAY).strip()

    if ticket_id and reply_text:
        SENT_REPLIES[ticket_id] = {
            "reply_text": reply_text,
            "sent_at": datetime.now().strftime("%H:%M:%S"),
        }
        print(f"[SUPPORT REPLY LOG] ticket={ticket_id} | text={reply_text}")

    return redirect(url_for("index", q=q, today=today, sent=ticket_id))


if __name__ == "__main__":
    app.run(debug=True, port=5050)
