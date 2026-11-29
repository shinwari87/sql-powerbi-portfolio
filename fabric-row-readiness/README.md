# Right-of-way acquisition analytics on Microsoft Fabric

![Microsoft Fabric](https://img.shields.io/badge/Microsoft_Fabric-Lakehouse-0078D4?style=flat-square&logo=microsoft&logoColor=white)
![PySpark](https://img.shields.io/badge/PySpark-Notebooks-E25A1C?style=flat-square&logo=apachespark&logoColor=white)
![T-SQL](https://img.shields.io/badge/T--SQL-Warehouse_views-CC2927?style=flat-square&logo=microsoftsqlserver&logoColor=white)
![Power BI](https://img.shields.io/badge/Power_BI-Direct_Lake-F2C811?style=flat-square&logo=powerbi&logoColor=black)

**Will every parcel be ready before construction starts?** This project follows three fictional utility and transit projects from raw tracker exports to a Power BI report, using a bronze, silver and gold lakehouse in Microsoft Fabric.

It draws on my day-to-day work as a right-of-way data analyst and on the skills covered by my Microsoft Certified: Fabric Analytics Engineer Associate, SQL AI Developer Associate and Power BI Data Analyst Associate certifications.

![Share of parcels with rights secured, by project](preview.svg)

## What the data shows

- **Cascade Substation Expansion is the project to worry about.** Construction starts on 1 December 2026, but only 6 of its 12 parcels have a signed agreement. Four parcels are already past the date the contractor needs them, and two of those have had no owner contact at all.
- **The budget total hides nine overruns.** Payments across all three projects came in $27,922 under the approved parcel budgets. Nine individual parcels were over budget by a combined $50,992, and the largest single overrun was $17,305.
- **The raw trackers needed cleaning before any of this could be counted.** The silver layer removed 5 duplicate parcel rows exported from GIS, reformatted 19 parcel numbers, mapped 134 milestone entries to standard stage names and set aside 9 events with no date. Every payment matched a parcel once the numbers were standardised.

All figures are in [results/](results/) and come from the snapshot date of 31 October 2026.

## How it is built

```
Files/raw/*.csv ─▶ bronze_* tables ─▶ silver_* tables ─▶ gold_* tables ─▶ Power BI (Direct Lake)
                   01_bronze_ingest    02_silver_clean     03_gold_model     semantic-model/
                                       data_quality_log                      warehouse/ views
```

| Layer | What happens | Where |
|---|---|---|
| Bronze | Five CSV extracts land as Delta tables, unchanged, with the source file and load time | [notebooks/01_bronze_ingest.py](notebooks/01_bronze_ingest.py) |
| Silver | Parcel numbers standardised, duplicate exports removed (the ROW tracker wins over GIS), stage spellings mapped, undated events dropped, every rule logged | [notebooks/02_silver_clean.py](notebooks/02_silver_clean.py) |
| Gold | One row per parcel with current stage, spend, variance and construction readiness, plus a project summary | [notebooks/03_gold_model.py](notebooks/03_gold_model.py) |
| Warehouse | T-SQL views for parcels needing action (with the next step), budget overruns and stage counts | [warehouse/reporting_views.sql](warehouse/reporting_views.sql) |
| Semantic model | DAX measures for % rights secured, parcels at risk, net variance and red/amber/green status | [semantic-model/measures.dax](semantic-model/measures.dax) |

A parcel counts as **rights secured** once its agreement is signed. If it is not secured, it is **past need date** when the possession date has passed, **at risk** within 60 days of it, and **on track** otherwise. The snapshot date and the 60-day window are notebook parameters, so a Fabric pipeline can run the gold notebook for any week.

## Run it in Microsoft Fabric

1. Create a lakehouse named `ROW_Lakehouse` and upload the files in `data/raw/` to `Files/raw/`.
2. Import the three notebooks, attach them to the lakehouse and run them in order, or chain them in a data pipeline.
3. In the lakehouse's SQL analytics endpoint, run `warehouse/reporting_views.sql`.
4. Create a semantic model on `gold_parcel_status` and `gold_project_summary`, relate them on `project_id`, and add the measures from `semantic-model/measures.dax`.

## Check the results without Fabric

The same rules are written in SQLite in [local/pipeline.sql](local/pipeline.sql), so anyone can reproduce the gold tables with Python 3.10 or newer and no extra packages. Run these commands from this folder:

```sh
python3 tools/generate_data.py   # rebuild the fictional raw files (optional, deterministic)
python3 local/run_local.py       # run bronze → silver → gold and write results/
python3 -m unittest -v           # check the cleaning rules and that results/ is current
python3 tools/build_preview.py   # redraw preview.svg
```

## About the data

Every project, parcel, owner, amount and date is invented by [tools/generate_data.py](tools/generate_data.py). None of it comes from an employer, client or property owner. The generator adds the kinds of problems real trackers collect, such as mistyped parcel numbers, duplicate exports and blank dates, so the cleaning steps have real work to do.

---

**Nasratullah Shinwari** · Senior right-of-way data analyst · PMP · Microsoft Certified: Fabric Analytics Engineer, SQL AI Developer and Power BI Data Analyst Associate
More work: [all case studies](../README.md) · [Résumé](../RESUME.md)
