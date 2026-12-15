# Three-way match checker

Checks a supplier invoice against the purchase order and the delivery record, and lists only the lines to question.

**Demo on made-up data.** You can upload the sample invoice (PDF or CSV) that the page offers; files are read in memory and nothing is saved. Please don't upload real invoices.

## Rules
For each invoice line:
1. Not on the purchase order: *Not ordered*
2. Billed more than was received: *Billed more than received*
3. Billed more than was ordered: *Billed more than ordered*
4. Unit price above the PO price (after an optional tolerance): *Price above PO*

For each PO item that arrived but is not on the invoice: *Received, not billed* (low priority).

Deliveries are summed, because one order can arrive in several parts.

Freight, fees and surcharges are checked against what the order allows: *Charge not agreed*.
Tax lines (sales tax, GST, HST, PST, VAT) are checked against the expected rate, worked out on the invoice's other lines:
*Tax above expected rate*, *Tax not expected*, or (low priority) *Tax below expected rate* and *No tax billed*.

Item names the vendor writes differently ("Cartons - shipping" for "Shipping cartons") are paired with the purchase order
and listed for a person to confirm. Names only pair when the words are close and every number (size, count) is identical,
so "5 gal pail" never pairs with "1 gal pail".

Each invoice is compared with invoices already paid to the same vendor: same number is *Already paid*;
same total under a new number is *Possible duplicate*.

## Run it
```
pip install -r requirements.txt
streamlit run app.py
```

## Test it
```
pip install pytest
pytest
```

## Not included yet
Reading arbitrary invoices. The PDF reader is rule-based and only handles text PDFs laid out like the sample (item, quantity, unit price, amount). Scanned or differently laid-out invoices need a smarter reading step. GST/HST and other tax lines are not checked.
