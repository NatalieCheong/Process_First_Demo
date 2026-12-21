"""The invoice process: what is written down, what the clerk knows, and the four repairs.

The written process starts as four steps. An agent, or a stand-in covering for
the clerk, can only follow what is written. The clerk also carries four things
in their head. Each repair moves one of them out of the clerk's head and into
the data or the written process, where anyone, or any agent, can use it.
"""
from __future__ import annotations

from .company import CANONICAL, DUPLICATE, Company

BASE_STEPS = ["Receive the invoice.", "Match it to a purchase order.", "Enter it in the accounts system.", "Pay it on the due date."]

QUESTIONS = [
    {"ask": "Which results do you re-check yourself before passing them on?",
     "shows": "A step that produces wrong results often enough to need a person",
     "answer": "\"Anything from Harbour Packaging, because they are on file twice and things get billed twice. "
               "And every quantity, because the two systems never match.\""},
    {"ask": "What does this job need that exists only in your head?",
     "shows": "Knowledge the process depends on and an agent will never have",
     "answer": "\"Which suppliers bill above the agreed price. There are two of them. I just know to look.\""},
    {"ask": "What goes wrong in the weeks you are away?",
     "shows": "A step that depends on one person being present",
     "answer": "\"New suppliers get paid without anyone confirming their bank details. I always phone them. Nobody else does.\""},
]

FINDINGS = [
    {"id": "dup", "q": 0, "title": "One supplier is on file twice", "work": "Fix the step",
     "detail": "Harbour Packaging has two supplier records, so the same delivery can be invoiced under both.",
     "act": "Merge the two supplier records",
     "done": "The two records are merged. A repeat invoice now shows up as a plain duplicate.",
     "rule": "Refuse an invoice if the same supplier has already billed that delivery."},
    {"id": "qty", "q": 0, "title": "Two systems disagree on quantities", "work": "Make the data agree",
     "detail": "The accounts system shows the quantity invoiced. The purchasing system shows the quantity received. They often differ.",
     "act": "Make purchasing the source for quantities",
     "done": "Purchasing is now the one source for quantity received, and accounts follows it.",
     "rule": "Pay for the quantity received in the purchasing system, not the quantity invoiced."},
    {"id": "price", "q": 1, "title": "Two suppliers need a second look", "work": "Write down what remains",
     "detail": "Two suppliers often bill above the agreed price. Only the clerk knows which two.",
     "act": "Write the price rule",
     "done": "The rule is written down and applies to every supplier, not just the two the clerk remembers.",
     "rule": "Compare each unit price with the agreed price list. Hold the invoice if it is higher."},
    {"id": "bank", "q": 2, "title": "New suppliers are checked by phone, by one person",
     "work": "Make the step work without that person",
     "detail": "The clerk phones each new supplier to confirm its bank details. Nobody else does.",
     "act": "Add a \"bank details confirmed\" field",
     "done": "A supplier cannot be paid for the first time until the field is filled in, whoever is at work.",
     "rule": "Hold the first payment to a supplier until \"bank details confirmed\" is filled in."},
]
IDS = [f["id"] for f in FINDINGS]

# What the clerk knows and never wrote down.
CLERK_KNOWS = {"on_file_twice": {CANONICAL, DUPLICATE}, "bills_high": {"S-006", "S-009"}}


# ----------------------------------------------------------------------------- the repairs
def repair(company: Company, finding: str) -> None:
    """Change the data or the systems so the step no longer needs the clerk."""
    with company.db() as con:
        if finding == "dup":  # fix the step: one supplier, one record
            con.execute("UPDATE invoices SET supplier=? WHERE supplier=?", (CANONICAL, DUPLICATE))
            con.execute("DELETE FROM suppliers WHERE id=?", (DUPLICATE,))
        elif finding == "qty":  # make the data agree: one system is the source for quantities
            con.execute("INSERT OR REPLACE INTO settings VALUES ('quantity_source', 'purchasing')")
        elif finding == "bank":  # make the step work without the person: a field the process can read
            if "bank_confirmed" not in company.columns("suppliers"):
                con.execute("ALTER TABLE suppliers ADD COLUMN bank_confirmed INTEGER")
                con.execute("UPDATE suppliers SET bank_confirmed = 1 WHERE is_new = 0")  # long-standing suppliers
        elif finding != "price":  # the price rule is written down; the price list already exists
            raise ValueError(f"unknown finding: {finding}")


# ------------------------------------------------------------------------------ the checks
def written_checks(company: Company, fixed: set[str], inv: dict, billed: set) -> str | None:
    """The checks an agent or a stand-in can make: only what a repair has put in writing."""
    delivery = company.delivery(inv["delivery"])
    if "dup" in fixed and (inv["supplier"], inv["delivery"]) in billed:
        return "dup"
    if "qty" in fixed and company.setting("quantity_source") == "purchasing" and inv["qty"] > delivery["qty_received"]:
        return "qty"
    if "price" in fixed and inv["unit_price"] > delivery["agreed_price"] + 1e-9:
        return "price"
    if "bank" in fixed:
        supplier = company.supplier(inv["supplier"])
        if supplier["is_new"] and not supplier.get("bank_confirmed"):
            return "bank"
    return None


def clerk_checks(company: Company, inv: dict, seen_deliveries: set) -> str | None:
    """What the clerk does from memory, on top of whatever is written."""
    delivery, supplier = company.delivery(inv["delivery"]), company.supplier(inv["supplier"])
    if supplier["name"].startswith("Harbour Packaging") and inv["delivery"] in seen_deliveries:
        return "dup"  # knows the supplier is on file twice, so looks for the delivery under either record
    if inv["qty"] > delivery["qty_received"]:
        return "qty"  # re-checks every quantity against the other system
    if inv["supplier"] in CLERK_KNOWS["bills_high"] and inv["unit_price"] > delivery["agreed_price"] + 1e-9:
        return "price"  # only looks at the two suppliers they remember
    if supplier["is_new"] and not supplier.get("bank_confirmed"):
        return "bank"  # phones every new supplier
    return None


def handle(company: Company, fixed: set[str], with_memory: bool) -> list[dict]:
    """Run every invoice through the process. Returns one decision per invoice."""
    out, billed, seen = [], set(), set()
    for inv in company.invoices():
        reason = written_checks(company, fixed, inv, billed)
        if reason is None and with_memory:
            reason = clerk_checks(company, inv, seen)
        out.append({"id": inv["id"], "held": reason, "value": round(inv["qty"] * inv["unit_price"], 2)})
        billed.add((inv["supplier"], inv["delivery"]))
        seen.add(inv["delivery"])
    return out
