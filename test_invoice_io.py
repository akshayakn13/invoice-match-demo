import pandas as pd
import pytest

from invoice_io import make_invoice_csv, make_invoice_pdf, read_invoice
from matcher import three_way_match
from sample_data import SCENARIOS


@pytest.mark.parametrize("name", list(SCENARIOS))
def test_pdf_round_trip(name):
    case = SCENARIOS[name]
    po, rec, inv = case["frames"]
    pdf = make_invoice_pdf(case["vendor"], case["invoice_no"], case["po_no"], case["currency"], inv)
    back = read_invoice("x.pdf", pdf)
    pd.testing.assert_frame_equal(
        back.reset_index(drop=True),
        inv.astype({"quantity": float}).reset_index(drop=True),
        check_dtype=False,
    )
    expected = three_way_match(po, rec, inv)
    got = three_way_match(po, rec, back)
    assert got["money_at_risk"].sum() == expected["money_at_risk"].sum()


@pytest.mark.parametrize("name", list(SCENARIOS))
def test_csv_round_trip(name):
    _, _, inv = SCENARIOS[name]["frames"]
    back = read_invoice("x.csv", make_invoice_csv(inv))
    assert list(back["item"]) == list(inv["item"])


def test_pdf_without_lines_gives_clear_error():
    with pytest.raises(ValueError, match="No invoice lines"):
        read_invoice("x.pdf", make_invoice_pdf("V", "I", "P", "USD", pd.DataFrame(columns=["item", "quantity", "unit_price"])))


def test_csv_missing_columns_and_bad_type():
    with pytest.raises(ValueError, match="Missing"):
        read_invoice("x.csv", b"item,qty\na,1\n")
    with pytest.raises(ValueError, match="PDF or CSV"):
        read_invoice("x.txt", b"hello")
