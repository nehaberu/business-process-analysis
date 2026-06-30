"""
Business Process Analysis & System Integration : analysis pipeline.

Loads the two source systems (CRM + ERP) into SQLite, then evaluates:
  - integration completeness (LEFT JOIN -> missing orders),
  - data quality (INNER JOIN -> mismatched fields),
  - process efficiency (lead time + SLA breaches).

Produces a STRUCTURED REPORT:
  - reports/process_analysis_report.xlsx  (multi-sheet, for stakeholders)
  - reports/findings.md                   (executive summary, plain language)

Run:  python analyze.py   (after data/generate_data.py)
"""

import sqlite3
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent


def main():
    crm = pd.read_csv(HERE / "data" / "crm_orders.csv", parse_dates=["created_at"])
    erp = pd.read_csv(HERE / "data" / "erp_fulfilment.csv", parse_dates=["fulfilled_at"])

    con = sqlite3.connect(":memory:")
    crm.to_sql("crm", con, index=False)
    erp.to_sql("erp", con, index=False)
    Q = lambda s: pd.read_sql_query(s, con)

    integration_rate = Q("""
        SELECT COUNT(*) AS crm_orders,
               SUM(CASE WHEN erp.order_ref IS NOT NULL THEN 1 ELSE 0 END) AS matched_in_erp,
               ROUND(100.0*SUM(CASE WHEN erp.order_ref IS NOT NULL THEN 1 ELSE 0 END)/COUNT(*),2) AS integration_rate_pct
        FROM crm LEFT JOIN erp ON crm.order_ref = erp.order_ref;""")

    missing = Q("""
        SELECT crm.order_ref, crm.country, crm.amount, crm.created_at
        FROM crm LEFT JOIN erp ON crm.order_ref = erp.order_ref
        WHERE erp.order_ref IS NULL;""")

    amount_mismatch = Q("""
        SELECT crm.order_ref, crm.amount AS amount_crm, erp.amount_erp,
               ROUND(erp.amount_erp-crm.amount,2) AS diff
        FROM crm JOIN erp ON crm.order_ref = erp.order_ref
        WHERE ABS(erp.amount_erp-crm.amount) > 0.01
        ORDER BY ABS(erp.amount_erp-crm.amount) DESC;""")

    country_mismatch = Q("""
        SELECT crm.order_ref, crm.country AS country_crm, erp.country_erp
        FROM crm JOIN erp ON crm.order_ref = erp.order_ref
        WHERE crm.country <> erp.country_erp;""")

    efficiency = Q("""
        SELECT crm.priority, COUNT(*) AS fulfilled_orders,
               ROUND(AVG(julianday(erp.fulfilled_at)-julianday(crm.created_at)),2) AS avg_lead_days,
               ROUND(100.0*SUM(CASE
                   WHEN crm.priority='Critical' AND julianday(erp.fulfilled_at)-julianday(crm.created_at)>2 THEN 1
                   WHEN crm.priority='Express'  AND julianday(erp.fulfilled_at)-julianday(crm.created_at)>4 THEN 1
                   WHEN crm.priority='Standard' AND julianday(erp.fulfilled_at)-julianday(crm.created_at)>7 THEN 1
                   ELSE 0 END)/COUNT(*),2) AS sla_breach_pct
        FROM crm JOIN erp ON crm.order_ref = erp.order_ref
        WHERE erp.fulfilled_at IS NOT NULL
        GROUP BY crm.priority;""")

    open_orders = int(Q("""
        SELECT COUNT(*) AS n FROM crm JOIN erp ON crm.order_ref = erp.order_ref
        WHERE erp.fulfilled_at IS NULL;""").loc[0, "n"])

    rate = integration_rate.loc[0, "integration_rate_pct"]
    print(f"Integration rate : {rate}%  ({len(missing)} CRM orders missing from ERP)")
    print(f"Data quality     : {len(amount_mismatch)} amount mismatches, "
          f"{len(country_mismatch)} country mismatches")
    print(f"Process          : {open_orders} open (unfulfilled) orders")

    # ---- structured Excel report ----
    xlsx = HERE / "reports" / "process_analysis_report.xlsx"
    with pd.ExcelWriter(xlsx, engine="openpyxl") as xl:
        integration_rate.to_excel(xl, sheet_name="IntegrationRate", index=False)
        missing.to_excel(xl, sheet_name="MissingInERP", index=False)
        amount_mismatch.to_excel(xl, sheet_name="AmountMismatch", index=False)
        country_mismatch.to_excel(xl, sheet_name="CountryMismatch", index=False)
        efficiency.to_excel(xl, sheet_name="ProcessEfficiency", index=False)
    print(f"Wrote {xlsx}")

    # ---- plain-language findings (structured report) ----
    md = HERE / "reports" / "findings.md"
    md.write_text(f"""# Process Analysis — Key Findings

## 1. System integration
- **Integration rate: {rate}%** — {len(missing):,} of {int(integration_rate.loc[0,'crm_orders']):,}
  CRM orders never reached the ERP. These are revenue at risk and must be reconciled.

## 2. Data quality (matched orders)
- **{len(amount_mismatch):,} amount mismatches** between CRM and ERP (sync/rounding issue).
- **{len(country_mismatch):,} country-code mismatches** (mapping error in the interface).

## 3. Process efficiency
- **{open_orders:,} orders are still open** (created but never fulfilled).
- Average lead time and SLA-breach rate by priority:

{efficiency.to_markdown(index=False)}

## Recommendations
1. Add a daily reconciliation check that flags CRM orders missing from the ERP.
2. Fix the country mapping in the integration layer; add a validation rule on amount.
3. Alert on Critical/Express orders approaching their SLA, and review open orders weekly.
""")
    print(f"Wrote {md}")

    # ---- enriched FLAT table for Power BI (one clean row per CRM order) ----
    # Pre-joining + flagging in Python means Power BI just loads one tidy table.
    m = crm.merge(erp, on="order_ref", how="left", indicator=True)
    m["in_erp"] = m["_merge"] == "both"
    m["lead_days"] = (m["fulfilled_at"] - m["created_at"]).dt.days
    m["amount_mismatch"] = m["in_erp"] & (m["amount_erp"] - m["amount"]).abs().gt(0.01)
    m["country_mismatch"] = m["in_erp"] & (m["country"] != m["country_erp"])
    sla = {"Critical": 2, "Express": 4, "Standard": 7}
    m["sla_target"] = m["priority"].map(sla)
    m["sla_breach"] = m["lead_days"].notna() & (m["lead_days"] > m["sla_target"])
    m["status"] = m.apply(
        lambda r: "Missing in ERP" if not r["in_erp"]
        else ("Open" if pd.isna(r["fulfilled_at"]) else "Fulfilled"), axis=1)

    pbi_cols = ["order_ref", "customer", "channel", "country", "priority", "amount",
                "country_erp", "amount_erp", "created_at", "fulfilled_at",
                "in_erp", "lead_days", "amount_mismatch", "country_mismatch",
                "sla_target", "sla_breach", "status"]
    m[pbi_cols].to_csv(HERE / "data" / "powerbi_orders.csv", index=False)
    print(f"Wrote data/powerbi_orders.csv (Power BI source, {len(m):,} rows)")

    con.close()


if __name__ == "__main__":
    main()
