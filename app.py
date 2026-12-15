import pandas as pd
import streamlit as st

from matcher import summarize, three_way_match, vendor_query
from sample_data import SCENARIOS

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

choice = st.segmented_control("Pick an example order", names, default=names[0])
scenario = choice or names[0]
case = SCENARIOS[scenario]
po, receipt, invoice = case["frames"]
currency = case["currency"]
vendor = case["vendor"]
st.caption(f"{case['blurb']} Vendor: {vendor} · {case['country']} · amounts in {currency}.")
if case["country"] == "Canada":
    st.caption("GST/HST is left out here: this demo compares the pre-tax lines.")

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
    st.caption(f"{case['invoice_no']} · edit the numbers and watch the result change")
    edited = st.data_editor(
        invoice,
        key=f"inv_{scenario}_{st.session_state.reset_n}",
        hide_index=True,
        disabled=["item"],
        column_config={
            "item": "Item",
            "quantity": st.column_config.NumberColumn("Billed", min_value=0, format="%d"),
            "unit_price": st.column_config.NumberColumn("Unit price", min_value=0.0, format="$%.2f"),
        },
    )
    if st.button("Reset invoice", icon=":material/restart_alt:"):
        st.session_state.reset_n += 1
        st.rerun()

try:
    issues = three_way_match(po, receipt, edited, price_tolerance_pct=tolerance)
except ValueError as err:
    st.error(str(err), icon=":material/error:")
    st.stop()

stats = summarize(po, edited, issues)

st.subheader("Result")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Invoice lines checked", stats["lines_checked"], border=True)
m2.metric("Lines clean", stats["lines_clean"], border=True)
m3.metric("Lines to question", stats["exceptions"], border=True)
m4.metric(f"Money in question ({currency})", f"${stats['money_at_risk']:,.2f}", border=True)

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

st.caption(
    "This page starts from typed-in tables. Reading the numbers off a PDF invoice is a separate step."
)
