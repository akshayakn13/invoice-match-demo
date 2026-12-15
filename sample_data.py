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
        "blurb": "Four bags of brown sugar were billed but the truck only brought sixteen of twenty.",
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
            ],
        ),
    },
    "Canada: price rise and a pallet fee (CAD)": {
        "vendor": "Northern Lakes Packaging Inc. (Winnipeg, MB)",
        "country": "Canada",
        "currency": "CAD",
        "po_no": "PO-C7302",
        "invoice_no": "INV-5589",
        "blurb": "Pouch price went up, a pallet fee appeared, and the label rolls arrived but were not billed.",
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
            ],
        ),
    },
}

for _case in SCENARIOS.values():
    _case.setdefault("vendor", VENDOR)
    _case.setdefault("country", "US")
    _case.setdefault("currency", "USD")
