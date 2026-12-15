"""Three-way match: purchase order vs. delivery record vs. invoice.

Pure functions, no Streamlit, so the rules can be tested on their own.
"""

import re
from difflib import SequenceMatcher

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


# ---------------------------------------------------------------- line types

_TAX = re.compile(r"\b(sales tax|tax|gst|hst|pst|qst|vat)\b", re.I)
_CHARGE = re.compile(r"\b(freight|surcharge|shipping (fee|charge)|delivery (fee|charge)|handling|fee)\b", re.I)


def line_kind(name: str) -> str:
    """'tax', 'charge' (freight, fees, surcharges) or 'item'."""
    if _TAX.search(name):
        return "tax"
    if _CHARGE.search(name):
        return "charge"
    return "item"


# ---------------------------------------------------------------- name matching

def _tokens(name: str) -> list[str]:
    return re.findall(r"[a-z]+|\d+(?:\.\d+)?", str(name).lower().replace(",", ""))


def name_similarity(a: str, b: str) -> float:
    """0..1. Word order and punctuation are ignored. Names whose numbers differ
    (5 gal vs 1 gal, 500 ct vs 1000 ct) never match: they are different products."""
    ta, tb = _tokens(a), _tokens(b)
    if {x for x in ta if x[0].isdigit()} != {x for x in tb if x[0].isdigit()}:
        return 0.0
    return SequenceMatcher(None, " ".join(sorted(ta)), " ".join(sorted(tb))).ratio()


def match_item_names(names, targets, threshold: float = 0.8) -> dict:
    """Map each name to one target: exact names first, then the closest
    remaining target scoring at least `threshold`. Each target is used once."""
    targets = list(dict.fromkeys(targets))
    mapping, used = {}, set()
    for n in names:
        if n in targets and n not in used:
            mapping[n] = n
            used.add(n)
    candidates = []
    for n in names:
        if n in mapping:
            continue
        for tgt in targets:
            if tgt not in used:
                score = name_similarity(n, tgt)
                if score >= threshold:
                    candidates.append((score, n, tgt))
    for score, n, tgt in sorted(candidates, key=lambda c: -c[0]):
        if n not in mapping and tgt not in used:
            mapping[n] = tgt
            used.add(tgt)
    return mapping


def name_matches(po: pd.DataFrame, receipt: pd.DataFrame, invoice: pd.DataFrame) -> pd.DataFrame:
    """Lines whose name differs from the purchase order but were matched as the same item."""
    po_items = _require(po, PO_COLS, "Purchase order")["item"].tolist()
    rows = []
    for source, df, cols in (("Invoice", invoice, INVOICE_COLS), ("Delivery record", receipt, RECEIPT_COLS)):
        names = [n for n in _require(df, cols, source)["item"] if line_kind(n) == "item"]
        for written, matched in match_item_names(names, po_items).items():
            if written != matched:
                rows.append({
                    "source": source,
                    "written_as": written,
                    "matched_to": matched,
                    "similarity": round(name_similarity(written, matched), 2),
                })
    return pd.DataFrame(rows, columns=["source", "written_as", "matched_to", "similarity"])


def _rename_to_po(df: pd.DataFrame, po_items: list[str]) -> pd.DataFrame:
    mapping = match_item_names(df["item"].tolist(), po_items)
    out = df.copy()
    out["item"] = out["item"].map(lambda n: mapping.get(n, n))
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
    *,
    fuzzy_names: bool = True,
    freight_allowed: float = 0.0,
    tax_rate: float | None = None,
) -> pd.DataFrame:
    """Return one row per exception. An empty frame means everything matched.

    Rules, per item on the invoice:
      1. Not on the purchase order            -> "Not ordered"
      2. Billed more than was received        -> "Billed more than received"
      3. Billed more than was ordered         -> "Billed more than ordered"
      4. Unit price above the PO price        -> "Price above PO"
    Per item on the PO that was received but never invoiced:
      5. "Received, not billed" (low severity, usually just timing)

    Charge lines (freight, fees, surcharges) are checked against
    `freight_allowed`, and tax lines against `tax_rate` (percent of the
    invoice's other lines; None means no tax was expected).

    With `fuzzy_names`, invoice and delivery names that are close to a PO name
    (same words in another order, same numbers) count as that PO item.

    Quantities on the receipt are summed, because one order can arrive in
    several deliveries. PO and invoice must list each item once.
    """
    po_df = _require(po, PO_COLS, "Purchase order")
    inv_all = _require(invoice, INVOICE_COLS, "Invoice")
    rec_df = _require(receipt, RECEIPT_COLS, "Delivery record")

    kinds = inv_all["item"].map(line_kind)
    inv_items = inv_all[kinds == "item"]
    charges = inv_all[kinds == "charge"]
    taxes = inv_all[kinds == "tax"]

    if fuzzy_names:
        po_names = po_df["item"].tolist()
        inv_items = _rename_to_po(inv_items, po_names)
        rec_df = _rename_to_po(rec_df, po_names)

    po = _unique(po_df, "Purchase order")
    inv = _unique(inv_items, "Invoice")
    rec = rec_df.groupby("item")["quantity_received"].sum()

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

    rows += _charge_rows(charges, freight_allowed)
    rows += _tax_rows(taxes, inv_all[kinds != "tax"], tax_rate)
    return pd.DataFrame(rows, columns=ISSUE_COLUMNS)


def _amount(df: pd.DataFrame) -> float:
    return float((df["quantity"] * df["unit_price"]).sum())


def _charge_rows(charges: pd.DataFrame, allowed: float) -> list[dict]:
    rows, remaining = [], float(allowed)
    for _, line in charges.iterrows():
        amount = round(float(line["quantity"]) * float(line["unit_price"]), 2)
        covered = min(remaining, amount)
        remaining -= covered
        over = round(amount - covered, 2)
        if over > 0.005:
            rows.append(_row(
                line["item"], "Charge not agreed", covered, amount, over, "High",
                f"${amount:,.2f} billed for this charge; the purchase order allows "
                f"${allowed:,.2f} for freight and fees in total.",
            ))
    return rows


def _tax_rows(taxes: pd.DataFrame, other_lines: pd.DataFrame, rate: float | None) -> list[dict]:
    billed = round(_amount(taxes), 2)
    if rate is None:
        return [
            _row(
                line["item"], "Tax not expected", 0, round(float(line["quantity"]) * float(line["unit_price"]), 2),
                round(float(line["quantity"]) * float(line["unit_price"]), 2), "Medium",
                "No tax was expected on this order (for example a resale or exempt purchase). "
                "Check the vendor has your exemption certificate.",
            )
            for _, line in taxes.iterrows()
        ]
    base = round(_amount(other_lines), 2)
    expected = round(base * rate / 100, 2)
    label = taxes["item"].iloc[0] if len(taxes) else "Tax"
    if taxes.empty:
        return [_row(
            "Tax", "No tax billed", expected, 0, 0.0, "Low",
            f"About ${expected:,.2f} ({rate:g}% of ${base:,.2f}) was expected but no tax line is on the invoice.",
        )]
    diff = round(billed - expected, 2)
    if diff > 0.05:
        return [_row(
            label, "Tax above expected rate", expected, billed, diff, "Medium",
            f"Tax billed ${billed:,.2f}; {rate:g}% of the invoice subtotal ${base:,.2f} is ${expected:,.2f}.",
        )]
    if diff < -0.05:
        return [_row(
            label, "Tax below expected rate", expected, billed, 0.0, "Low",
            f"Tax billed ${billed:,.2f}; {rate:g}% of ${base:,.2f} would be ${expected:,.2f}. Not a loss, but worth a look.",
        )]
    return []


def duplicate_check(vendor: str, invoice_no: str, total: float, history) -> pd.DataFrame:
    """Compare this invoice with invoices already paid to the same vendor.

    Same invoice number -> "Already paid" (High). Same total under another
    number -> "Possible duplicate" (Medium). `history` is a list of dicts with
    vendor, invoice_no, amount and paid_on.
    """
    total = round(float(total), 2)
    same_vendor = [h for h in history if h["vendor"] == vendor]
    for h in same_vendor:
        if str(h["invoice_no"]).strip().upper() == str(invoice_no).strip().upper():
            return pd.DataFrame([_row(
                "Whole invoice", "Already paid", h["amount"], total, total, "High",
                f"Invoice {invoice_no} was already paid on {h['paid_on']} for ${h['amount']:,.2f}. Do not pay it again.",
            )], columns=ISSUE_COLUMNS)
    rows = [
        _row(
            "Whole invoice", "Possible duplicate", h["amount"], total, total, "Medium",
            f"Same total (${total:,.2f}) as invoice {h['invoice_no']}, paid on {h['paid_on']}. "
            "Check it is not the same bill under a new number.",
        )
        for h in same_vendor
        if abs(float(h["amount"]) - total) < 0.005
    ]
    return pd.DataFrame(rows, columns=ISSUE_COLUMNS)


def invoice_total(invoice: pd.DataFrame) -> float:
    return round(_amount(_require(invoice, INVOICE_COLS, "Invoice")), 2)


def summarize(po: pd.DataFrame, invoice: pd.DataFrame, issues: pd.DataFrame) -> dict:
    """Headline numbers for the page."""
    written = invoice["item"].astype(str).str.strip().tolist()
    # issues use the PO's name for paired items, so translate before comparing
    po_items = po["item"].astype(str).str.strip().tolist()
    pairs = match_item_names([n for n in written if line_kind(n) == "item"], po_items)
    invoice_items = {pairs.get(n, n) for n in written}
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
