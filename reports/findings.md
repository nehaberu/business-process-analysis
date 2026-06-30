# Process Analysis — Key Findings

## 1. System integration
- **Integration rate: 96.0%** — 800 of 20,000
  CRM orders never reached the ERP. These are revenue at risk and must be reconciled.

## 2. Data quality (matched orders)
- **576 amount mismatches** between CRM and ERP (sync/rounding issue).
- **238 country-code mismatches** (mapping error in the interface).

## 3. Process efficiency
- **960 orders are still open** (created but never fulfilled).
- Average lead time and SLA-breach rate by priority:

| priority   |   fulfilled_orders |   avg_lead_days |   sla_breach_pct |
|:-----------|-------------------:|----------------:|-----------------:|
| Critical   |                866 |            3.43 |            56.81 |
| Express    |               4506 |            3.56 |            29.65 |
| Standard   |              12868 |            3.53 |             9.84 |

## Recommendations
1. Add a daily reconciliation check that flags CRM orders missing from the ERP.
2. Fix the country mapping in the integration layer; add a validation rule on amount.
3. Alert on Critical/Express orders approaching their SLA, and review open orders weekly.
