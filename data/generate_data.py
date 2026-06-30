"""
Generate a TWO-SYSTEM dataset to simulate a system-integration scenario.

Business story: orders are created in a CRM system and then fulfilled in an ERP system.
The two systems are supposed to be integrated (every CRM order should appear in the ERP),
but in reality integrations have gaps and mismatches. This project evaluates:
  - integration completeness (orders that didn't flow through),
  - data quality (fields that disagree between systems),
  - process efficiency (how long fulfilment takes, SLA breaches).

Run:  python data/generate_data.py
Outputs: data/crm_orders.csv , data/erp_fulfilment.csv
"""

import numpy as np
import pandas as pd

RNG = np.random.default_rng(2024)
N = 20000                                   # "large dataset"

channels  = ["Web", "Phone", "Partner", "Field Sales"]
countries = ["DE", "AT", "CH", "FR", "IT", "NL"]
priorities = ["Standard", "Express", "Critical"]

# ---------------- CRM side: where orders are created ----------------
order_ref = [f"SO-{500000 + i}" for i in range(N)]
created = pd.Timestamp("2025-01-01") + pd.to_timedelta(RNG.integers(0, 320, N), unit="D")

crm = pd.DataFrame({
    "order_ref":   order_ref,
    "customer":    [f"CUST-{RNG.integers(2000, 2800)}" for _ in range(N)],
    "channel":     RNG.choice(channels, N),
    "country":     RNG.choice(countries, N),
    "priority":    RNG.choice(priorities, N, p=[0.7, 0.25, 0.05]),
    "amount":      np.round(RNG.uniform(50, 5000, N), 2),
    "created_at":  created.normalize(),
})

# ---------------- ERP side: where orders are fulfilled --------------
# Start from CRM, then break the integration in realistic ways.
erp = crm[["order_ref", "amount", "country", "created_at"]].copy()

# 1) Integration GAP: 4% of CRM orders never reached the ERP -> drop them.
gap_idx = RNG.choice(N, size=int(0.04 * N), replace=False)
erp = erp.drop(index=gap_idx).reset_index(drop=True)

# 2) MISMATCH: amount differs between systems on ~3% (rounding/sync bug).
mism_idx = RNG.choice(len(erp), size=int(0.03 * len(erp)), replace=False)
erp.loc[mism_idx, "amount"] = (erp.loc[mism_idx, "amount"] * RNG.uniform(0.9, 1.1, len(mism_idx))).round(2)

# 3) MISMATCH: country code differs on ~1.5% (mapping error).
cmis_idx = RNG.choice(len(erp), size=int(0.015 * len(erp)), replace=False)
erp.loc[cmis_idx, "country"] = RNG.choice(countries, len(cmis_idx))

# 4) Fulfilment timestamp = created + lead time (process duration).
lead = RNG.gamma(shape=2.0, scale=2.0, size=len(erp))          # ~4 days avg
erp["fulfilled_at"] = (erp["created_at"] + pd.to_timedelta(lead, unit="D")).dt.normalize()

# 5) Some never got fulfilled (still open) -> blank fulfilled_at on ~5%.
open_idx = RNG.choice(len(erp), size=int(0.05 * len(erp)), replace=False)
erp.loc[open_idx, "fulfilled_at"] = pd.NaT

erp = erp.rename(columns={"amount": "amount_erp", "country": "country_erp"})
erp = erp[["order_ref", "amount_erp", "country_erp", "fulfilled_at"]]

crm.to_csv("data/crm_orders.csv", index=False)
erp.to_csv("data/erp_fulfilment.csv", index=False)
print(f"CRM orders : {len(crm)}  -> data/crm_orders.csv")
print(f"ERP records: {len(erp)}  -> data/erp_fulfilment.csv")
print(f"  integration gap: {N - len(erp)} CRM orders missing from ERP")
