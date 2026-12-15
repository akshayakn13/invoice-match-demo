# Three-way match checker

Checks a supplier invoice against the purchase order and the delivery record, and lists only the lines to question.

**Demo on made-up data.** There are no uploads and nothing is saved.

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
Reading the numbers off a PDF invoice. This page starts from typed-in tables.
