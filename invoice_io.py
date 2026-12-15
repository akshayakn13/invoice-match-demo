"""Make a sample invoice file, and read an uploaded one back into a table.

Reading is rule-based: it works on text PDFs laid out like the sample (item, quantity,
unit price, amount) and on CSV files. Scanned images and unusual layouts need a
smarter reading step, which this demo does not have.
"""

import io
import re

import pandas as pd
from fpdf import FPDF
from pypdf import PdfReader

COLUMNS = ["item", "quantity", "unit_price"]

# item ... quantity  unit price  line amount, e.g. "Shipping cartons 150 $1.85 $277.50"
_LINE = re.compile(
    r"^(?P<item>.+?)\s+(?P<qty>\d+(?:\.\d+)?)\s+\$?(?P<price>[\d,]+\.\d{2})\s+\$?[\d,]+\.\d{2}$"
)


def _clean(text):
    # the built-in PDF fonts only cover basic Latin characters
    return str(text).encode("latin-1", "replace").decode("latin-1")


def make_invoice_pdf(vendor, invoice_no, po_no, currency, invoice):
    """A one-page text PDF for the given invoice lines."""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=False)

    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 10, "INVOICE", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 6, _clean(f"From: {vendor}"), new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 6, _clean(f"Invoice no: {invoice_no}"), new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 6, _clean(f"Your PO: {po_no}"), new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 6, _clean(f"Currency: {currency}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6)

    widths = (95, 25, 35, 35)
    pdf.set_font("Helvetica", "B", 11)
    for w, h in zip(widths, ("Item", "Qty", "Unit price", "Amount")):
        pdf.cell(w, 8, h, border="B")
    pdf.ln()

    pdf.set_font("Helvetica", "", 11)
    total = 0.0
    for row in invoice.itertuples(index=False):
        amount = float(row.quantity) * float(row.unit_price)
        total += amount
        qty = f"{row.quantity:g}"
        cells = (_clean(row.item), qty, f"${row.unit_price:,.2f}", f"${amount:,.2f}")
        for w, text in zip(widths, cells):
            pdf.cell(w, 8, text)
        pdf.ln()

    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(sum(widths[:3]), 8, "Total (before tax)", align="R")
    pdf.cell(widths[3], 8, f"${total:,.2f}")
    return bytes(pdf.output())


def make_invoice_csv(invoice):
    return invoice[COLUMNS].to_csv(index=False).encode("utf-8")


def read_invoice_pdf(data):
    """Return (table, notes). The table has the columns item, quantity, unit_price."""
    reader = PdfReader(io.BytesIO(data))
    text = "\n".join((page.extract_text() or "") for page in reader.pages)
    rows = []
    for raw in text.splitlines():
        match = _LINE.match(raw.strip())
        if match:
            rows.append(
                [
                    match["item"].strip(),
                    float(match["qty"]),
                    float(match["price"].replace(",", "")),
                ]
            )
    if not rows:
        raise ValueError(
            "No invoice lines found. This demo reads text PDFs laid out like the sample "
            "(item, quantity, unit price, amount). Scanned images need a different reading step."
        )
    return pd.DataFrame(rows, columns=COLUMNS)


def read_invoice_csv(data):
    table = pd.read_csv(io.BytesIO(data))
    table.columns = [str(c).strip().lower().replace(" ", "_") for c in table.columns]
    missing = [c for c in COLUMNS if c not in table.columns]
    if missing:
        raise ValueError("The CSV needs these columns: item, quantity, unit_price. Missing: " + ", ".join(missing))
    table = table[COLUMNS].copy()
    table["item"] = table["item"].astype(str).str.strip()
    return table


def read_invoice(name, data):
    if name.lower().endswith(".pdf"):
        return read_invoice_pdf(data)
    if name.lower().endswith(".csv"):
        return read_invoice_csv(data)
    raise ValueError("Please upload a PDF or CSV file.")
