-- =============================================================================
-- Business Process Analysis & System Integration
-- SQL: integration reconciliation + data quality + process efficiency
-- Dialect: SQLite. Tables `crm` and `erp` are loaded from the two CSVs by analyze.py.
-- =============================================================================

-- -----------------------------------------------------------------------------
-- PART A — INTEGRATION COMPLETENESS  (did every CRM order reach the ERP?)
-- A LEFT JOIN keeps ALL CRM rows; rows with no ERP match have erp.order_ref = NULL.
-- -----------------------------------------------------------------------------

-- A1. CRM orders missing from ERP (integration gaps).
SELECT crm.order_ref, crm.country, crm.amount, crm.created_at
FROM   crm
LEFT   JOIN erp ON crm.order_ref = erp.order_ref
WHERE  erp.order_ref IS NULL;

-- A2. Integration rate (% of CRM orders that successfully reached the ERP).
SELECT
    COUNT(*)                                              AS crm_orders,
    SUM(CASE WHEN erp.order_ref IS NOT NULL THEN 1 ELSE 0 END) AS matched_in_erp,
    ROUND(100.0 * SUM(CASE WHEN erp.order_ref IS NOT NULL THEN 1 ELSE 0 END) / COUNT(*), 2)
                                                          AS integration_rate_pct
FROM crm
LEFT JOIN erp ON crm.order_ref = erp.order_ref;


-- -----------------------------------------------------------------------------
-- PART B — DATA QUALITY  (do the matched records AGREE across systems?)
-- INNER JOIN -> only orders present in both, then compare the shared fields.
-- -----------------------------------------------------------------------------

-- B1. Amount mismatches between CRM and ERP (allow 1 cent for rounding).
SELECT crm.order_ref, crm.amount AS amount_crm, erp.amount_erp,
       ROUND(erp.amount_erp - crm.amount, 2) AS diff
FROM   crm
JOIN   erp ON crm.order_ref = erp.order_ref
WHERE  ABS(erp.amount_erp - crm.amount) > 0.01
ORDER  BY ABS(erp.amount_erp - crm.amount) DESC;

-- B2. Country mismatches (mapping errors between systems).
SELECT crm.order_ref, crm.country AS country_crm, erp.country_erp
FROM   crm
JOIN   erp ON crm.order_ref = erp.order_ref
WHERE  crm.country <> erp.country_erp;


-- -----------------------------------------------------------------------------
-- PART C — PROCESS EFFICIENCY  (how well does the fulfilment process run?)
-- -----------------------------------------------------------------------------

-- C1. Average fulfilment lead time (days) by priority + SLA breach rate.
--     SLA targets: Critical<=2, Express<=4, Standard<=7 days.
SELECT
    crm.priority,
    COUNT(*) AS fulfilled_orders,
    ROUND(AVG(julianday(erp.fulfilled_at) - julianday(crm.created_at)), 2) AS avg_lead_days,
    ROUND(100.0 * SUM(CASE
        WHEN crm.priority='Critical' AND julianday(erp.fulfilled_at)-julianday(crm.created_at) > 2 THEN 1
        WHEN crm.priority='Express'  AND julianday(erp.fulfilled_at)-julianday(crm.created_at) > 4 THEN 1
        WHEN crm.priority='Standard' AND julianday(erp.fulfilled_at)-julianday(crm.created_at) > 7 THEN 1
        ELSE 0 END) / COUNT(*), 2) AS sla_breach_pct
FROM crm
JOIN erp ON crm.order_ref = erp.order_ref
WHERE erp.fulfilled_at IS NOT NULL
GROUP BY crm.priority;

-- C2. Open (never fulfilled) orders still sitting in the process.
SELECT COUNT(*) AS open_orders
FROM   crm
JOIN   erp ON crm.order_ref = erp.order_ref
WHERE  erp.fulfilled_at IS NULL;
