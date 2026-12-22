import io
import sqlite3
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Revenue Assurance & Billing Reconciliation Engine",
    page_icon="📊",
    layout="wide",
)

st.title("Automated Billing & Revenue-Assurance Reconciliation Engine")
st.caption(
    "Built by Ivan Da’Shawn Clark | Industrial Rail, Hauling & Commercial Operations"
)

def load_sample_data():
    ops_df = pd.DataFrame(
        [
            {"Ticket_ID": "WO-1041", "Date": "2026-12-01", "Site": "Baton Rouge Yard", "Qty": 14.0, "Amount": 4200.00},
            {"Ticket_ID": "WO-1042", "Date": "2026-12-02", "Site": "Geismar Corridor", "Qty": 22.5, "Amount": 6750.00},
            {"Ticket_ID": "WO-1042", "Date": "2026-12-02", "Site": "Geismar Corridor", "Qty": 22.5, "Amount": 6750.00},
            {"Ticket_ID": "WO-1043", "Date": "2026-12-03", "Site": "Gonzales Spur", "Qty": 18.0, "Amount": 5400.00},
            {"Ticket_ID": "WO-1044", "Date": "2026-12-04", "Site": "Donaldsonville Dock", "Qty": 30.0, "Amount": 9000.00},
            {"Ticket_ID": "WO-1045", "Date": "2026-12-05", "Site": "Baton Rouge Yard", "Qty": 12.0, "Amount": 3600.00},
        ]
    )
    inv_df = pd.DataFrame(
        [
            {"Invoice_Ref": "WO-1041", "Billed_Qty": 14.0, "Billed_Amount": 4200.00},
            {"Invoice_Ref": "WO-1042", "Billed_Qty": 22.5, "Billed_Amount": 6750.00},
            {"Invoice_Ref": "WO-1043", "Billed_Qty": 15.0, "Billed_Amount": 4500.00},
        ]
    )
    return ops_df, inv_df

def run_reconciliation(ops_df, inv_df, ops_id_col, ops_qty_col, ops_amt_col, inv_id_col, inv_amt_col):
    raw_count = len(ops_df)
    ops_clean = ops_df.copy()
    ops_clean["_id"] = ops_clean[ops_id_col].astype(str).str.strip().str.upper()
    ops_clean["_qty"] = pd.to_numeric(ops_clean[ops_qty_col], errors="coerce").fillna(0.0)
    ops_clean["_amt"] = pd.to_numeric(ops_clean[ops_amt_col], errors="coerce").fillna(0.0)
    ops_clean = ops_clean.drop_duplicates(subset=["_id", "_qty", "_amt"])
    duplicates_removed = raw_count - len(ops_clean)

    inv_clean = inv_df.copy()
    inv_clean["_id"] = inv_clean[inv_id_col].astype(str).str.strip().str.upper()
    inv_clean["_billed_amt"] = pd.to_numeric(inv_clean[inv_amt_col], errors="coerce").fillna(0.0)
    inv_grouped = inv_clean.groupby("_id", as_index=False)["_billed_amt"].sum()

    conn = sqlite3.connect(":memory:")
    ops_clean[["_id", "_qty", "_amt"]].to_sql("ops_logs", conn, index=False, if_exists="replace")
    inv_grouped.to_sql("invoices", conn, index=False, if_exists="replace")

    query = """
    SELECT
        o._id AS Work_Order_ID,
        o._qty AS Logged_Qty,
        o._amt AS Expected_Amount,
        COALESCE(i._billed_amt, 0.0) AS Billed_Amount,
        (o._amt - COALESCE(i._billed_amt, 0.0)) AS Leakage_Amount,
        CASE
            WHEN o._qty <= 0 OR o._amt <= 0 THEN 'INVALID_ENTRY'
            WHEN i._id IS NULL THEN 'UNBILLED'
            WHEN ABS(o._amt - i._billed_amt) > 0.01 THEN 'AMOUNT_MISMATCH'
            ELSE 'MATCHED'
        END AS Audit_Status
    FROM ops_logs o
    LEFT JOIN invoices i ON o._id = i._id
    """
    reconciled = pd.read_sql_query(query, conn)
    conn.close()

    exceptions = reconciled[reconciled["Audit_Status"] != "MATCHED"].copy()
    return reconciled, exceptions, duplicates_removed

mode = st.radio(
    "Choose Input Mode:",
    ["Run Built-In Sample Audit (Instant Demo)", "Upload Your Own CSV Files"],
    horizontal=True,
)

if mode == "Run Built-In Sample Audit (Instant Demo)":
    ops_df, inv_df = load_sample_data()
    ops_id, ops_qty, ops_amt = "Ticket_ID", "Qty", "Amount"
    inv_id, inv_amt = "Invoice_Ref", "Billed_Amount"
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Sample Field / Crew Logs")
        st.dataframe(ops_df, use_container_width=True)
    with col2:
        st.subheader("Sample Accounting Invoices")
        st.dataframe(inv_df, use_container_width=True)
else:
    col1, col2 = st.columns(2)
    with col1:
        ops_file = st.file_uploader("1. Upload Operations / Field Logs (.csv)", type=["csv"])
    with col2:
        inv_file = st.file_uploader("2. Upload Accounting Invoices (.csv)", type=["csv"])

    if not ops_file or not inv_file:
        st.info("Upload both CSV files above to map your columns and run an audit.")
        st.stop()

    ops_df = pd.read_csv(ops_file)
    inv_df = pd.read_csv(inv_file)

    st.subheader("Map Your Column Headers")
    m1, m2, m3, m4, m5 = st.columns(5)
    ops_id = m1.selectbox("Ops Ticket / WO ID", ops_df.columns)
    ops_qty = m2.selectbox("Ops Quantity / Hours", ops_df.columns)
    ops_amt = m3.selectbox("Ops Dollar Amount", ops_df.columns)
    inv_id = m4.selectbox("Invoice Ticket / WO ID", inv_df.columns)
    inv_amt = m5.selectbox("Invoice Billed Amount", inv_df.columns)

if st.button("Run Reconciliation Audit", type="primary"):
    reconciled, exceptions, dups = run_reconciliation(
        ops_df, inv_df, ops_id, ops_qty, ops_amt, inv_id, inv_amt
    )
    total_leakage = exceptions["Leakage_Amount"].sum()

    st.divider()
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Unique Work Orders Audited", len(reconciled))
    k2.metric("Duplicate Rows Stripped", dups)
    k3.metric("Exceptions Flagged", len(exceptions))
    k4.metric("Total Dollar Leakage Found", f"${total_leakage:,.2f}")

    st.subheader("Flagged Revenue Exceptions (Preview)")
    st.dataframe(exceptions.head(5), use_container_width=True)

    st.link_button(
        "Pay $495 to Unlock Complete exceptions.csv Report",
        "https://payhip.com/b/Z5koa",
        type="primary",
    )
    st.caption(
        "Need a recurring weekly or monthly reconciliation pipeline? Contact Ivan Da’Shawn Clark at ivanclark445@gmail.com or 225-450-4571."
    )

    with st.expander("Auditor Mode (Internal Delivery)"):
        if st.checkbox("Unlock Full exceptions.csv Download"):
            csv_buffer = io.StringIO()
            exceptions.to_csv(csv_buffer, index=False)
            st.download_button(
                label="Download Complete exceptions.csv",
                data=csv_buffer.getvalue(),
                file_name="exceptions.csv",
                mime="text/csv",
            )