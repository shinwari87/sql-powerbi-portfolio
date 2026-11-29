"""Generate the fictional raw files in data/raw/.

Every project, parcel, owner and amount is invented. The raw extracts deliberately
contain the problems a real right-of-way tracker accumulates, so the silver layer
has something to fix:

* parcel numbers typed with different separators and casing
* the same parcel exported twice from two trackers
* milestone events with blank dates or a stage name spelled differently
* payments recorded against a parcel number that has a stray space

Run from the repository root:  python3 tools/generate_data.py
"""
from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
SNAPSHOT = date(2026, 10, 31)

PROJECTS = [
    # project_id, name, program, county, construction start
    ("P100", "Ridgeline 115 kV Rebuild", "Electric transmission", "Kittson", date(2027, 3, 1)),
    ("P200", "Harbor Line Light Rail Extension", "Transit", "Marlow", date(2027, 1, 15)),
    ("P300", "Cascade Substation Expansion", "Electric distribution", "Kittson", date(2026, 12, 1)),
]
PARCELS_PER_PROJECT = {"P100": 26, "P200": 22, "P300": 12}
INTEREST = ["Permanent easement", "Temporary construction easement", "Fee acquisition"]
STAGES = ["Owner contact", "Offer delivered", "Agreement signed", "Payment issued", "Recorded"]
STAGE_SPELLINGS = {
    "Owner contact": ["Owner contact", "owner contact", "Initial contact"],
    "Offer delivered": ["Offer delivered", "Offer Delivered", "offer sent"],
    "Agreement signed": ["Agreement signed", "Signed agreement", "agreement signed"],
    "Payment issued": ["Payment issued", "payment issued", "Paid"],
    "Recorded": ["Recorded", "recorded", "Recorded with county"],
}
SURNAMES = ["Alder", "Birch", "Calloway", "Dunmore", "Ellery", "Fairweather", "Garrow", "Holloway",
            "Ingram", "Juniper", "Kestrel", "Linden", "Marsh", "Northcott", "Oakes", "Pembrook",
            "Quill", "Rowan", "Sterling", "Thorne", "Underhill", "Vale", "Whitlock", "Yarrow"]


def messy_parcel_number(clean: str, rng: random.Random) -> str:
    """Return the parcel number the way a person might have typed it."""
    style = rng.random()
    if style < 0.6:
        return clean
    if style < 0.75:
        return clean.replace("-", "")
    if style < 0.88:
        return clean.lower()
    return " " + clean + " "


def main() -> None:
    rng = random.Random(20261110)
    RAW.mkdir(parents=True, exist_ok=True)

    projects_rows = []
    parcels_rows = []
    events_rows = []
    payments_rows = []
    budgets_rows = []

    for pid, name, program, county, start in PROJECTS:
        projects_rows.append({
            "project_id": pid, "project_name": name, "program": program,
            "county": county, "construction_start": start.isoformat(),
        })
        for n in range(1, PARCELS_PER_PROJECT[pid] + 1):
            parcel = f"{pid[1]}{rng.randint(10, 99)}-{n:03d}-{rng.randint(100, 999)}"
            interest = rng.choices(INTEREST, weights=[5, 3, 2])[0]
            acres = round(rng.uniform(0.08, 3.6), 2)
            rate = {"Permanent easement": 18000, "Temporary construction easement": 6000,
                    "Fee acquisition": 52000}[interest]
            budget = round(acres * rate * rng.uniform(0.85, 1.25), -2) + 2500
            need_by = start - timedelta(days=rng.choice([30, 45, 60, 90]))
            owner = f"{rng.choice(SURNAMES)} {rng.choice(['Family Trust', 'LLC', 'Holdings', 'Properties', 'Estate'])}"

            parcels_rows.append({
                "project_id": pid,
                "parcel_number": messy_parcel_number(parcel, rng),
                "owner_name": owner,
                "interest_type": interest,
                "acres": f"{acres:.2f}",
                "possession_needed_by": need_by.isoformat(),
                "source_system": "ROW tracker",
            })
            if rng.random() < 0.12:  # duplicate export from the GIS layer
                parcels_rows.append({
                    "project_id": pid, "parcel_number": parcel.replace("-", ""),
                    "owner_name": owner.upper(), "interest_type": interest,
                    "acres": f"{acres:.2f}", "possession_needed_by": need_by.isoformat(),
                    "source_system": "GIS export",
                })
            budgets_rows.append({"project_id": pid, "parcel_number": parcel, "approved_budget": f"{budget:.2f}"})

            # How far the parcel has progressed by the snapshot date.
            reached = rng.choices(range(0, 6), weights=[1, 3, 4, 4, 4, 9])[0]
            day = date(2026, 1, 5) + timedelta(days=rng.randint(0, 120))
            for i in range(reached):
                stage = STAGES[i]
                event_date = day
                if event_date > SNAPSHOT:
                    break
                written = "" if rng.random() < 0.04 else event_date.isoformat()
                events_rows.append({
                    "parcel_number": messy_parcel_number(parcel, rng),
                    "stage": rng.choice(STAGE_SPELLINGS[stage]),
                    "event_date": written,
                    "entered_by": rng.choice(["agent01", "agent02", "agent03", "tech04"]),
                })
                if stage == "Payment issued":
                    overrun = rng.random() < 0.22
                    amount = budget * (rng.uniform(1.06, 1.35) if overrun else rng.uniform(0.82, 1.0))
                    payments_rows.append({
                        "parcel_number": messy_parcel_number(parcel, rng),
                        "voucher_number": f"V{rng.randint(100000, 999999)}",
                        "payment_date": event_date.isoformat(),
                        "amount": f"{round(amount, 2):.2f}",
                    })
                day = event_date + timedelta(days=rng.randint(9, 55))

    def write(name: str, rows: list[dict]) -> None:
        with open(RAW / name, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

    rng.shuffle(events_rows)
    write("projects.csv", projects_rows)
    write("parcels.csv", parcels_rows)
    write("milestone_events.csv", events_rows)
    write("payments.csv", payments_rows)
    write("parcel_budgets.csv", budgets_rows)
    print(f"projects={len(projects_rows)} parcels={len(parcels_rows)} events={len(events_rows)} "
          f"payments={len(payments_rows)} budgets={len(budgets_rows)}")


if __name__ == "__main__":
    main()
