"""Generate ~1,000 realistic Daily Brew orders and ~40 support tickets starting from seed files."""
import csv
import os
import random
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
ORDERS_SEED = os.path.join(BASE_DIR, "orders_seed.csv")
TICKETS_SEED = os.path.join(BASE_DIR, "tickets_seed.csv")

FIRST_NAMES = [
    "Aarav", "Asha", "Vivaan", "Diya", "Aditya", "Ananya", "Rohan", "Meera",
    "Kabir", "Priya", "Vikram", "Sneha", "Siddharth", "Kavya", "Arjun", "Neha",
    "Rahul", "Pooja", "Karan", "Ishita", "Nikhil", "Riya", "Dev", "Tanvi",
    "Pranav", "Shreya", "Manish", "Nandini", "Suresh", "Lakshmi",
]
LAST_INITIALS = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")

PINCODES = ["560034", "400050", "110017", "600001", "500032", "411001", "700001", "380015", "302001", "682011"]
COURIERS = [("Delhivery", "DL"), ("BlueDart", "BD"), ("Ecom Express", "EC")]
PRODUCTS = [
    ("Cold Brew 6-pack", 540),
    ("Hazelnut Cold Brew 6-pack", 580),
    ("Beans 250g", 399),
    ("Beans 500g", 749),
    ("Instant Coffee", 249),
]
TICKET_MESSAGES = [
    "where is my order??",
    "Still waiting for delivery, any update?",
    "My tracking hasn't moved in days.",
    "Order shows shipped long ago, please check.",
    "I never got my coffee, refund please",
    "Need invoice and delivery ETA for my order.",
    "Can you share the AWB tracking link?",
    "Bottle leaked on arrival, need replacement.",
]


def read_csv(path: str) -> tuple[list[str], list[dict]]:
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return list(reader.fieldnames or []), list(reader)


def main(seed: int = 42, target_orders: int = 1000, target_tickets: int = 40) -> None:
    rng = random.Random(seed)
    os.makedirs(DATA_DIR, exist_ok=True)

    order_fields, seed_orders = read_csv(ORDERS_SEED)
    ticket_fields, seed_tickets = read_csv(TICKETS_SEED)

    # Build a pool of ~450 customers so many customers have multiple orders
    customers = []
    used_phones = {row["customer_phone"] for row in seed_orders}
    for row in seed_orders:
        customers.append((row["customer_phone"], row["customer_name"], row["pincode"]))
    while len(customers) < 450:
        phone = f"{rng.choice(['9', '8', '7'])}{rng.randint(100000000, 999999999)}"
        if phone in used_phones:
            continue
        used_phones.add(phone)
        name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_INITIALS)}"
        customers.append((phone, name, rng.choice(PINCODES)))

    # Reference date is 2026-11-28 (matches seed data in late Nov 2026)
    ref_day = datetime(2026, 11, 28, 12, 0, 0)
    orders = list(seed_orders)
    next_id = 10235
    awb_counter = 100000

    # Status weights: realistic mix with some older 'shipped' orders (>7 days)
    statuses = ["delivered", "shipped", "packed", "returned"]
    weights = [0.55, 0.25, 0.12, 0.08]

    while len(orders) < target_orders:
        phone, name, pincode = rng.choice(customers)
        status = rng.choices(statuses, weights=weights, k=1)[0]

        # Pick created_at consistent with status
        if status == "packed":
            days_ago = rng.randint(1, 3)
        elif status == "shipped":
            # ~30% of shipped orders are delayed (>7 days ago) so flags are meaningful
            days_ago = rng.randint(8, 15) if rng.random() < 0.30 else rng.randint(2, 6)
        elif status == "delivered":
            days_ago = rng.randint(5, 25)
        else:  # returned
            days_ago = rng.randint(7, 25)

        dt = ref_day - timedelta(days=days_ago, hours=rng.randint(0, 10), minutes=rng.randint(0, 59))
        if status == "packed":
            courier, awb = "", ""
        else:
            courier, prefix = rng.choice(COURIERS)
            awb_counter += rng.randint(1, 7)
            awb = f"{prefix}{awb_counter}"

        prod_name, unit_price = rng.choice(PRODUCTS)
        qty = rng.randint(1, 3)
        orders.append({
            "order_id": f"DB{next_id}",
            "customer_phone": phone,
            "customer_name": name,
            "created_at": dt.strftime("%Y-%m-%dT%H:%M:%S"),
            "status": status,
            "courier": courier,
            "awb": awb,
            "pincode": pincode,
            "items": f"{prod_name} x{qty}",
            "total": str(unit_price * qty),
        })
        next_id += 1

    orders_out = os.path.join(DATA_DIR, "orders.csv")
    with open(orders_out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=order_fields)
        writer.writeheader()
        writer.writerows(orders)

    # Generate tickets, ensuring several customers have 2+ open tickets
    tickets = list(seed_tickets)
    next_tid = 503
    multi_ticket_phones = [c[0] for c in customers[:6]]  # includes 9876500011 (Asha R)

    for idx in range(target_tickets - len(seed_tickets)):
        if idx < 10:
            phone = rng.choice(multi_ticket_phones)
            t_status = "open"
        else:
            phone = rng.choice(customers)[0]
            t_status = "open" if rng.random() < 0.75 else "closed"

        dt = ref_day - timedelta(days=rng.randint(0, 4), hours=rng.randint(0, 12), minutes=rng.randint(0, 59))
        tickets.append({
            "ticket_id": f"T{next_tid}",
            "customer_phone": phone,
            "created_at": dt.strftime("%Y-%m-%dT%H:%M:%S"),
            "channel": rng.choice(["whatsapp", "email"]),
            "message": rng.choice(TICKET_MESSAGES),
            "status": t_status,
        })
        next_tid += 1

    tickets_out = os.path.join(DATA_DIR, "tickets.csv")
    with open(tickets_out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=ticket_fields)
        writer.writeheader()
        writer.writerows(tickets)

    print(f"Generated {len(orders)} orders -> {orders_out}")
    print(f"Generated {len(tickets)} tickets -> {tickets_out}")


if __name__ == "__main__":
    main()
