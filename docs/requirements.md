# Requirements Documentation — Order Integration & Process Monitoring

*A business-analyst style requirements document for the analysis in this project.
This is the kind of artifact handed to an IT/development team.*

## 1. Background
Orders are created in the **CRM** and fulfilled in the **ERP**. The two systems are
integrated via an interface, but the business has reported missing orders, mismatched
values, and slow fulfilment. The goal is to measure these problems and define what a
monitoring solution must do.

## 2. Stakeholders
| Role | Interest |
|------|----------|
| Operations / Fulfilment | Wants orders fulfilled within SLA |
| Finance | Wants CRM and ERP amounts to agree |
| IT / Integration team | Needs precise, testable requirements to fix the interface |

## 3. Functional requirements
| ID | Requirement | Acceptance criteria |
|----|-------------|---------------------|
| FR-1 | Detect CRM orders missing from the ERP | A daily list of `order_ref`s present in CRM but absent in ERP |
| FR-2 | Detect amount mismatches between systems | Flag any matched order where `|amount_crm − amount_erp| > 0.01` |
| FR-3 | Detect country/master-data mismatches | Flag any matched order where `country_crm ≠ country_erp` |
| FR-4 | Measure fulfilment lead time | Report avg days from `created_at` → `fulfilled_at` by priority |
| FR-5 | Measure SLA compliance | Breach if Critical>2d, Express>4d, Standard>7d |
| FR-6 | Surface open orders | Count + list of orders created but never fulfilled |

## 4. Non-functional requirements
- **Data quality:** integration rate must be reported to 2 decimal places.
- **Performance:** must process the full daily order volume (tens of thousands of rows).
- **Repeatability:** the report must be re-runnable without manual editing.

## 5. Data sources
| System | Entity | Key | Fields used |
|--------|--------|-----|-------------|
| CRM | `crm_orders` | `order_ref` | customer, channel, country, priority, amount, created_at |
| ERP | `erp_fulfilment` | `order_ref` | amount_erp, country_erp, fulfilled_at |

## 6. Out of scope
- Fixing the integration interface itself (handled by the IT team).
- Real-time monitoring (initial version is a daily batch report).

## 7. Deliverables
- SQL reconciliation + quality + efficiency queries (`sql/data_quality.sql`)
- Automated structured report (`reports/process_analysis_report.xlsx`, `reports/findings.md`)
- Power BI monitoring dashboard (see README)
