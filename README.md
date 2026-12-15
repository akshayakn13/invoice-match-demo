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
