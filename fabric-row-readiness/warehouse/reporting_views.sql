-- T-SQL for the ROW_Lakehouse SQL analytics endpoint (or a Fabric Warehouse that references it).
-- These views answer the questions project managers ask in the weekly ROW meeting.

-- 1. Which parcels could hold up construction, and who needs to act?
CREATE OR ALTER VIEW dbo.vw_parcels_needing_action AS
SELECT
    s.project_id,
    p.project_name,
    s.parcel_number,
    s.owner_name,
    s.interest_type,
    s.current_stage,
    s.last_milestone_date,
    s.possession_needed_by,
    s.days_until_needed,
    s.readiness,
    CASE s.current_stage
        WHEN 'Not started'     THEN 'ROW agent: make first owner contact'
        WHEN 'Owner contact'   THEN 'ROW agent: deliver the offer package'
        WHEN 'Offer delivered' THEN 'ROW agent: negotiate or escalate to condemnation review'
    END AS next_action
FROM dbo.gold_parcel_status AS s
JOIN dbo.gold_project_summary AS p ON p.project_id = s.project_id
WHERE s.readiness IN ('At risk', 'Past need date');
GO

-- 2. Where has spend exceeded the approved parcel budget?
CREATE OR ALTER VIEW dbo.vw_budget_overruns AS
SELECT
    s.project_id,
    s.parcel_number,
    s.interest_type,
    s.approved_budget,
    s.amount_paid,
    s.budget_variance,
    CAST(100.0 * s.budget_variance / NULLIF(s.approved_budget, 0) AS decimal(6, 1)) AS pct_over
FROM dbo.gold_parcel_status AS s
WHERE s.is_over_budget = 1;
GO

-- 3. Weekly status by project, with stage counts pivoted for the report table.
CREATE OR ALTER VIEW dbo.vw_project_stage_counts AS
SELECT
    project_id,
    SUM(CASE WHEN current_stage = 'Not started'      THEN 1 ELSE 0 END) AS not_started,
    SUM(CASE WHEN current_stage = 'Owner contact'    THEN 1 ELSE 0 END) AS owner_contact,
    SUM(CASE WHEN current_stage = 'Offer delivered'  THEN 1 ELSE 0 END) AS offer_delivered,
    SUM(CASE WHEN current_stage = 'Agreement signed' THEN 1 ELSE 0 END) AS agreement_signed,
    SUM(CASE WHEN current_stage = 'Payment issued'   THEN 1 ELSE 0 END) AS payment_issued,
    SUM(CASE WHEN current_stage = 'Recorded'         THEN 1 ELSE 0 END) AS recorded
FROM dbo.gold_parcel_status
GROUP BY project_id;
GO
