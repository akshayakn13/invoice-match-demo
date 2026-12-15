"""Tests for name pairing, freight/fee and tax lines, and the duplicate check."""
import pandas as pd
import pytest

from matcher import (
    duplicate_check,
    invoice_total,
    line_kind,
    match_item_names,
    name_matches,
    name_similarity,
    three_way_match,
)
from sample_data import PAID_HISTORY, SCENARIOS

PO = pd.DataFrame([["Shipping cartons", 100, 2.00], ["Toffee sauce, 5 gal pail", 10, 40.00]],
                  columns=["item", "quantity", "unit_price"])
REC = pd.DataFrame([["Shipping cartons", 100], ["Toffee sauce, 5 gal pail", 10]],
                   columns=["item", "quantity_received"])


def inv(*rows):
    return pd.DataFrame(list(rows), columns=["item", "quantity", "unit_price"])


# ---- names

def test_reordered_words_pair_with_po_item():
    issues = three_way_match(PO, REC, inv(["Cartons - shipping", 100, 2.00], ["Toffee sauce, 5 gal pail", 10, 40.00]))
    assert issues.empty


def test_different_size_never_pairs():
    assert name_similarity("Toffee sauce, 5 gal pail", "Toffee sauce, 1 gal pail") == 0.0
    issues = three_way_match(PO, REC, inv(["Shipping cartons", 100, 2.00], ["Toffee sauce, 1 gal pail", 10, 40.00]))
    assert "Not ordered" in set(issues["issue"])


def test_fuzzy_can_be_turned_off():
    issues = three_way_match(PO, REC, inv(["Cartons - shipping", 100, 2.00]), fuzzy_names=False)
    assert "Not ordered" in set(issues["issue"])


def test_each_po_item_used_once():
    m = match_item_names(["Cartons shipping", "Shipping - cartons"], ["Shipping cartons"])
    assert len(m) == 1


def test_name_matches_reports_pairs():
    case = SCENARIOS["US: vendor uses its own item names"]
    po, rec, invoice = case["frames"]
    pairs = name_matches(po, rec, invoice)
    assert len(pairs) == 3
    assert set(pairs["matched_to"]) == set(po["item"])


# ---- line types, freight and fees

@pytest.mark.parametrize("name, kind", [
    ("Shipping cartons", "item"), ("Coffee filters", "item"), ("Rush freight surcharge", "charge"),
    ("Pallet fee", "charge"), ("Fuel surcharge", "charge"), ("HST 13%", "tax"), ("Sales tax", "tax"),
])
def test_line_kind(name, kind):
    assert line_kind(name) == kind


def test_freight_within_allowance_is_fine():
    issues = three_way_match(PO, REC, inv(["Shipping cartons", 100, 2.00], ["Freight", 1, 50.00]), freight_allowed=60)
    assert issues[issues["severity"] != "Low"].empty


def test_freight_over_allowance_flags_only_the_excess():
    issues = three_way_match(PO, REC, inv(["Shipping cartons", 100, 2.00], ["Freight", 1, 75.00]), freight_allowed=60)
    row = issues.set_index("issue").loc["Charge not agreed"]
    assert row["money_at_risk"] == pytest.approx(15.00)


# ---- tax

def test_correct_tax_passes():
    # subtotal 200 at 13% = 26.00
    issues = three_way_match(PO, REC, inv(["Shipping cartons", 100, 2.00], ["HST 13%", 1, 26.00]), tax_rate=13)
    assert issues[issues["severity"] != "Low"].empty


def test_tax_overcharge_flagged():
    issues = three_way_match(PO, REC, inv(["Shipping cartons", 100, 2.00], ["HST 13%", 1, 30.00]), tax_rate=13)
    row = issues.set_index("issue").loc["Tax above expected rate"]
    assert row["money_at_risk"] == pytest.approx(4.00)


def test_tax_when_none_expected():
    issues = three_way_match(PO, REC, inv(["Shipping cartons", 100, 2.00], ["Sales tax", 1, 16.50]), tax_rate=None)
    assert issues.set_index("issue").loc["Tax not expected", "money_at_risk"] == pytest.approx(16.50)


def test_missing_tax_is_low_only():
    issues = three_way_match(PO, REC, inv(["Shipping cartons", 100, 2.00]), tax_rate=5)
    assert set(issues["severity"]) == {"Low"}
    assert "No tax billed" in set(issues["issue"])


def test_canadian_sample_taxes():
    ok = SCENARIOS["Canada: short delivery (CAD)"]
    bad = SCENARIOS["Canada: price rise and a pallet fee (CAD)"]
    for case, expect in ((ok, False), (bad, True)):
        po, rec, invoice = case["frames"]
        issues = three_way_match(po, rec, invoice, tax_rate=case["tax_rate"], freight_allowed=case["freight_allowed"])
        assert ("Tax above expected rate" in set(issues["issue"])) is expect


# ---- duplicates

HIST = [{"vendor": "V", "invoice_no": "INV-1", "amount": 100.00, "paid_on": "2026-11-01"}]


def test_same_number_already_paid():
    d = duplicate_check("V", "inv-1 ", 90.00, HIST)
    assert list(d["issue"]) == ["Already paid"] and d["severity"].iloc[0] == "High"


def test_same_amount_new_number_is_possible_duplicate():
    d = duplicate_check("V", "INV-2", 100.00, HIST)
    assert list(d["issue"]) == ["Possible duplicate"]


def test_other_vendor_not_flagged():
    assert duplicate_check("W", "INV-1", 100.00, HIST).empty


def test_sample_already_paid_scenario():
    case = SCENARIOS["US: invoice already paid"]
    _, _, invoice = case["frames"]
    d = duplicate_check(case["vendor"], case["invoice_no"], invoice_total(invoice), PAID_HISTORY)
    assert list(d["issue"]) == ["Already paid"]


def test_no_other_sample_is_a_duplicate():
    for name, case in SCENARIOS.items():
        if name == "US: invoice already paid":
            continue
        _, _, invoice = case["frames"]
        assert duplicate_check(case["vendor"], case["invoice_no"], invoice_total(invoice), PAID_HISTORY).empty, name


def test_summary_counts_paired_lines_correctly():
    from matcher import summarize
    case = SCENARIOS["US: vendor uses its own item names"]
    po, rec, invoice = case["frames"]
    issues = three_way_match(po, rec, invoice)
    s = summarize(po, invoice, issues)
    assert (s["lines_checked"], s["lines_clean"], s["exceptions"]) == (3, 2, 1)
