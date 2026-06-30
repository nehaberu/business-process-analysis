# Building the Power BI dashboard

A `.pbix` file can't be generated from code, so this guide lets you build the dashboard
yourself in ~20 minutes. The analysis pipeline already produces a single clean, flagged
table — `data/powerbi_orders.csv` — so Power BI only has to *visualise* it.

> No Windows? Power BI Desktop is Windows-only, but **Power BI Service**
> (https://app.powerbi.com, in a browser) works on Mac. The free sign-up needs a
> **work/school email** (a university email usually works) — a personal Gmail is rejected.

## 1. Load the data
1. *Home → Get Data → Text/CSV* → load `data/powerbi_orders.csv`.
2. In *Power Query*, check the types: `created_at`/`fulfilled_at` = **Date**,
   `amount`/`amount_erp`/`lead_days` = **Decimal/Whole number**,
   `in_erp`/`amount_mismatch`/`country_mismatch`/`sla_breach` = **True/False**. *Close & Apply.*

## 2. DAX measures (Modeling → New Measure)
Because the table is already flat and flagged, the measures are simple counts:
```DAX
Total Orders      = COUNTROWS ( powerbi_orders )

Missing in ERP    = CALCULATE ( COUNTROWS ( powerbi_orders ), powerbi_orders[status] = "Missing in ERP" )

Integration Rate %= DIVIDE (
                        CALCULATE ( COUNTROWS ( powerbi_orders ), powerbi_orders[in_erp] = TRUE() ),
                        [Total Orders] )

Open Orders       = CALCULATE ( COUNTROWS ( powerbi_orders ), powerbi_orders[status] = "Open" )

Amount Mismatches = CALCULATE ( COUNTROWS ( powerbi_orders ), powerbi_orders[amount_mismatch] = TRUE() )

Country Mismatches= CALCULATE ( COUNTROWS ( powerbi_orders ), powerbi_orders[country_mismatch] = TRUE() )

Avg Lead Days     = AVERAGE ( powerbi_orders[lead_days] )

SLA Breach %      = DIVIDE (
                        CALCULATE ( COUNTROWS ( powerbi_orders ), powerbi_orders[sla_breach] = TRUE() ),
                        CALCULATE ( COUNTROWS ( powerbi_orders ), NOT ( ISBLANK ( powerbi_orders[lead_days] ) ) ) )
```

## 3. Visuals to add
| Visual | What it shows | Fields |
|--------|---------------|--------|
| **Cards** | headline KPIs | `Integration Rate %`, `Missing in ERP`, `Open Orders`, `SLA Breach %` |
| **Donut** | order health | Legend: `status`, Values: `Total Orders` |
| **Bar chart** | where SLAs break | Axis: `priority`, Values: `SLA Breach %` |
| **Bar chart** | data quality issues | Values: `Amount Mismatches`, `Country Mismatches` |
| **Table** | the problem orders | `order_ref`, `country`, `country_erp`, `amount`, `amount_erp`, `status` (filter to status ≠ Fulfilled) |
| **Slicers** | let users filter | `country`, `priority`, `status` |

## 4. Save as `process_dashboard.pbix` here, and export a PDF/PNG to `../reports/` for your portfolio.

---
**Talking point:** *"I prepared a clean, pre-flagged analytical dataset in Python, then
built a Power BI dashboard on top with measures for integration rate, SLA breach rate and
data-quality issues, plus slicers so a business user can filter by country, priority or
order status."*
