# Supplier Performance Scorecard — Power BI

A supplier KPI scorecard for a consumer-electronics producer buying components from 10 direct suppliers in Asia and Europe. It combines delivery, quality, cost, lead-time stability and supply risk into one weighted score, so a buyer can see at a glance which suppliers to grow, watch or act on.

> **Data note.** All data is synthetic (NDA-safe). The supplier situations are modelled on real procurement work: a low-price supplier with quality problems brought back on track by a corrective action plan, and a chipset shortage that led to qualifying a second source.

![Executive scorecard](assets/p1-scorecard.png)

## Business questions
- Which suppliers deliver on time and in full, and which put production at risk?
- Is the cheapest supplier really the best value once defects and delays are counted?
- How much spend depends on a single source, and where is the supply risk?
- Are claims for defective goods actually recovered?

## Dashboard pages
| Page | What it answers |
|---|---|
| **1. Executive Scorecard** | KPI cards and a ranked table of all suppliers: score 0–100, status (Keep & grow / Watch / Act now), OTIF, defects, price vs target, lead-time variability, share of spend |
| **2. Trends** | OTIF and defect PPM by quarter, with the two supplier stories highlighted against a 95% OTIF target |
| **3. Supplier Detail** | Drill-through from page 1: supplier profile, score breakdown by component, monthly OTIF and defects, top parts and quality claims |
| **4. Risk & Cost** | "Cheapest ≠ best value" scatter (price vs defects, bubble = spend), single-source spend by category, claims and recovery by supplier |

![Trends](assets/p2-trends.png)

![Supplier detail — drill-through](assets/p3-supplier-detail.png)

![Risk and cost](assets/p4-risk-cost.png)

## KPIs
| Area | KPI | Target |
|---|---|---|
| Delivery | OTIF %, on-time %, in-full %, average delay | OTIF ≥ 95% |
| Quality | Defect PPM, claims, recovery rate | ≤ 500 ppm |
| Cost | Price vs target %, spend, spend share | ≤ 0% |
| Stability | Lead time, lead-time variability | ≤ 10% |
| Risk & ESG | Single-source share, critical-part spend, ESG score | — |
| **Score** | **Weighted 0–100**: Delivery 30 · Quality 30 · Cost 20 · Stability 10 · Risk & ESG 10 | ≥ 85 keep & grow, 70–84 watch, < 70 act now |

## Key insights (from the synthetic data)
- **Cheapest is not best value.** Supplier B (cables) is ~10% below target price but has the highest defect rate (~2,000 ppm over the period) and OTIF 78% — score 53, "Act now". After a corrective action plan agreed in Q3-2024, OTIF rose to ~90–95% in 2025 and defects fell from ~2,500 to ~650 ppm by Q4-2025.
- **Single source = supply risk.** Supplier D (chipset) has excellent quality, but during the 2024 shortage OTIF dropped to ~55% and lead time grew by ~15 days. Chipsets are the only single-source category (≈18% of spend), so a second source (Supplier E) was qualified in 2025.
- **Renegotiation.** Supplier C (power supplies) was ~6% above target price; renegotiation in 2025 brought it down to ~1–2% above target.
- **Claims.** 92 claims for €43k; 73% of the value recovered, 30 still open — most of them from Suppliers B and F.

## Data model
Star schema: `fact_po_lines` (PO lines, 2023–2025), `fact_inspections` (incoming inspection), `fact_claims` (supplier claims) with `dim_supplier`, `dim_part`, `dim_date` (marked date table). All measures live in a separate measures table; the score components are shown through a small disconnected table.

## Repository
```
python/generate_data.py          synthetic data generator (seed 42)
data/processed/*.csv             model tables
powerbi/dax-measures.md          all DAX measures and the scoring logic
powerbi/Supplier_Scorecard.pbix  Power BI report
powerbi/supplier-scorecard-theme.json  report theme (colours, fonts, table style)
assets/                          page screenshots
```

**Tools:** Python (pandas, NumPy) · Power BI (DAX, star schema, drill-through, conditional formatting) · Julia Mosina · 2026
