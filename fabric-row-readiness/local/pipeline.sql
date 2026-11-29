-- Local reproduction of the Fabric medallion pipeline (SQLite dialect).
-- The same rules run in notebooks/ (PySpark) and warehouse/ (T-SQL) inside Microsoft Fabric.
-- Bronze tables are the raw CSVs loaded as text by local/run_local.py.

-- ---------------------------------------------------------------- silver

-- Parcel numbers arrive as "148-001-760", "148001760", " 148-001-760 " or lower case.
-- Strip everything but the digits and rebuild the ddd-ddd-ddd format.
CREATE TEMP VIEW v_parcels_normalized AS
SELECT
  project_id,
  substr(d, 1, 3) || '-' || substr(d, 4, 3) || '-' || substr(d, 7, 3) AS parcel_number,
  owner_name, interest_type, CAST(acres AS REAL) AS acres,
  possession_needed_by, source_system,
  -- The ROW tracker is the system of record; the GIS export is only a fallback.
  ROW_NUMBER() OVER (
    PARTITION BY project_id, d
    ORDER BY CASE source_system WHEN 'ROW tracker' THEN 0 ELSE 1 END
  ) AS rn
FROM (SELECT *, replace(replace(upper(trim(parcel_number)), '-', ''), ' ', '') AS d FROM bronze_parcels);

CREATE TABLE silver_parcels AS
SELECT p.project_id, p.parcel_number, p.owner_name, p.interest_type, p.acres,
       p.possession_needed_by, CAST(b.approved_budget AS REAL) AS approved_budget
FROM v_parcels_normalized p
LEFT JOIN bronze_parcel_budgets b
  ON b.project_id = p.project_id AND b.parcel_number = p.parcel_number
WHERE p.rn = 1;

CREATE TABLE stage_map (raw_stage TEXT PRIMARY KEY, stage TEXT, stage_order INTEGER);
INSERT INTO stage_map VALUES
  ('owner contact', 'Owner contact', 1), ('initial contact', 'Owner contact', 1),
  ('offer delivered', 'Offer delivered', 2), ('offer sent', 'Offer delivered', 2),
  ('agreement signed', 'Agreement signed', 3), ('signed agreement', 'Agreement signed', 3),
  ('payment issued', 'Payment issued', 4), ('paid', 'Payment issued', 4),
  ('recorded', 'Recorded', 5), ('recorded with county', 'Recorded', 5);

CREATE TEMP VIEW v_events_normalized AS
SELECT
  substr(d, 1, 3) || '-' || substr(d, 4, 3) || '-' || substr(d, 7, 3) AS parcel_number,
  m.stage, m.stage_order, NULLIF(trim(e.event_date), '') AS event_date
FROM (SELECT *, replace(replace(upper(trim(parcel_number)), '-', ''), ' ', '') AS d FROM bronze_milestone_events) e
LEFT JOIN stage_map m ON m.raw_stage = lower(trim(e.stage));

CREATE TABLE silver_milestones AS
SELECT parcel_number, stage, stage_order, MIN(event_date) AS event_date
FROM v_events_normalized
WHERE event_date IS NOT NULL AND stage IS NOT NULL
GROUP BY parcel_number, stage, stage_order;

CREATE TABLE silver_payments AS
SELECT
  substr(d, 1, 3) || '-' || substr(d, 4, 3) || '-' || substr(d, 7, 3) AS parcel_number,
  voucher_number, payment_date, CAST(amount AS REAL) AS amount
FROM (SELECT *, replace(replace(upper(trim(parcel_number)), '-', ''), ' ', '') AS d FROM bronze_payments);

CREATE TABLE data_quality_log AS
SELECT 'Parcel rows removed as duplicates' AS check_name,
       (SELECT COUNT(*) FROM bronze_parcels) - (SELECT COUNT(*) FROM silver_parcels) AS rows_affected
UNION ALL
SELECT 'Parcel numbers reformatted',
       (SELECT COUNT(*) FROM bronze_parcels b
         WHERE trim(b.parcel_number) <> b.parcel_number OR b.parcel_number NOT GLOB '[0-9][0-9][0-9]-[0-9][0-9][0-9]-[0-9][0-9][0-9]')
UNION ALL
SELECT 'Milestone stage names standardised',
       (SELECT COUNT(*) FROM bronze_milestone_events e JOIN stage_map m ON m.raw_stage = lower(trim(e.stage)) WHERE e.stage <> m.stage)
UNION ALL
SELECT 'Milestone events dropped for a blank date',
       (SELECT COUNT(*) FROM v_events_normalized WHERE event_date IS NULL)
UNION ALL
SELECT 'Payments with no matching parcel',
       (SELECT COUNT(*) FROM silver_payments sp LEFT JOIN silver_parcels p USING (parcel_number) WHERE p.parcel_number IS NULL);

-- ---------------------------------------------------------------- gold

CREATE TABLE gold_parcel_status AS
WITH latest AS (
  SELECT parcel_number, stage, stage_order, event_date,
         ROW_NUMBER() OVER (PARTITION BY parcel_number ORDER BY stage_order DESC) AS rn
  FROM silver_milestones
), paid AS (
  SELECT parcel_number, SUM(amount) AS amount_paid FROM silver_payments GROUP BY parcel_number
), base AS (
  SELECT
    p.project_id, p.parcel_number, p.owner_name, p.interest_type, p.acres,
    p.approved_budget, ROUND(COALESCE(pd.amount_paid, 0), 2) AS amount_paid,
    COALESCE(l.stage, 'Not started') AS current_stage,
    COALESCE(l.stage_order, 0) AS stage_order,
    l.event_date AS last_milestone_date,
    p.possession_needed_by,
    CAST(julianday(p.possession_needed_by) - julianday((SELECT snapshot_date FROM settings)) AS INTEGER) AS days_until_needed
  FROM silver_parcels p
  LEFT JOIN latest l ON l.parcel_number = p.parcel_number AND l.rn = 1
  LEFT JOIN paid pd ON pd.parcel_number = p.parcel_number
)
SELECT *,
  CASE WHEN amount_paid > 0 THEN ROUND(amount_paid - approved_budget, 2) END AS budget_variance,
  CASE WHEN amount_paid > approved_budget THEN 1 ELSE 0 END AS is_over_budget,
  CASE
    WHEN stage_order >= 3 THEN 'Rights secured'
    WHEN days_until_needed < 0 THEN 'Past need date'
    WHEN days_until_needed <= (SELECT risk_window_days FROM settings) THEN 'At risk'
    ELSE 'On track'
  END AS readiness
FROM base;

CREATE TABLE gold_project_summary AS
SELECT
  pr.project_id, pr.project_name, pr.program, pr.construction_start,
  COUNT(*) AS parcels,
  SUM(CASE WHEN g.readiness = 'Rights secured' THEN 1 ELSE 0 END) AS rights_secured,
  ROUND(100.0 * SUM(CASE WHEN g.readiness = 'Rights secured' THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_secured,
  SUM(CASE WHEN g.readiness IN ('At risk', 'Past need date') THEN 1 ELSE 0 END) AS parcels_at_risk,
  ROUND(SUM(CASE WHEN g.amount_paid > 0 THEN g.approved_budget ELSE 0 END), 2) AS budget_for_paid_parcels,
  ROUND(SUM(g.amount_paid), 2) AS amount_paid,
  ROUND(SUM(COALESCE(g.budget_variance, 0)), 2) AS net_variance,
  SUM(g.is_over_budget) AS parcels_over_budget
FROM bronze_projects pr
JOIN gold_parcel_status g ON g.project_id = pr.project_id
GROUP BY pr.project_id, pr.project_name, pr.program, pr.construction_start
ORDER BY pr.project_id;
