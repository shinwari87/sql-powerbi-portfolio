"""Draw preview.svg for the README from results/gold_project_summary.csv."""
import csv
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
rows = list(csv.DictReader(open(ROOT / "results" / "gold_project_summary.csv", encoding="utf-8")))

W, LEFT, BAR_W, ROW_H, TOP = 760, 270, 360, 64, 86
H = TOP + ROW_H * len(rows) + 40
out = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
    f'aria-label="Share of parcels with rights secured, by project">',
    f'<rect width="{W}" height="{H}" rx="10" fill="#ffffff" stroke="#d0d7de"/>',
    '<style>text{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;fill:#1f2328}'
    '.s{fill:#59636e;font-size:12px}.n{font-size:14px;font-weight:600}.v{font-size:13px;font-weight:600}</style>',
    '<text x="24" y="38" font-size="18" font-weight="700">Rights secured before construction</text>',
    '<text x="24" y="60" class="s">Share of parcels with a signed agreement or later · fictional data · snapshot 31 Oct 2026</text>',
]
for i, r in enumerate(rows):
    y = TOP + i * ROW_H
    pct = float(r["pct_secured"])
    risk = int(r["parcels_at_risk"])
    colour = "#1a7f37" if risk == 0 else ("#bf8700" if pct >= 60 else "#cf222e")
    out += [
        f'<text x="24" y="{y + 18}" class="n">{escape(r["project_name"])}</text>',
        f'<text x="24" y="{y + 36}" class="s">Construction starts {r["construction_start"]} · {r["parcels"]} parcels</text>',
        f'<rect x="{LEFT}" y="{y + 8}" width="{BAR_W}" height="20" rx="4" fill="#eef1f4"/>',
        f'<rect x="{LEFT}" y="{y + 8}" width="{BAR_W * pct / 100:.1f}" height="20" rx="4" fill="{colour}"/>',
        f'<text x="{LEFT + BAR_W + 12}" y="{y + 23}" class="v">{pct:.0f}%</text>',
        f'<text x="{LEFT}" y="{y + 46}" class="s">{risk} parcel{"s" if risk != 1 else ""} at risk or past the need date</text>',
    ]
out.append("</svg>")
(ROOT / "preview.svg").write_text("\n".join(out) + "\n", encoding="utf-8")
print("wrote preview.svg")
