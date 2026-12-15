import pandas as pd
import streamlit as st

from invoice_io import make_invoice_csv, make_invoice_pdf, read_invoice
from matcher import duplicate_check, invoice_total, name_matches, summarize, three_way_match, vendor_query
from sample_data import PAID_HISTORY, SCENARIOS

st.set_page_config(
    page_title="Three-way match checker",
    page_icon=":material/fact_check:",
    layout="wide",
)

names = list(SCENARIOS)

with st.sidebar:
    tolerance = st.slider(
        "Price tolerance (%)",
        min_value=0.0,
        max_value=10.0,
        value=0.0,
        step=0.5,
        help="Ignore invoice prices that are above the purchase order by no more than this.",
    )
    st.caption("Demo on made-up data. Nothing you type is saved.")

st.title("Three-way match checker")
st.write(
    "Before paying a supplier, someone checks that the **invoice** agrees with what was "
    "**ordered** and what actually **arrived**. This page does that check and lists only the lines to question."
)

with st.expander("How to try it (about a minute)", icon=":material/help:", expanded=True):
    st.markdown(
        "1. Pick an example order below. The purchase order and delivery record appear.\n"
        "2. Under **Invoice**, choose **Upload an invoice** and click **Download sample invoice (PDF)**.\n"
        "3. Upload that PDF in the box. The page reads the lines and checks them against the order and the delivery.\n"
        "4. Read the **Result**: only the lines to question are listed, with the money involved and a draft note to the vendor.\n"
        "5. Change a number in the invoice table (for example the billed quantity) and watch the result update.\n\n"
        "Besides quantities and prices it also checks **freight and fees** against what the order allows, "
        "**tax** against the expected rate, **invoices already paid**, and item names the vendor wrote differently."
    )
    st.caption(
        "Reading works on text PDFs laid out like the sample, and on CSV files with the columns item, quantity, unit_price. "
        "Please use only the sample files here, not real invoices."
    )

scenario = st.selectbox("Pick an example order", names)
case = SCENARIOS[scenario]
po, receipt, invoice = case["frames"]
currency = case["currency"]
vendor = case["vendor"]
st.caption(f"{case['blurb']} Vendor: {vendor} · {case['country']} · amounts in {currency}.")
st.caption(
    f"Tax expected: {case['tax_label']} · Freight and fees allowed on the order: ${case['freight_allowed']:,.2f}"
)

st.session_state.setdefault("reset_n", 0)

c1, c2 = st.columns([3, 2])
with c1.container(border=True):
    st.subheader("Purchase order", anchor=False)
    st.caption(case["po_no"])
    st.dataframe(
        po,
        hide_index=True,
        column_config={
            "item": "Item",
            "quantity": st.column_config.NumberColumn("Ordered", format="%d"),
            "unit_price": st.column_config.NumberColumn("Unit price", format="$%.2f"),
        },
    )
with c2.container(border=True):
    st.subheader("Delivery record", anchor=False)
    st.caption("What arrived")
    st.dataframe(
        receipt,
        hide_index=True,
        column_config={
            "item": "Item",
            "quantity_received": st.column_config.NumberColumn("Received", format="%d"),
        },
    )
with st.container(border=True):
    st.subheader("Invoice", anchor=False)
    source = st.segmented_control(
        "Invoice source", ["Example invoice", "Upload an invoice"], default="Example invoice", key="source"
    ) or "Example invoice"

    start = invoice
    tag = "example"
    if source == "Upload an invoice":
        d1, d2 = st.columns(2)
        d1.download_button(
            "Download sample invoice (PDF)",
            make_invoice_pdf(vendor, case["invoice_no"], case["po_no"], currency, invoice),
            file_name=f"{case['invoice_no']}.pdf",
            mime="application/pdf",
            icon=":material/download:",
            use_container_width=True,
        )
        d2.download_button(
            "Download sample invoice (CSV)",
            make_invoice_csv(invoice),
            file_name=f"{case['invoice_no']}.csv",
            mime="text/csv",
            icon=":material/download:",
            use_container_width=True,
        )
        up = st.file_uploader("Upload a PDF or CSV invoice", type=["pdf", "csv"])
        st.caption("Read in memory and not saved. Please use only the sample files, not real invoices.")
        if up is None:
            st.info("No file yet, so the example invoice is shown below. Download the sample above, then upload it here.")
        else:
            try:
                start = read_invoice(up.name, up.getvalue())
                tag = f"{up.name}-{up.size}"
                st.success(f"Read {len(start)} lines from {up.name}. Check them below; you can still edit.", icon=":material/check_circle:")
            except Exception as err:  # unreadable file: say so and keep the example
                st.error(str(err), icon=":material/error:")

    st.caption(f"{case['invoice_no']} · edit the numbers and watch the result change")
    edited = st.data_editor(
        start,
        key=f"inv_{scenario}_{tag}_{st.session_state.reset_n}",
        hide_index=True,
        disabled=["item"],
        column_config={
            "item": "Item",
            "quantity": st.column_config.NumberColumn("Billed", min_value=0, format="%g"),
            "unit_price": st.column_config.NumberColumn("Unit price", min_value=0.0, format="$%.2f"),
        },
    )
    if st.button("Reset invoice", icon=":material/restart_alt:"):
        st.session_state.reset_n += 1
        st.rerun()

try:
    issues = three_way_match(
        po, receipt, edited,
        price_tolerance_pct=tolerance,
        freight_allowed=case["freight_allowed"],
        tax_rate=case["tax_rate"],
    )
    paired = name_matches(po, receipt, edited)
    total = invoice_total(edited)
except ValueError as err:
    st.error(str(err), icon=":material/error:")
    st.stop()

dupes = duplicate_check(vendor, case["invoice_no"], total, PAID_HISTORY)
if not dupes.empty:
    issues = pd.concat([dupes, issues], ignore_index=True)

stats = summarize(po, edited, issues)

st.subheader("Result")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Invoice lines checked", stats["lines_checked"], border=True)
m2.metric("Lines clean", stats["lines_clean"], border=True)
m3.metric("Lines to question", stats["exceptions"], border=True)
m4.metric(f"Money in question ({currency})", f"${stats['money_at_risk']:,.2f}", border=True)

if not paired.empty:
    with st.container(border=True):
        st.markdown(f":material/link: **{len(paired)} item name(s) written differently were paired with the purchase order.** Please confirm:")
        st.dataframe(
            paired,
            hide_index=True,
            column_config={
                "source": "Where",
                "written_as": "Written as",
                "matched_to": "Paired with PO item",
                "similarity": st.column_config.ProgressColumn("Similarity", min_value=0.0, max_value=1.0, format="%.2f"),
            },
        )
        st.caption("Names only pair when the words are close and every number (size, count) is identical.")

if issues.empty:
    st.success("Everything on this invoice matches the order and the delivery.", icon=":material/check_circle:")
else:
    severity_colors = {"High": "#fde2e2", "Medium": "#fff1d6", "Low": "#e8f0fe"}
    shown = issues[["item", "issue", "detail", "money_at_risk", "severity"]]
    styled = shown.style.map(lambda s: f"background-color: {severity_colors.get(s, '')}", subset=["severity"])
    st.dataframe(
        styled,
        hide_index=True,
        column_config={
            "item": "Item",
            "issue": "Issue",
            "detail": st.column_config.TextColumn("What we found", width="large"),
            "money_at_risk": st.column_config.NumberColumn("Money in question", format="$%.2f"),
            "severity": st.column_config.TextColumn("Level", width="small"),
        },
    )
    note = vendor_query(vendor, case["invoice_no"], issues)
    if note:
        with st.expander("Draft note to the vendor", icon=":material/mail:"):
            st.code(note, language=None)
            st.caption("Written by fixed rules, so it always matches the table above.")

history = [h for h in PAID_HISTORY if h["vendor"] == vendor]
with st.expander(f"Invoices already paid to this vendor ({len(history)})", icon=":material/history:"):
    if history:
        st.dataframe(
            pd.DataFrame(history)[["invoice_no", "amount", "paid_on"]],
            hide_index=True,
            column_config={
                "invoice_no": "Invoice",
                "amount": st.column_config.NumberColumn("Paid", format="$%.2f"),
                "paid_on": "Paid on",
            },
        )
    else:
        st.write("None on file.")
    st.caption(f"Made-up payment records. This invoice ({case['invoice_no']}, ${total:,.2f}) is compared with them.")

st.caption(
    "Reading uses fixed rules: it works on text PDFs laid out like the sample and on simple CSV files. Scanned or differently laid-out invoices need a smarter reading step, which comes next."
)
