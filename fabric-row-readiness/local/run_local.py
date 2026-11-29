"""Run the medallion pipeline locally with SQLite and write the gold tables to results/.

No packages or database server are needed. From the repository root:

    python3 local/run_local.py
"""
from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
RESULTS = ROOT / "results"
SNAPSHOT_DATE = "2026-10-31"
RISK_WINDOW_DAYS = 60

BRONZE = {
    "bronze_projects": "projects.csv",
    "bronze_parcels": "parcels.csv",
    "bronze_parcel_budgets": "parcel_budgets.csv",
    "bronze_milestone_events": "milestone_events.csv",
    "bronze_payments": "payments.csv",
}
OUTPUTS = ["gold_parcel_status", "gold_project_summary", "data_quality_log"]


def build() -> sqlite3.Connection:
    con = sqlite3.connect(":memory:")
    for table, filename in BRONZE.items():
        with open(RAW / filename, newline="", encoding="utf-8") as fh:
            rows = list(csv.reader(fh))
        header, body = rows[0], rows[1:]
        con.execute(f"CREATE TABLE {table} ({', '.join(f'{c} TEXT' for c in header)})")
        con.executemany(f"INSERT INTO {table} VALUES ({', '.join('?' * len(header))})", body)
    con.execute("CREATE TABLE settings (snapshot_date TEXT, risk_window_days INTEGER)")
    con.execute("INSERT INTO settings VALUES (?, ?)", (SNAPSHOT_DATE, RISK_WINDOW_DAYS))
    con.executescript((ROOT / "local" / "pipeline.sql").read_text(encoding="utf-8"))
    return con


def main() -> None:
    con = build()
    RESULTS.mkdir(exist_ok=True)
    for table in OUTPUTS:
        cur = con.execute(f"SELECT * FROM {table}")
        with open(RESULTS / f"{table}.csv", "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow([c[0] for c in cur.description])
            writer.writerows(cur.fetchall())
    for row in con.execute("SELECT project_name, parcels, pct_secured, parcels_at_risk, net_variance FROM gold_project_summary"):
        print(row)
    for row in con.execute("SELECT * FROM data_quality_log"):
        print(row)


if __name__ == "__main__":
    main()
