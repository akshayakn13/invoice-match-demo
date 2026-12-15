"""Three-way match: purchase order vs. delivery record vs. invoice.

Pure functions, no Streamlit, so the rules can be tested on their own.
"""

import pandas as pd

PO_COLS = ["item", "quantity", "unit_price"]
RECEIPT_COLS = ["item", "quantity_received"]
INVOICE_COLS = ["item", "quantity", "unit_price"]

ISSUE_COLUMNS = ["item", "issue", "expected", "billed", "money_at_risk", "severity", "detail"]


def _require(df: pd.DataFrame, cols: list[str], name: str) -> pd.DataFrame:
    missing = [c for c in cols if c not in df.columns]
    if missing:
        raise ValueError(f"{name} is missing columns: {', '.join(missing)}")
    out = df[cols].copy()
    out["item"] = out["item"].astype(str).str.strip()
    for c in cols:
        if c != "item":
            out[c] = pd.to_numeric(out[c], errors="coerce").fillna(0.0)
    return out


def _unique(df: pd.DataFrame, name: str) -> pd.DataFrame:
    dupes = df.loc[df["item"].duplicated(), "item"].tolist()
    if dupes:
        raise ValueError(f"{name} lists the same item more than once: {', '.join(dupes)}")
    return df.set_index("item")


def three_way_match(
    po: pd.DataFrame,
    receipt: pd.DataFrame,
    invoice: pd.DataFrame,
    price_tolerance_pct: float = 0.0,
) -> pd.DataFrame:
    """Return one row per exception. An empty frame means everything matched.

    Rules, per item on the invoice:
      1. Not on the purchase order            -> "Not ordered"
      2. Billed more than was received        -> "Billed more than received"
      3. Billed more than was ordered         -> "Billed more than ordered"
      4. Unit price above the PO price        -> "Price above PO"
    Per item on the PO that was received but never invoiced:
      5. "Received, not billed" (low severity, usually just timing)

    Quantities on the receipt are summed, because one order can arrive in
    several deliveries. PO and invoice must list each item once.
    """
    po = _unique(_require(po, PO_COLS, "Purchase order"), "Purchase order")
    inv = _unique(_require(invoice, INVOICE_COLS, "Invoice"), "Invoice")
    rec = (
        _require(receipt, RECEIPT_COLS, "Delivery record")
        .groupby("item")["quantity_received"]
        .sum()
    )

    rows: list[dict] = []

    for item, line in inv.iterrows():
        billed_qty = float(line["quantity"])
        billed_price = float(line["unit_price"])

        if item not in po.index:
            rows.append(_row(
                item, "Not ordered", 0, billed_qty,
                round(billed_qty * billed_price, 2), "High",
                f"{_n(billed_qty)} billed at ${billed_price:,.2f}, but this item is not on the purchase order.",
            ))
            continue

        ordered_qty = float(po.loc[item, "quantity"])
        po_price = float(po.loc[item, "unit_price"])
        received_qty = float(rec.get(item, 0.0))

        if billed_qty > received_qty:
            extra = billed_qty - received_qty
            rows.append(_row(
                item, "Billed more than received", received_qty, billed_qty,
                round(extra * billed_price, 2), "High",
                f"Billed {_n(billed_qty)}, but only {_n(received_qty)} arrived.",
            ))
        elif billed_qty > ordered_qty:
            extra = billed_qty - ordered_qty
            rows.append(_row(
                item, "Billed more than ordered", ordered_qty, billed_qty,
                round(extra * billed_price, 2), "High",
                f"Billed {_n(billed_qty)}, but only {_n(ordered_qty)} were ordered.",
            ))

        allowed_price = po_price * (1 + price_tolerance_pct / 100)
        if billed_price > allowed_price + 1e-9:
            rows.append(_row(
                item, "Price above PO", po_price, billed_price,
                round((billed_price - po_price) * billed_qty, 2), "Medium",
                f"Unit price ${billed_price:,.2f} vs ${po_price:,.2f} on the purchase order.",
            ))

    for item in po.index:
        if item not in inv.index and float(rec.get(item, 0.0)) > 0:
            rows.append(_row(
                item, "Received, not billed", float(rec[item]), 0,
                0.0, "Low",
                f"{_n(float(rec[item]))} received but not on this invoice. Probably billed later.",
            ))

    return pd.DataFrame(rows, columns=ISSUE_COLUMNS)


def summarize(po: pd.DataFrame, invoice: pd.DataFrame, issues: pd.DataFrame) -> dict:
    """Headline numbers for the page."""
    invoice_items = set(invoice["item"].astype(str).str.strip())
    flagged = set(issues.loc[issues["severity"] != "Low", "item"]) & invoice_items
    return {
        "lines_checked": len(invoice_items),
        "lines_clean": len(invoice_items) - len(flagged),
        "exceptions": int((issues["severity"] != "Low").sum()),
        "money_at_risk": float(issues["money_at_risk"].sum()),
    }


def vendor_query(vendor: str, invoice_no: str, issues: pd.DataFrame) -> str:
    """Plain-text note a person could send to the vendor. Rule-based, no AI."""
    actionable = issues[issues["severity"] != "Low"]
    if actionable.empty:
        return ""
    lines = [
        f"Hello {vendor},",
        "",
        f"We have checked invoice {invoice_no} against our purchase order and delivery record "
        "and found the following differences:",
        "",
    ]
    for _, r in actionable.iterrows():
        lines.append(f"- {r['item']}: {r['detail']}")
    lines += [
        "",
        f"Please send a corrected invoice or credit note. Total in question: ${actionable['money_at_risk'].sum():,.2f}.",
        "",
        "Thank you.",
    ]
    return "\n".join(lines)


def _row(item, issue, expected, billed, money, severity, detail) -> dict:
    return {
        "item": item,
        "issue": issue,
        "expected": expected,
        "billed": billed,
        "money_at_risk": money,
        "severity": severity,
        "detail": detail,
    }


def _n(x: float) -> str:
    return f"{x:,.0f}" if float(x).is_integer() else f"{x:,.2f}"
