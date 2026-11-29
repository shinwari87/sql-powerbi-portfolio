# SQL & Power BI portfolio

**Nasratullah Shinwari** · Data analyst · Project Management Professional (PMP) · Three Microsoft Certified Associate credentials

![Microsoft Certified: Fabric Analytics Engineer Associate](https://img.shields.io/badge/Microsoft_Certified-Fabric_Analytics_Engineer_Associate-0078D4?style=flat-square&logo=microsoft&logoColor=white)
![Microsoft Certified: SQL AI Developer Associate](https://img.shields.io/badge/Microsoft_Certified-SQL_AI_Developer_Associate-0078D4?style=flat-square&logo=microsoft&logoColor=white)
![Microsoft Certified: Power BI Data Analyst Associate](https://img.shields.io/badge/Microsoft_Certified-Power_BI_Data_Analyst_Associate-0078D4?style=flat-square&logo=microsoft&logoColor=white)
![Project Management Professional (PMP)](https://img.shields.io/badge/PMI-PMP-1F6F78?style=flat-square)

I turn operational records into reports that show which milestones are slipping, why, and where to act. I bring more than 15 years of project coordination and operations experience, including right-of-way data analysis for Puget Sound Energy and Sound Transit projects and document control for a $150 million UNDP program. [Read my résumé](RESUME.md).

Four case studies use fictional data to answer operational questions. Each includes the source records, SQL and results.

| Case study | Decision | Tools |
|---|---|---|
| [Right-of-way parcel readiness](fabric-row-readiness/) | Will every parcel be ready before construction starts? | Microsoft Fabric, PySpark, T-SQL, Power BI, DAX |
| [IT service desk response](support-sla/) | Which support queues miss response targets, and which tickets need attention now? | SQLite, Power BI, DAX, Python |
| [Project delivery review](project-delivery/) | Which projects need a budget or schedule review first? | SQLite, Power BI, DAX, Python |
| [Marketplace contribution](marketplace-profit/) | Which products earn money after refunds, shipping, fees, and advertising? | SQLite, Python |

### Right-of-way parcel readiness on Microsoft Fabric

![Share of parcels with rights secured, by project](fabric-row-readiness/preview.svg)

Cascade Substation Expansion starts construction on 1 December 2026, but only 6 of its 12 parcels have signed agreements. A bronze, silver and gold lakehouse built with PySpark notebooks, T-SQL views and a Power BI Direct Lake model traces the gap back to the raw trackers. [Explore the Fabric project](fabric-row-readiness/).

### IT service desk response

![First-response performance for four support queues](support-sla/preview.svg)

The Identity queue missed 16 first-response targets. The report separates unanswered tickets that are already overdue from those still within their response window. [Inspect the SQL, Power BI report, and ticket-level results](support-sla/).

### Project delivery review

![Budget use for six fictional projects. Two exceed budget, with three overdue milestones across the portfolio.](project-delivery/preview.svg)

Overall spend is below the portfolio budget, but that total hides two project overruns. Cedar Intake Retrofit is $46,500 over budget and has an overdue readiness review. [Explore the SQL and Power BI project](project-delivery/).

### Marketplace contribution

![Contribution by product. The folding kettle is the only loss-making product.](marketplace-profit/preview.svg)

The folding kettle generated $1,121.66 in gross sales and lost $165.67 after variable costs and advertising. The case study traces that result to the underlying order lines and charges. [Explore the profit analysis](marketplace-profit/).

## Certifications

| Certification | Issuer | Earned | Valid through | Credential ID |
|---|---|---|---|---|
| Microsoft Certified: Fabric Analytics Engineer Associate | Microsoft | Nov 10, 2026 | Nov 10, 2027 | 1E62D2D8349E44A3 |
| Microsoft Certified: SQL AI Developer Associate | Microsoft | Nov 6, 2026 | Nov 6, 2027 | 928C467F048D476F |
| Microsoft Certified: Power BI Data Analyst Associate | Microsoft | Oct 29, 2026 | Oct 29, 2027 | CF2072B375665B31 |
| Project Management Professional (PMP) | PMI | Jan 2026 | Jan 2029 | |

The Microsoft credentials can be verified online through Microsoft Learn.

## Run the projects

Download the repository with **Code → Download ZIP** and unzip it. Open any project's **dashboard.html** in a browser to filter the results. The delivery and service desk projects also include native Power BI Desktop reports for Windows.

To reproduce the results, run the following commands from the repository root with Python 3.10 or newer. No additional Python packages or database server are required.

```sh
python3 run.py
python3 -m unittest -v
python3 tools/build_reports.py
python3 tools/build_previews.py
python3 tools/build_powerbi.py
python3 tools/build_support.py
```

The Fabric project has its own commands; see [fabric-row-readiness](fabric-row-readiness/).

All projects, transactions, costs, dates, and products are illustrative. The data come from no employer, client, or customer records.
