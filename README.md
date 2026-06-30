# Business Process Analysis & System Integration

**Analysis of large datasets with Python, SQL and Power BI to evaluate process efficiency
and data quality — including requirements documentation and structured reporting.**

A simulated **system-integration** scenario: orders are created in a **CRM** and fulfilled
in an **ERP**. The two systems should be perfectly integrated — but real integrations have
gaps and mismatches. This project measures exactly that across ~20,000 orders.

---

## The three questions it answers

| Question | Technique | SQL pattern |
|----------|-----------|-------------|
| **Did every order flow between systems?** (integration completeness) | reconcile two sources | `LEFT JOIN ... WHERE x IS NULL` |
| **Do the matched records agree?** (data quality) | field-by-field comparison | `INNER JOIN` + `WHERE a <> b` |
| **How efficient is the process?** (SLA / lead time) | duration + breach analysis | date math + `CASE WHEN` + `GROUP BY` |

## What it produces
- `reports/process_analysis_report.xlsx` — structured multi-sheet report
- `reports/findings.md` — plain-language executive summary with recommendations
- `docs/requirements.md` — a **BA-style requirements document** (the artifact you hand to IT)

---

## How to run

```bash
pip install -r requirements.txt

python data/generate_data.py     # 1. create CRM + ERP source CSVs
python analyze.py                # 2. reconcile, check quality, measure efficiency
```

`analyze.py` also writes `data/powerbi_orders.csv` — a single clean, pre-flagged table
(integration status, mismatches, lead time, SLA breach) ready for BI tools. Build the
**Power BI** dashboard from it using [`powerbi/POWERBI_GUIDE.md`](powerbi/POWERBI_GUIDE.md)
(includes Mac/Power BI Service note + ready-to-paste DAX measures).

---

## How to talk about this project (interview)

> "This project is about system integration and data quality between two systems — a CRM
> where orders are created and an ERP where they're fulfilled. Using SQL I reconciled the
> two sources with a LEFT JOIN to find orders that never made it across, used inner joins to
> compare shared fields and find mismatches, and measured fulfilment lead times and SLA
> breaches. Then I documented the requirements for a monitoring solution and produced a
> structured report with recommendations. It's essentially the bridge role between business
> process and IT — finding where a process and its data break, and specifying the fix."

**This is the project closest to the DO & CO job description:** ERP context, SQL error
diagnosis, system integration, process analysis, requirements documentation, and clear
communication to an IT team — all in one.
