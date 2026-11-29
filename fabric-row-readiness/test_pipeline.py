"""Checks for the local reproduction of the medallion pipeline.  Run: python3 -m unittest -v"""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "local"))
import run_local  # noqa: E402


class PipelineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.con = run_local.build()

    def q(self, sql):
        return self.con.execute(sql).fetchall()

    def test_parcel_numbers_are_standardised(self):
        bad = self.q("SELECT parcel_number FROM silver_parcels WHERE parcel_number NOT GLOB '[0-9][0-9][0-9]-[0-9][0-9][0-9]-[0-9][0-9][0-9]'")
        self.assertEqual(bad, [])

    def test_duplicates_removed_and_every_parcel_has_a_budget(self):
        self.assertEqual(self.q("SELECT COUNT(*) FROM silver_parcels"), self.q("SELECT COUNT(*) FROM bronze_parcel_budgets"))
        self.assertEqual(self.q("SELECT COUNT(*) FROM silver_parcels WHERE approved_budget IS NULL"), [(0,)])
        self.assertEqual(self.q("SELECT COUNT(*) - COUNT(DISTINCT parcel_number) FROM silver_parcels"), [(0,)])

    def test_every_stage_spelling_is_mapped(self):
        unmapped = self.q("SELECT DISTINCT e.stage FROM bronze_milestone_events e LEFT JOIN stage_map m ON m.raw_stage = lower(trim(e.stage)) WHERE m.stage IS NULL")
        self.assertEqual(unmapped, [])

    def test_every_payment_matches_a_parcel(self):
        self.assertEqual(self.q("SELECT rows_affected FROM data_quality_log WHERE check_name = 'Payments with no matching parcel'"), [(0,)])

    def test_readiness_rules(self):
        rows = self.q("SELECT stage_order, days_until_needed, readiness FROM gold_parcel_status")
        for stage_order, days, readiness in rows:
            if stage_order >= 3:
                self.assertEqual(readiness, "Rights secured")
            elif days < 0:
                self.assertEqual(readiness, "Past need date")
            elif days <= run_local.RISK_WINDOW_DAYS:
                self.assertEqual(readiness, "At risk")
            else:
                self.assertEqual(readiness, "On track")

    def test_summary_adds_up(self):
        self.assertEqual(self.q("SELECT SUM(parcels) FROM gold_project_summary"), self.q("SELECT COUNT(*) FROM gold_parcel_status"))
        self.assertEqual(self.q("SELECT ROUND(SUM(amount_paid), 2) FROM gold_project_summary"),
                         self.q("SELECT ROUND(SUM(amount), 2) FROM silver_payments"))

    def test_checked_in_results_are_current(self):
        for table in run_local.OUTPUTS:
            cur = self.con.execute(f"SELECT * FROM {table}")
            expected = [[c[0] for c in cur.description]] + [["" if v is None else str(v) for v in r] for r in cur.fetchall()]
            with open(ROOT / "results" / f"{table}.csv", newline="", encoding="utf-8") as fh:
                self.assertEqual(list(csv.reader(fh)), expected, f"results/{table}.csv is stale; run local/run_local.py")


if __name__ == "__main__":
    unittest.main()
