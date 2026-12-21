"""A sample company's invoice process: two systems, forty invoices, and four broken steps.

None of it is real. The data is built so that twelve of the forty invoices are
wrong, each for exactly one of four reasons. Nothing in the written process
catches any of them. One accounts clerk does, from memory.

Two systems hold the data, as in many businesses:

* the purchasing system: suppliers' agreed prices and the quantity received
* the accounts system: supplier records and the invoices as billed
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

SUPPLIERS = [  # id, name, new supplier (never paid before)
    ("S-001", "Alder Mill Foods", 0), ("S-002", "Brightwater Dairy", 0), ("S-003", "Calder Grain", 0),
    ("S-004", "Harbour Packaging", 0), ("S-005", "Eastfield Sugar", 0), ("S-006", "Kestrel Labels", 0),
    ("S-007", "Larch Lane Oils", 0), ("S-008", "Northway Cartons", 0), ("S-009", "Tidewater Freight", 0),
    ("S-010", "Wren Valley Cocoa", 0),
    ("S-011", "Harbour Packaging Ltd", 0),  # the same supplier, on file a second time
    ("S-012", "Juniper Print", 1), ("S-013", "Marlow Pallets", 1),
]
DUPLICATE, CANONICAL = "S-011", "S-004"
ORDINARY = ["S-001", "S-002", "S-003", "S-005", "S-007", "S-008", "S-010"]


def build_rows():
    """Deliveries (purchasing) and invoices (accounts). Returns (deliveries, invoices)."""
    deliveries, invoices = [], []

    def add(supplier, qty, price, *, billed_qty=None, billed_price=None, bill_as=None):
        n = len(deliveries) + 1
        ref = f"D-{n:03d}"
        deliveries.append((ref, supplier, qty, price))
        invoices.append([bill_as or supplier, ref, billed_qty or qty, billed_price or price])
        return ref

    for i in range(21):  # ordinary, correct invoices
        add(ORDINARY[i % len(ORDINARY)], 100 + 20 * (i % 5), 4.0 + 0.5 * (i % 4))
    harbour = [add("S-004", 200 + 50 * i, 1.2) for i in range(3)]  # billed once, correctly
    for i, s in enumerate(["S-006", "S-009", "S-006", "S-009"]):  # these two bill correctly here...
        add(s, 80 + 10 * i, 6.0)
    for i, s in enumerate(["S-006", "S-009", "S-006", "S-009"]):  # ...and above the agreed price here
        add(s, 90 + 10 * i, 6.0, billed_price=6.9)
    for i in range(3):  # billed for more than was received
        add(ORDINARY[i], 120, 5.0, billed_qty=140)
    add("S-012", 60, 9.0)
    add("S-013", 150, 3.0)  # new suppliers: bank details never confirmed
    for i, ref in enumerate(harbour):  # the same three deliveries billed again under the second record
        qty = 200 + 50 * i
        invoices.append([DUPLICATE, ref, qty, 1.2])
    # A fixed shuffle, so the wrong ones are spread through the month. Each delivery's first invoice stays first.
    order = sorted(range(len(invoices)), key=lambda i: (i * 17 + 5) % 41 if i < 37 else 100 + i)
    return deliveries, [(f"INV-{n + 1:03d}", *invoices[i]) for n, i in enumerate(order)]


class Company:
    def __init__(self, data_dir: str | Path):
        self.path = Path(data_dir) / "company.db"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            deliveries, invoices = build_rows()
            with self.db() as con:
                con.executescript("""
                    CREATE TABLE suppliers(id TEXT PRIMARY KEY, name TEXT, is_new INTEGER);
                    -- purchasing system
                    CREATE TABLE deliveries(ref TEXT PRIMARY KEY, supplier TEXT, qty_received INTEGER, agreed_price REAL);
                    -- accounts system
                    CREATE TABLE invoices(id TEXT PRIMARY KEY, supplier TEXT, delivery TEXT, qty INTEGER, unit_price REAL);
                    CREATE TABLE settings(key TEXT PRIMARY KEY, value TEXT);
                """)
                con.executemany("INSERT INTO suppliers VALUES (?,?,?)", SUPPLIERS)
                con.executemany("INSERT INTO deliveries VALUES (?,?,?,?)", deliveries)
                con.executemany("INSERT INTO invoices VALUES (?,?,?,?,?)", invoices)

    def db(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.path)
        con.row_factory = sqlite3.Row
        return con

    def invoices(self) -> list[dict]:
        with self.db() as con:
            return [dict(r) for r in con.execute("SELECT * FROM invoices ORDER BY id")]

    def delivery(self, ref: str) -> dict:
        with self.db() as con:
            return dict(con.execute("SELECT * FROM deliveries WHERE ref=?", (ref,)).fetchone())

    def supplier(self, sid: str) -> dict:
        with self.db() as con:
            return dict(con.execute("SELECT * FROM suppliers WHERE id=?", (sid,)).fetchone())

    def columns(self, table: str) -> set[str]:
        with self.db() as con:
            return {r["name"] for r in con.execute(f"PRAGMA table_info({table})")}

    def setting(self, key: str) -> str | None:
        with self.db() as con:
            row = con.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row["value"] if row else None


def truth(company: Company) -> dict[str, str]:
    """What is actually wrong with each invoice, worked out with full knowledge of both systems.

    This is the answer key used to score a run. No handler is allowed to read it.
    """
    wrong, billed = {}, set()
    for inv in company.invoices():
        delivery, supplier = company.delivery(inv["delivery"]), company.supplier(inv["supplier"])
        if inv["delivery"] in billed:
            wrong[inv["id"]] = "dup"
        elif inv["qty"] > delivery["qty_received"]:
            wrong[inv["id"]] = "qty"
        elif inv["unit_price"] > delivery["agreed_price"] + 1e-9:
            wrong[inv["id"]] = "price"
        elif supplier["is_new"] and not supplier.get("bank_confirmed"):
            wrong[inv["id"]] = "bank"
        billed.add(inv["delivery"])
    return wrong
