"""The post's claims, as tests."""
import pytest

from process_first.company import Company, truth
from process_first.process import IDS, handle
from process_first.service import StateError, reset


def repaired(tmp_path, *findings):
    s = reset(tmp_path)
    for q in range(3):
        s.ask(q)
    for f in findings:
        s.repair(f)
    return s


def test_the_sample_month_has_twelve_wrong_invoices_of_four_kinds(tmp_path):
    wrong = truth(Company(tmp_path))
    assert len(Company(tmp_path).invoices()) == 40
    assert sorted(list(wrong.values()).count(k) for k in IDS) == [2, 3, 3, 4]


# ---- processes that only work because of people ---------------------------------
def test_by_hand_the_clerk_catches_every_wrong_invoice(tmp_path):
    by_hand = reset(tmp_path).run()["last"][0]
    assert (by_hand["held"], by_hand["wrong_paid"], by_hand["held_in_error"]) == (12, 0, 0)


def test_the_written_process_alone_catches_nothing(tmp_path):
    company = Company(tmp_path)
    assert all(d["held"] is None for d in handle(company, set(), with_memory=False))


# ---- what happens when you automate it as it is -----------------------------------
def test_automated_as_it_is_pays_every_wrong_invoice_and_is_faster(tmp_path):
    by_hand, as_is, _ = reset(tmp_path).run()["last"]
    assert (as_is["held"], as_is["wrong_paid"]) == (0, 12) and as_is["wrong_value"] > 0
    assert "hours" in by_hand["time"] and "minutes" in as_is["time"]


def test_automating_without_repairs_is_no_better_than_as_it_is(tmp_path):
    _, as_is, fixed = reset(tmp_path).run()["last"]
    assert fixed["wrong_paid"] == as_is["wrong_paid"] == 12


# ---- three questions to ask first --------------------------------------------------
def test_broken_steps_stay_hidden_until_the_clerk_is_asked(tmp_path):
    s = reset(tmp_path)
    assert s.status()["findings"] == [] and s.status()["hidden"] == 4
    with pytest.raises(StateError):
        s.repair("dup")  # you cannot repair what you have not found
    assert [f["id"] for f in s.ask(0)["findings"]] == ["dup", "qty"]
    assert [f["id"] for f in s.ask(1)["findings"]] == ["dup", "qty", "price"]
    assert [f["id"] for f in s.ask(2)["findings"]] == IDS


def test_the_clerk_being_away_breaks_the_unrepaired_process(tmp_path):
    s = reset(tmp_path)
    s.set_away(True)
    assert s.run()["last"][0]["wrong_paid"] == 12  # the stand-in has only the four written steps


# ---- repair the step, record the rule, reconcile the data ---------------------------
@pytest.mark.parametrize("finding,count", [("dup", 3), ("qty", 3), ("price", 4), ("bank", 2)])
def test_each_repair_closes_exactly_its_own_gap(tmp_path, finding, count):
    lane = repaired(tmp_path, finding).run()["last"][2]
    assert (lane["held"], lane["wrong_paid"], lane["held_in_error"]) == (count, 12 - count, 0)


def test_merging_the_records_is_what_makes_the_duplicate_check_work(tmp_path):
    """Fix the step: before the merge, the two invoices sit under different supplier records."""
    company = Company(tmp_path)
    assert all(d["held"] is None for d in handle(company, {"dup"}, with_memory=False))  # the rule alone finds nothing
    s = repaired(tmp_path, "dup")
    assert sum(d["held"] == "dup" for d in handle(s.company, {"dup"}, with_memory=False)) == 3
    assert len({i["supplier"] for i in s.company.invoices() if i["supplier"] in ("S-004", "S-011")}) == 1


def test_the_bank_repair_adds_a_field_the_process_can_read(tmp_path):
    s = repaired(tmp_path, "bank")
    assert "bank_confirmed" in s.company.columns("suppliers")
    assert s.company.supplier("S-001")["bank_confirmed"] == 1 and not s.company.supplier("S-012")["bank_confirmed"]


def test_fixed_then_automated_is_fast_and_pays_nothing_wrong(tmp_path):
    s = repaired(tmp_path, *IDS)
    by_hand, as_is, fixed = s.run()["last"]
    assert (fixed["held"], fixed["wrong_paid"], fixed["held_in_error"]) == (12, 0, 0)
    assert fixed["time"] == as_is["time"] and as_is["wrong_paid"] == 12  # as it is, the old process still fails


def test_once_repaired_the_process_no_longer_depends_on_the_clerk(tmp_path):
    s = repaired(tmp_path, *IDS)
    s.set_away(True)
    assert s.run()["last"][0]["wrong_paid"] == 0


def test_each_repair_adds_a_line_to_the_written_process(tmp_path):
    s = repaired(tmp_path)
    assert len(s.status()["document"]) == 4
    s.repair("price")
    doc = s.status()["document"]
    assert len(doc) == 5 and doc[-1]["new"] and "agreed price list" in doc[-1]["text"]
