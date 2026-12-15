import pandas as pd
import pytest

from matcher import summarize, three_way_match, vendor_query
from sample_data import SCENARIOS


def issues_for(name, **kw):
    case = SCENARIOS[name]
    po, rec, inv = case["frames"]
    kw.setdefault("freight_allowed", case["freight_allowed"])
    kw.setdefault("tax_rate", case["tax_rate"])
    return three_way_match(po, rec, inv, **kw)


def test_clean_order_has_no_issues():
    assert issues_for("Everything matches").empty


def test_short_delivery_and_price_rise():
    df = issues_for("Short delivery and a price rise").set_index("issue")
    assert set(df.index) == {"Billed more than received", "Price above PO"}
    assert df.loc["Billed more than received", "item"] == "Shipping cartons"
    assert df.loc["Billed more than received", "money_at_risk"] == pytest.approx(55.50)
    assert df.loc["Price above PO", "item"] == "Toffee sauce, 5 gal pail"
    assert df.loc["Price above PO", "money_at_risk"] == pytest.approx(110.00)


def test_unordered_extra_and_unbilled():
    df = issues_for("An item nobody ordered").set_index("issue")
    assert set(df.index) == {"Charge not agreed", "Billed more than ordered", "Received, not billed"}
    assert df.loc["Charge not agreed", "money_at_risk"] == pytest.approx(85.00)
    assert df.loc["Billed more than ordered", "money_at_risk"] == pytest.approx(128.00)
    assert df.loc["Received, not billed", "severity"] == "Low"
    assert df.loc["Received, not billed", "money_at_risk"] == 0


def test_price_tolerance_forgives_small_rise():
    # 38.50 -> 41.25 is a 7.1% rise: forgiven at 8%, flagged at 5%
    forgiven = issues_for("Short delivery and a price rise", price_tolerance_pct=8)
    assert "Price above PO" not in set(forgiven["issue"])
    flagged = issues_for("Short delivery and a price rise", price_tolerance_pct=5)
    assert "Price above PO" in set(flagged["issue"])


def test_lower_price_is_not_flagged():
    po = pd.DataFrame({"item": ["A"], "quantity": [10], "unit_price": [5.0]})
    rec = pd.DataFrame({"item": ["A"], "quantity_received": [10]})
    inv = pd.DataFrame({"item": ["A"], "quantity": [10], "unit_price": [4.0]})
    assert three_way_match(po, rec, inv).empty


def test_deliveries_in_parts_are_summed():
    po = pd.DataFrame({"item": ["A"], "quantity": [10], "unit_price": [5.0]})
    rec = pd.DataFrame({"item": ["A", "A"], "quantity_received": [6, 4]})
    inv = pd.DataFrame({"item": ["A"], "quantity": [10], "unit_price": [5.0]})
    assert three_way_match(po, rec, inv).empty


def test_nothing_received_means_everything_billed_is_flagged():
    po = pd.DataFrame({"item": ["A"], "quantity": [10], "unit_price": [5.0]})
    rec = pd.DataFrame({"item": [], "quantity_received": []})
    inv = pd.DataFrame({"item": ["A"], "quantity": [10], "unit_price": [5.0]})
    df = three_way_match(po, rec, inv)
    assert list(df["issue"]) == ["Billed more than received"]
    assert df.loc[0, "money_at_risk"] == pytest.approx(50.0)


def test_blank_cells_do_not_crash():
    po = pd.DataFrame({"item": ["A"], "quantity": [10], "unit_price": [5.0]})
    rec = pd.DataFrame({"item": ["A"], "quantity_received": [10]})
    inv = pd.DataFrame({"item": ["A"], "quantity": [None], "unit_price": [None]})
    assert three_way_match(po, rec, inv).empty


def test_duplicate_item_on_invoice_is_rejected():
    po = pd.DataFrame({"item": ["A"], "quantity": [10], "unit_price": [5.0]})
    rec = pd.DataFrame({"item": ["A"], "quantity_received": [10]})
    inv = pd.DataFrame({"item": ["A", "A"], "quantity": [5, 5], "unit_price": [5.0, 5.0]})
    with pytest.raises(ValueError, match="more than once"):
        three_way_match(po, rec, inv)


def test_missing_column_is_rejected():
    po = pd.DataFrame({"item": ["A"], "quantity": [10]})
    rec = pd.DataFrame({"item": ["A"], "quantity_received": [10]})
    inv = pd.DataFrame({"item": ["A"], "quantity": [10], "unit_price": [5.0]})
    with pytest.raises(ValueError, match="unit_price"):
        three_way_match(po, rec, inv)


def test_summary_counts():
    po, rec, inv = SCENARIOS["Short delivery and a price rise"]["frames"]
    issues = three_way_match(po, rec, inv)
    s = summarize(po, inv, issues)
    assert s == {"lines_checked": 4, "lines_clean": 2, "exceptions": 2, "money_at_risk": pytest.approx(165.50)}


def test_vendor_query_lists_only_real_exceptions():
    issues = issues_for("An item nobody ordered")
    text = vendor_query("Acme", "INV-1", issues)
    assert "Rush freight surcharge" in text
    assert "Toffee" not in text  # low-severity "not billed yet" is not queried
    assert vendor_query("Acme", "INV-1", issues_for("Everything matches")) == ""


@pytest.mark.parametrize(
    "name, expected_total, expected_lines",
    [
        ("US: one price crept up", 28.00, 1),
        ("US: extra trays and a fuel charge", 79.50, 2),
        ("Canada: short delivery (CAD)", 153.60, 1),
        ("Canada: price rise and a pallet fee (CAD)", 79.49, 3),
    ],
)
def test_new_country_scenarios(name, expected_total, expected_lines):
    issues = issues_for(name)
    actionable = issues[issues["severity"] != "Low"]
    assert len(actionable) == expected_lines
    assert round(actionable["money_at_risk"].sum(), 2) == expected_total


def test_price_tolerance_hides_small_rise():
    po, rec, inv = SCENARIOS["US: one price crept up"]["frames"]
    assert three_way_match(po, rec, inv, price_tolerance_pct=10.0).empty
