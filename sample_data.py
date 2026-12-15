"""Made-up orders for the demo. Vendors, items and prices are fictional."""

import pandas as pd

VENDOR = "Lone Star Packaging Supply"


def _frames(po, receipt, invoice):
    return (
        pd.DataFrame(po, columns=["item", "quantity", "unit_price"]),
        pd.DataFrame(receipt, columns=["item", "quantity_received"]),
        pd.DataFrame(invoice, columns=["item", "quantity", "unit_price"]),
    )


SCENARIOS = {
    "Everything matches": {
        "po_no": "PO-1041",
        "invoice_no": "INV-88213",
        "blurb": "A normal delivery. The checker should find nothing to question.",
        "frames": _frames(
            po=[
                ["Printed pouches (1,000 pack)", 12, 64.00],
                ["Shipping cartons", 150, 1.85],
                ["Toffee sauce, 5 gal pail", 40, 38.50],
            ],
            receipt=[
                ["Printed pouches (1,000 pack)", 12],
                ["Shipping cartons", 150],
                ["Toffee sauce, 5 gal pail", 40],
            ],
            invoice=[
                ["Printed pouches (1,000 pack)", 12, 64.00],
                ["Shipping cartons", 150, 1.85],
                ["Toffee sauce, 5 gal pail", 40, 38.50],
            ],
        ),
    },
    "Short delivery and a price rise": {
        "po_no": "PO-1042",
        "invoice_no": "INV-88307",
        "blurb": "Some cartons never arrived but were billed, and one price went up.",
        "frames": _frames(
            po=[
                ["Printed pouches (1,000 pack)", 12, 64.00],
                ["Shipping cartons", 150, 1.85],
                ["Toffee sauce, 5 gal pail", 40, 38.50],
                ["Seasoning blend, 25 lb bag", 25, 12.40],
            ],
            receipt=[
                ["Printed pouches (1,000 pack)", 12],
                ["Shipping cartons", 120],
                ["Toffee sauce, 5 gal pail", 40],
                ["Seasoning blend, 25 lb bag", 25],
            ],
            invoice=[
                ["Printed pouches (1,000 pack)", 12, 64.00],
                ["Shipping cartons", 150, 1.85],
                ["Toffee sauce, 5 gal pail", 40, 41.25],
                ["Seasoning blend, 25 lb bag", 25, 12.40],
            ],
        ),
    },
    "An item nobody ordered": {
        "po_no": "PO-1043",
        "invoice_no": "INV-88455",
        "blurb": "A surprise freight charge, extra pouches, and one item not billed yet.",
        "frames": _frames(
            po=[
                ["Printed pouches (1,000 pack)", 12, 64.00],
                ["Shipping cartons", 150, 1.85],
                ["Toffee sauce, 5 gal pail", 40, 38.50],
            ],
            receipt=[
                ["Printed pouches (1,000 pack)", 14],
                ["Shipping cartons", 150],
                ["Toffee sauce, 5 gal pail", 40],
            ],
            invoice=[
                ["Printed pouches (1,000 pack)", 14, 64.00],
                ["Shipping cartons", 150, 1.85],
                ["Rush freight surcharge", 1, 85.00],
            ],
        ),
    },
    "US: one price crept up": {
        "vendor": "Prairie Label & Print Co. (Tulsa, OK)",
        "country": "US",
        "currency": "USD",
        "po_no": "PO-2051",
        "invoice_no": "INV-31770",
        "blurb": "Delivery is complete, but the label price is higher than agreed. Try the tolerance slider on the left.",
        "frames": _frames(
            po=[
                ["Custom bag labels (5,000 roll)", 8, 42.00],
                ["Thermal ribbons", 20, 6.75],
                ["Packing tape", 36, 3.20],
            ],
            receipt=[
                ["Custom bag labels (5,000 roll)", 8],
                ["Thermal ribbons", 20],
                ["Packing tape", 36],
            ],
            invoice=[
                ["Custom bag labels (5,000 roll)", 8, 45.50],
                ["Thermal ribbons", 20, 6.75],
                ["Packing tape", 36, 3.20],
            ],
        ),
    },
    "US: extra trays and a fuel charge": {
        "vendor": "Gulf Coast Food Distributors (Houston, TX)",
        "country": "US",
        "currency": "USD",
        "po_no": "PO-2052",
        "invoice_no": "INV-77412",
        "blurb": "Two trays billed that never arrived, plus a fuel surcharge nobody agreed to.",
        "frames": _frames(
            po=[
                ["Peanut oil, 35 lb jug", 10, 54.00],
                ["Sea salt, 50 lb bag", 6, 21.50],
                ["Paper trays (500 ct)", 14, 18.75],
            ],
            receipt=[
                ["Peanut oil, 35 lb jug", 10],
                ["Sea salt, 50 lb bag", 6],
                ["Paper trays (500 ct)", 12],
            ],
            invoice=[
                ["Peanut oil, 35 lb jug", 10, 54.00],
                ["Sea salt, 50 lb bag", 6, 21.50],
                ["Paper trays (500 ct)", 14, 18.75],
                ["Fuel surcharge", 1, 42.00],
            ],
        ),
    },
    "Canada: short delivery (CAD)": {
        "vendor": "Maple Ridge Ingredients Ltd. (Mississauga, ON)",
        "country": "Canada",
        "currency": "CAD",
        "po_no": "PO-C7301",
        "invoice_no": "INV-20418",
        "tax_rate": 13.0,
        "tax_label": "HST 13% (Ontario)",
        "blurb": "Four bags of brown sugar were billed but the truck only brought sixteen of twenty. The HST is worked out correctly.",
        "frames": _frames(
            po=[
                ["Maple syrup, 20 L pail", 12, 96.00],
                ["Brown sugar, 25 kg bag", 20, 38.40],
                ["Oat flour, 20 kg bag", 15, 29.75],
            ],
            receipt=[
                ["Maple syrup, 20 L pail", 12],
                ["Brown sugar, 25 kg bag", 16],
                ["Oat flour, 20 kg bag", 15],
            ],
            invoice=[
                ["Maple syrup, 20 L pail", 12, 96.00],
                ["Brown sugar, 25 kg bag", 20, 38.40],
                ["Oat flour, 20 kg bag", 15, 29.75],
                ["HST 13%", 1, 307.61],
            ],
        ),
    },
    "Canada: price rise and a pallet fee (CAD)": {
        "vendor": "Northern Lakes Packaging Inc. (Winnipeg, MB)",
        "country": "Canada",
        "currency": "CAD",
        "po_no": "PO-C7302",
        "invoice_no": "INV-5589",
        "tax_rate": 5.0,
        "tax_label": "GST 5% (Manitoba)",
        "blurb": "Pouch price went up, a pallet fee appeared, the GST was worked out wrong, and the label rolls arrived but were not billed.",
        "frames": _frames(
            po=[
                ["Kraft stand-up pouches (500 pack)", 10, 71.20],
                ["Corrugated cartons", 200, 2.35],
                ["Label rolls", 6, 24.00],
            ],
            receipt=[
                ["Kraft stand-up pouches (500 pack)", 10],
                ["Corrugated cartons", 200],
                ["Label rolls", 6],
            ],
            invoice=[
                ["Kraft stand-up pouches (500 pack)", 10, 74.90],
                ["Corrugated cartons", 200, 2.35],
                ["Pallet fee", 2, 15.00],
                ["GST 5%", 1, 74.94],
            ],
        ),
    },
    "US: invoice already paid": {
        "vendor": "Prairie Label & Print Co. (Tulsa, OK)",
        "country": "US",
        "currency": "USD",
        "po_no": "PO-2050",
        "invoice_no": "INV-31702",
        "blurb": "Every line matches, but this invoice number was paid last month. Open 'Invoices already paid' below.",
        "frames": _frames(
            po=[
                ["Custom bag labels (5,000 roll)", 6, 42.00],
                ["Thermal ribbons", 10, 6.75],
            ],
            receipt=[
                ["Custom bag labels (5,000 roll)", 6],
                ["Thermal ribbons", 10],
            ],
            invoice=[
                ["Custom bag labels (5,000 roll)", 6, 42.00],
                ["Thermal ribbons", 10, 6.75],
            ],
        ),
    },
    "US: vendor uses its own item names": {
        "vendor": "Gulf Coast Food Distributors (Houston, TX)",
        "country": "US",
        "currency": "USD",
        "po_no": "PO-2060",
        "invoice_no": "INV-77590",
        "blurb": "The vendor writes item names its own way. The checker pairs them with the purchase order and shows you each pairing to confirm.",
        "frames": _frames(
            po=[
                ["Peanut oil, 35 lb jug", 8, 54.00],
                ["Sea salt, 50 lb bag", 4, 21.50],
                ["Paper trays (500 ct)", 10, 18.75],
            ],
            receipt=[
                ["Peanut oil, 35 lb jug", 8],
                ["Sea salt, 50 lb bag", 4],
                ["Paper trays (500 ct)", 8],
            ],
            invoice=[
                ["Oil, peanut - 35 lb jug", 8, 54.00],
                ["Salt, sea (50 lb bag)", 4, 21.50],
                ["Paper trays 500ct", 10, 18.75],
            ],
        ),
    },
}

# Invoices already paid (made up), used by the duplicate check.
PAID_HISTORY = [
    {"vendor": "Prairie Label & Print Co. (Tulsa, OK)", "invoice_no": "INV-31702", "amount": 319.50, "paid_on": "2026-11-20"},
    {"vendor": "Prairie Label & Print Co. (Tulsa, OK)", "invoice_no": "INV-31655", "amount": 512.40, "paid_on": "2026-10-28"},
    {"vendor": "Lone Star Packaging Supply", "invoice_no": "INV-87940", "amount": 1206.25, "paid_on": "2026-11-14"},
    {"vendor": "Gulf Coast Food Distributors (Houston, TX)", "invoice_no": "INV-77120", "amount": 884.10, "paid_on": "2026-11-05"},
    {"vendor": "Maple Ridge Ingredients Ltd. (Mississauga, ON)", "invoice_no": "INV-20377", "amount": 2140.88, "paid_on": "2026-11-26"},
]

for _case in SCENARIOS.values():
    _case.setdefault("vendor", VENDOR)
    _case.setdefault("country", "US")
    _case.setdefault("currency", "USD")
    _case.setdefault("tax_rate", None)
    _case.setdefault("tax_label", "No tax expected (resale purchase)")
    _case.setdefault("freight_allowed", 0.0)
