# track-maintenance-billing-reconciliation
Automated Python &amp; SQL billing reconciliation pipeline for industrial track maintenance—detecting unbilled repairs, tie/ballast mismatches, and duplicate crew logs in seconds.


## What It Solves
Industrial track contractors and plant logistics teams lose 2%–5%+ in net margin when paper or CSV field logs (`ties installed`, `ballast tons`, `switch repairs`) fail to match accounting invoices. This 4-stage pipeline automates the entire audit:

1. **Ingest:** Loads field operations logs (`track_crew_daily_logs.csv`) and billing exports (`plant_maintenance_invoices.csv`).
2. **Sanitize:** Strips personal contact fields (`pii_cols`), normalizes join keys (`.strip().str.upper()`), and removes duplicate work orders.
3. **Reconcile:** Uses an in-memory SQL `LEFT JOIN` and `CASE` rules to classify every work order as `CLEAN`, `UNBILLED`, `MISMATCH`, or `INVALID`.
4. **Aggregate & Export:** Outputs `clean.csv`, `exceptions.csv`, and a site-by-site `summary.csv` rollup.

## How to Run
```bash
pip install pandas
python pipeline.py
```