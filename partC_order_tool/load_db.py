"""Import orders.csv and tickets.csv into an indexed SQLite database."""
import csv
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB = os.path.join(BASE_DIR, "orders.db")
DEFAULT_ORDERS_CSV = os.path.join(BASE_DIR, "data", "orders.csv")
DEFAULT_TICKETS_CSV = os.path.join(BASE_DIR, "data", "tickets.csv")

SCHEMA_SQL = """
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS tickets;

CREATE TABLE orders (
    order_id TEXT PRIMARY KEY,
    customer_phone TEXT NOT NULL,
    customer_name TEXT NOT NULL,
    created_at TEXT NOT NULL,
    status TEXT NOT NULL,
    courier TEXT,
    awb TEXT,
    pincode TEXT,
    items TEXT,
    total INTEGER NOT NULL
);

CREATE TABLE tickets (
    ticket_id TEXT PRIMARY KEY,
    customer_phone TEXT NOT NULL,
    created_at TEXT NOT NULL,
    channel TEXT NOT NULL,
    message TEXT NOT NULL,
    status TEXT NOT NULL
);

-- Indexes for fast support lookups by phone, AWB, newest-first order history, and flags
CREATE INDEX idx_orders_phone ON orders(customer_phone);
CREATE INDEX idx_orders_awb ON orders(awb);
CREATE INDEX idx_orders_phone_created ON orders(customer_phone, created_at DESC);
CREATE INDEX idx_orders_status_created ON orders(status, created_at);
CREATE INDEX idx_tickets_phone_status ON tickets(customer_phone, status);
"""


def init_db(
    db_path: str = DEFAULT_DB,
    orders_csv: str = DEFAULT_ORDERS_CSV,
    tickets_csv: str = DEFAULT_TICKETS_CSV,
) -> tuple[int, int]:
    """Create SQLite tables, load CSV rows, and build indexes."""
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(SCHEMA_SQL)

        with open(orders_csv, newline="", encoding="utf-8") as f:
            orders = [
                (
                    r["order_id"], r["customer_phone"], r["customer_name"],
                    r["created_at"], r["status"], r["courier"], r["awb"],
                    r["pincode"], r["items"], int(r["total"]),
                )
                for r in csv.DictReader(f)
            ]
        conn.executemany(
            "INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            orders,
        )

        with open(tickets_csv, newline="", encoding="utf-8") as f:
            tickets = [
                (
                    r["ticket_id"], r["customer_phone"], r["created_at"],
                    r["channel"], r["message"], r["status"],
                )
                for r in csv.DictReader(f)
            ]
        conn.executemany(
            "INSERT INTO tickets VALUES (?, ?, ?, ?, ?, ?)",
            tickets,
        )
        conn.commit()
        return len(orders), len(tickets)
    finally:
        conn.close()


if __name__ == "__main__":
    n_orders, n_tickets = init_db()
    print(f"Loaded {n_orders} orders and {n_tickets} tickets into {DEFAULT_DB}")
