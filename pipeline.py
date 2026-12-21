import sqlite3
import pandas as pd

# 1. INGEST
ops = pd.read_csv("track_crew_daily_logs.csv")
bill = pd.read_csv("plant_maintenance_invoices.csv")

# 2. SANITIZE
pii_cols = ["foreman_name", "foreman_phone"]
ops = ops.drop(columns=pii_cols, errors="ignore")
bill = bill.drop(columns=pii_cols, errors="ignore")
ops["work_order_id"] = ops["work_order_id"].astype(str).str.strip().str.upper()
bill["work_order_id"] = bill["work_order_id"].astype(str).str.strip().str.upper()
ops = ops.drop_duplicates(subset=["work_order_id"])

# 3. RECONCILE
conn = sqlite3.connect(":memory:")
ops.to_sql("ops", conn, index=False)
bill.to_sql("bill", conn, index=False)

query = """
SELECT o.plant_spur, o.work_order_id, o.ties_installed, b.billed_ties,
    CASE
        WHEN o.ties_installed IS NULL OR o.ties_installed <= 0 THEN 'INVALID'
        WHEN b.work_order_id IS NULL THEN 'UNBILLED'
        WHEN o.ties_installed <> b.billed_ties THEN 'MISMATCH'
        ELSE 'CLEAN'
    END AS status
FROM ops o
LEFT JOIN bill b ON o.work_order_id = b.work_order_id
"""
res = pd.read_sql_query(query, conn)

# 4. AGGREGATE and EXPORT
summary = res.groupby(["plant_spur", "status"])["ties_installed"].agg(["count", "sum"])
res[res["status"] == "CLEAN"].to_csv("clean.csv", index=False)
res[res["status"] != "CLEAN"].to_csv("exceptions.csv", index=False)
summary.to_csv("summary.csv")