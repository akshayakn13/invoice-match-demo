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
}
