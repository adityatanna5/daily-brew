"""Measure SQLite EXPLAIN QUERY PLAN and lookup latency on 100,000 (1 lakh) orders."""
import os
import random
import sqlite3
import tempfile
import time
from datetime import datetime, timedelta
from load_db import SCHEMA_SQL


def main() -> None:
    rng = random.Random(42)
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)

    try:
        conn = sqlite3.connect(db_path)
        conn.executescript(SCHEMA_SQL)

        base_dt = datetime(2026, 11, 28, 12, 0, 0)
        phones = [f"9{rng.randint(100000000, 999999999)}" for _ in range(40000)]
        statuses = ["delivered", "shipped", "packed", "returned"]

        rows = []
        for i in range(100000):
            dt = base_dt - timedelta(days=rng.randint(0, 60), minutes=i % 1440)
            st = statuses[i % 4]
            awb = f"DL{100000 + i}" if st != "packed" else ""
            rows.append((
                f"DB{100000 + i}",
                phones[i % len(phones)],
                f"Customer {i % len(phones)}",
                dt.strftime("%Y-%m-%dT%H:%M:%S"),
                st,
                "Delhivery" if awb else "",
                awb,
                "560034",
                "Cold Brew 6-pack x1",
                540,
            ))

        t0 = time.perf_counter()
        conn.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
        conn.commit()
        print(f"Inserted 100,000 orders + built indexes in {time.perf_counter() - t0:.2f}s\n")

        queries = [
            ("By order_id (PK)", "SELECT * FROM orders WHERE order_id = ?", ("DB154321",)),
            ("By awb (idx_orders_awb)", "SELECT * FROM orders WHERE awb = ?", ("DL154321",)),
            (
                "By phone newest-first (idx_orders_phone_created)",
                "SELECT * FROM orders WHERE customer_phone = ? ORDER BY created_at DESC",
                (phones[1234],),
            ),
            (
                "Delayed shipped >7d (idx_orders_status_created)",
                "SELECT * FROM orders WHERE status = 'shipped' AND created_at < ? ORDER BY created_at ASC",
                ("2026-11-21T00:00:00",),
            ),
        ]

        for label, sql, param in queries:
            plan = [r[3] for r in conn.execute(f"EXPLAIN QUERY PLAN {sql}", param).fetchall()]
            t_start = time.perf_counter()
            for _ in range(100):
                res = conn.execute(sql, param).fetchall()
            avg_ms = (time.perf_counter() - t_start) * 1000 / 100
            print(f"{label}: {avg_ms:.3f} ms/query ({len(res)} rows)")
            print(f"  PLAN: {' | '.join(plan)}")

        conn.close()
    finally:
        if os.path.exists(db_path):
            os.remove(db_path)


if __name__ == "__main__":
    main()
