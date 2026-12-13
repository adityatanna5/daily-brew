# Phase 3C: "Where is my order?" support tool (choose A OR C)
Folder: `partC_order_tool/`. Python + SQLite + Flask (simple web page) or CLI.

1. `data/orders.csv` and `data/tickets.csv`: start from the 4 sample orders + 2 tickets in the assignment (already provided in this folder as seed files). `gen_data.py` (seeded random) grows orders to ~1,000 rows: realistic Indian names, 10-digit phones (some customers with multiple orders), pincodes, couriers (Delhivery/BlueDart/Ecom Express), AWBs, items, totals, statuses (packed/shipped/delivered/returned) with dates consistent with status. Also ~40 tickets, some customers with 2+ open tickets.
2. `load_db.py`: import CSVs into SQLite with indexes on customer_phone, order_id (PK), awb, and (customer_phone, created_at).
3. Search: by phone, order ID, or AWB -> show ALL of that customer's orders, newest first.
4. Suggested reply: for each open ticket, show latest order + a template reply by status (packed/shipped/delivered/returned), editable textarea before "send" (send can be a no-op/log).
5. Flags: shipped >7 days ago and not delivered (use a fixed "today" constant or `?today=` param so results are reproducible); customers with >1 open ticket.
6. README answer: with 1 lakh orders is search still fast? Yes with SQLite B-tree indexes on phone/order_id/awb (O(log n) lookups vs O(n) scan); show `EXPLAIN QUERY PLAN` output; optionally measure with a 100k-row generated DB and report real timing.
STOP and report.
