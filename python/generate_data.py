"""
Supplier Performance Scorecard — Synthetic Data Generator
Julia Mosina · 2026

Context (anonymised, NDA-safe): a consumer-electronics producer buying components
for set-top boxes from ~10 direct suppliers in Asia and Europe. All names, prices
and volumes are made up. The supplier "personalities" below reproduce typical
situations from real procurement work:

  - S01  strong EMS partner: stable, on time, low defects
  - S02  "cheap" cable supplier: lowest price, but late deliveries and high defects
         -> corrective action plan (CAPA) in 2024-Q3, then gradual improvement
  - S03  power supplies: good quality, price above target -> renegotiation in 2025
  - S04  chipset, single source: excellent quality, long and unstable lead time
         -> 2024 shortage period with allocation, delays spike
  - S05  second-source chipset qualified in 2025 (risk mitigation)
  - S06..S10 enclosures, plastics, metal, packaging, remote controls

Output (data/processed/):
    dim_supplier.csv, dim_part.csv, dim_date.csv,
    fact_po_lines.csv, fact_inspections.csv, fact_claims.csv
"""

import os
from datetime import date, timedelta

import numpy as np
import pandas as pd

RNG = np.random.default_rng(42)
START = date(2023, 1, 1)
END = date(2025, 12, 31)
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
os.makedirs(OUT, exist_ok=True)

# --------------------------------------------------------------------------- suppliers
SUPPLIERS = [
    # id, name, country, category, tier, base_ontime, base_infull, base_ppm, lead_days, lead_sd, price_idx, esg
    ("S01", "Supplier A (EMS)",            "China",    "PCBA / EMS",        "Strategic", 0.96, 0.98,  300, 35,  3, 1.00, 82),
    ("S02", "Supplier B (Cables)",         "China",    "Cables",            "Tactical",  0.78, 0.90, 2500, 30,  9, 0.90, 58),
    ("S03", "Supplier C (Power)",          "Taiwan",   "Power supplies",    "Strategic", 0.94, 0.97,  450, 40,  4, 1.06, 78),
    ("S04", "Supplier D (Chipset)",        "Taiwan",   "Chipsets",          "Strategic", 0.88, 0.95,  150, 84, 18, 1.00, 85),
    ("S05", "Supplier E (Chipset 2nd)",    "Taiwan",   "Chipsets",          "Strategic", 0.92, 0.97,  250, 70,  8, 1.04, 80),
    ("S06", "Supplier F (Plastics)",       "China",    "Plastic enclosures","Tactical",  0.93, 0.97,  800, 28,  4, 0.98, 70),
    ("S07", "Supplier G (Metal)",          "Poland",   "Metal parts",       "Tactical",  0.95, 0.99,  500, 21,  3, 1.03, 88),
    ("S08", "Supplier H (Packaging)",      "Estonia",  "Packaging",         "Tactical",  0.97, 0.99,  200, 14,  2, 1.00, 90),
    ("S09", "Supplier I (Remotes)",        "China",    "Remote controls",   "Tactical",  0.90, 0.96, 1200, 32,  6, 0.97, 65),
    ("S10", "Supplier J (Connectors)",     "Malaysia", "Connectors",        "Tactical",  0.94, 0.98,  400, 30,  4, 1.01, 76),
]
sup_cols = ["supplier_id", "supplier_name", "country", "category", "tier",
            "base_ontime", "base_infull", "base_ppm", "lead_days", "lead_sd", "price_idx", "esg_score"]
sup = pd.DataFrame(SUPPLIERS, columns=sup_cols)
sup["region"] = sup["country"].map({"China": "Asia", "Taiwan": "Asia", "Malaysia": "Asia",
                                    "Poland": "Europe", "Estonia": "Europe"})
sup["last_audit_date"] = [date(2025, m, 15) for m in [3, 9, 4, 2, 6, 5, 8, 7, 10, 1]]

# --------------------------------------------------------------------------- parts
PARTS = [
    # part, description, supplier, category, target_price_eur, monthly_qty_base
    ("P001", "Main board PCBA, HD model",      "S01", "PCBA / EMS",         9.80, 60000),
    ("P002", "Main board PCBA, 4K model",      "S01", "PCBA / EMS",        14.50, 25000),
    ("P003", "HDMI cable 1.5 m",               "S02", "Cables",             0.62, 80000),
    ("P004", "AV cable",                       "S02", "Cables",             0.38, 30000),
    ("P005", "Power adapter 12V 1A",           "S03", "Power supplies",     1.45, 60000),
    ("P006", "Power adapter 12V 2A",           "S03", "Power supplies",     1.95, 25000),
    ("P007", "SoC chipset HD",                 "S04", "Chipsets",           3.10, 60000),
    ("P008", "SoC chipset 4K",                 "S04", "Chipsets",           5.40, 25000),
    ("P009", "SoC chipset HD (second source)", "S05", "Chipsets",           3.20,     0),
    ("P010", "Plastic enclosure HD",           "S06", "Plastic enclosures", 0.85, 60000),
    ("P011", "Plastic enclosure 4K",           "S06", "Plastic enclosures", 1.10, 25000),
    ("P012", "Metal heatsink",                 "S07", "Metal parts",        0.42, 25000),
    ("P013", "Metal bracket",                  "S07", "Metal parts",        0.18, 85000),
    ("P014", "Retail box + insert",            "S08", "Packaging",          0.55, 85000),
    ("P015", "Remote control IR",              "S09", "Remote controls",    0.95, 85000),
    ("P016", "Tuner connector",                 "S10", "Connectors",         0.21, 85000),
    ("P017", "USB connector",                  "S10", "Connectors",         0.09, 85000),
]
part = pd.DataFrame(PARTS, columns=["part_id", "part_description", "supplier_id", "category",
                                    "target_price_eur", "monthly_qty_base"])
# single source = only one approved supplier for the part family
part["approved_sources"] = np.where(part["category"] == "Chipsets", 1, 2)
part.loc[part["part_id"].isin(["P007"]), "approved_sources"] = 1
part["critical_part"] = part["category"].isin(["Chipsets", "PCBA / EMS", "Power supplies"])

# --------------------------------------------------------------------------- time effects
def quarter(d):
    return (d.year, (d.month - 1) // 3 + 1)

def seasonality(d):
    # demand peaks before Q4 retail season
    return {1: 0.85, 2: 0.85, 3: 0.95, 4: 0.95, 5: 1.0, 6: 1.0,
            7: 1.05, 8: 1.15, 9: 1.2, 10: 1.15, 11: 1.0, 12: 0.85}[d.month]

def supplier_effects(sid, d):
    """Return multipliers: (ontime_delta, ppm_mult, price_mult, lead_extra, lead_sd_mult)."""
    on, ppm, price, lead, sd = 0.0, 1.0, 1.0, 0, 1.0
    if sid == "S02":                       # CAPA from 2024-Q3, improving
        if d >= date(2024, 7, 1):
            months = (d.year - 2024) * 12 + d.month - 7
            on += min(0.02 * months, 0.18)
            ppm *= max(1 - 0.06 * months, 0.25)
    if sid == "S04":                       # chipset shortage 2024-03 .. 2024-10
        if date(2024, 3, 1) <= d <= date(2024, 10, 31):
            on -= 0.40; lead += 35; sd *= 2.5
    if sid == "S03":                       # renegotiation 2025-02
        if d >= date(2025, 2, 1):
            price *= 0.95
    if sid == "S06" and d.year == 2025:    # mould wear -> quality dip
        ppm *= 1.6
    return on, ppm, price, lead, sd

def chipset_split(d):
    """Share of HD chipset volume moved to second source after qualification."""
    if d < date(2025, 1, 1):
        return 0.0
    return 0.30

# --------------------------------------------------------------------------- PO lines
rows, insp, claims = [], [], []
po_counter = 10000
d = START
weeks = []
while d <= END:
    weeks.append(d)
    d += timedelta(days=7)

for wk in weeks:
    for _, p in part.iterrows():
        base_qty = p.monthly_qty_base
        sid = p.supplier_id
        # second source volume
        if p.part_id == "P009":
            base_qty = part.loc[part.part_id == "P007", "monthly_qty_base"].iloc[0] * chipset_split(wk)
            if base_qty == 0:
                continue
        if p.part_id == "P007":
            base_qty = base_qty * (1 - chipset_split(wk))
        # weekly order with some lumpiness (not every part every week)
        if RNG.random() < 0.25:
            continue
        s = sup.set_index("supplier_id").loc[sid]
        on_d, ppm_m, price_m, lead_x, sd_m = supplier_effects(sid, wk)
        qty = int(max(1000, RNG.normal(base_qty / 4.33 * seasonality(wk) * 2.1, base_qty * 0.05)))
        qty = int(round(qty, -2))
        price = p.target_price_eur * s.price_idx * price_m * RNG.normal(1, 0.015)
        lead = max(7, int(RNG.normal(s.lead_days + lead_x, s.lead_sd * sd_m)))
        requested = wk + timedelta(days=int(s.lead_days))
        confirmed = requested + timedelta(days=int(max(0, RNG.normal(0, 2))))
        p_ontime = np.clip(s.base_ontime + on_d, 0.4, 0.995)
        if RNG.random() < p_ontime:
            delivered = requested + timedelta(days=int(RNG.integers(-3, 1)))
        else:
            delay = int(abs(RNG.normal(10 + lead_x * 0.6, 6 * sd_m)))
            delivered = requested + timedelta(days=max(1, delay))
        infull = RNG.random() < s.base_infull + (on_d * 0.3)
        qty_del = qty if infull else int(round(qty * RNG.uniform(0.80, 0.97), -2))
        po_counter += 1
        po_id = f"PO{po_counter}"
        rows.append({
            "po_line_id": po_id, "part_id": p.part_id, "supplier_id": sid,
            "order_date": wk, "requested_date": requested, "confirmed_date": confirmed,
            "delivered_date": delivered, "lead_time_days": (delivered - wk).days,
            "qty_ordered": qty, "qty_delivered": qty_del,
            "unit_price_eur": round(price, 4), "target_price_eur": p.target_price_eur,
        })
        # incoming inspection (sample based)
        ppm = s.base_ppm * ppm_m * RNG.lognormal(0, 0.35)
        sample = min(qty_del, 800)
        defects = RNG.binomial(sample, min(ppm / 1e6, 0.2))
        dtype = RNG.choice(["Cosmetic", "Functional", "Marking / packaging", "Dimensional"],
                           p=[0.35, 0.30, 0.20, 0.15])
        insp.append({"inspection_id": f"IN{po_counter}", "po_line_id": po_id, "supplier_id": sid,
                     "part_id": p.part_id, "inspection_date": delivered,
                     "qty_inspected": sample, "qty_defective": int(defects),
                     "defect_type": dtype if defects else "None"})
        # claim if lot defect rate above contract level (0.3%)
        if sample and defects / sample > 0.003:
            # defective share + sorting/rework cost for the whole lot (2% of lot value)
            amount = round(qty_del * price * (defects / sample + 0.02), 2)
            claims.append({"claim_id": f"CL{po_counter}", "po_line_id": po_id, "supplier_id": sid,
                           "claim_date": delivered + timedelta(days=5),
                           "claim_amount_eur": amount,
                           "status": RNG.choice(["Compensated", "Compensated", "Compensated", "Open"])
                           if delivered < date(2025, 10, 1) else "Open",
                           "defect_type": dtype})

po = pd.DataFrame(rows)
ins = pd.DataFrame(insp)
clm = pd.DataFrame(claims)
clm["recovered_eur"] = np.where(clm["status"] == "Compensated", clm["claim_amount_eur"], 0.0)

# --------------------------------------------------------------------------- date dimension
dates = pd.DataFrame({"date": pd.date_range(START, END + timedelta(days=120), freq="D")})
dates["year"] = dates.date.dt.year
dates["quarter"] = "Q" + dates.date.dt.quarter.astype(str)
dates["year_quarter"] = dates.year.astype(str) + "-" + dates.quarter
dates["month_num"] = dates.date.dt.month
dates["month"] = dates.date.dt.strftime("%b")
dates["year_month"] = dates.date.dt.strftime("%Y-%m")

# --------------------------------------------------------------------------- save
sup_out = sup[["supplier_id", "supplier_name", "country", "region", "category", "tier",
               "esg_score", "last_audit_date"]]
part_out = part[["part_id", "part_description", "supplier_id", "category", "target_price_eur",
                 "approved_sources", "critical_part"]]
for name, df in [("dim_supplier", sup_out), ("dim_part", part_out), ("dim_date", dates),
                 ("fact_po_lines", po), ("fact_inspections", ins), ("fact_claims", clm)]:
    df.to_csv(os.path.join(OUT, f"{name}.csv"), index=False)
    print(f"{name:18s} {len(df):6d} rows")
