# DAX measures — Supplier Performance Scorecard

Create a table `_Measures` (Enter data → empty table) and put all measures there.
Display folders in brackets.

## Model
- `fact_po_lines[supplier_id]` → `dim_supplier[supplier_id]` (many-to-one)
- `fact_po_lines[part_id]` → `dim_part[part_id]`
- `fact_po_lines[requested_date]` → `dim_date[date]` (active)
- `fact_inspections[supplier_id]` → `dim_supplier`, `fact_inspections[inspection_date]` → `dim_date`
- `fact_claims[supplier_id]` → `dim_supplier`, `fact_claims[claim_date]` → `dim_date`
- Mark `dim_date` as date table. Sort `dim_date[month]` by `month_num`.

## Calculated columns (fact_po_lines)
```dax
On Time = IF ( fact_po_lines[delivered_date] <= fact_po_lines[requested_date], 1, 0 )
In Full = IF ( fact_po_lines[qty_delivered] >= fact_po_lines[qty_ordered], 1, 0 )
OTIF = fact_po_lines[On Time] * fact_po_lines[In Full]
Delay Days = MAX ( 0, DATEDIFF ( fact_po_lines[requested_date], fact_po_lines[delivered_date], DAY ) )
Spend EUR = fact_po_lines[qty_delivered] * fact_po_lines[unit_price_eur]
Target Spend EUR = fact_po_lines[qty_delivered] * fact_po_lines[target_price_eur]
```

## [Delivery]
```dax
PO Lines = COUNTROWS ( fact_po_lines )
OTIF % = DIVIDE ( SUM ( fact_po_lines[OTIF] ), [PO Lines] )
On Time % = DIVIDE ( SUM ( fact_po_lines[On Time] ), [PO Lines] )
In Full % = DIVIDE ( SUM ( fact_po_lines[In Full] ), [PO Lines] )
Avg Delay Days (late lines) =
    AVERAGEX ( FILTER ( fact_po_lines, fact_po_lines[On Time] = 0 ), fact_po_lines[Delay Days] )
Avg Lead Time Days = AVERAGE ( fact_po_lines[lead_time_days] )
Lead Time StDev = STDEV.S ( fact_po_lines[lead_time_days] )
Lead Time Variability % = DIVIDE ( [Lead Time StDev], [Avg Lead Time Days] )
```

## [Quality]
```dax
Qty Inspected = SUM ( fact_inspections[qty_inspected] )
Qty Defective = SUM ( fact_inspections[qty_defective] )
Defect PPM = DIVIDE ( [Qty Defective], [Qty Inspected] ) * 1000000
Claims = COUNTROWS ( fact_claims )
Claimed EUR = SUM ( fact_claims[claim_amount_eur] )
Recovered EUR = SUM ( fact_claims[recovered_eur] )
Recovery Rate % = DIVIDE ( [Recovered EUR], [Claimed EUR] )
Open Claims = CALCULATE ( [Claims], fact_claims[status] = "Open" )
```

## [Cost]
```dax
Spend EUR = SUM ( fact_po_lines[Spend EUR] )
Target Spend EUR = SUM ( fact_po_lines[Target Spend EUR] )
Price vs Target % = DIVIDE ( [Spend EUR] - [Target Spend EUR], [Target Spend EUR] )
Spend Share % =
    DIVIDE ( [Spend EUR], CALCULATE ( [Spend EUR], ALL ( dim_supplier ) ) )
Spend PY = CALCULATE ( [Spend EUR], SAMEPERIODLASTYEAR ( dim_date[date] ) )
Spend YoY % = DIVIDE ( [Spend EUR] - [Spend PY], [Spend PY] )
```

## [Risk]
```dax
Single-Source Spend EUR =
    CALCULATE ( [Spend EUR], dim_part[approved_sources] = 1 )
Single-Source Share % = DIVIDE ( [Single-Source Spend EUR], [Spend EUR] )
Critical Part Spend Share % =
    DIVIDE ( CALCULATE ( [Spend EUR], dim_part[critical_part] = TRUE () ), [Spend EUR] )
ESG Score = AVERAGE ( dim_supplier[esg_score] )
```

## [Scorecard] — weighted score 0–100
Weights: Delivery 30 · Quality 30 · Cost 20 · Lead-time stability 10 · Risk & ESG 10.
```dax
Score Delivery = MIN ( 100, DIVIDE ( [OTIF %], 0.95 ) * 100 )                 -- target OTIF 95%
Score Quality  = MAX ( 0, 100 - DIVIDE ( [Defect PPM], 2000 ) * 100 )         -- 0 ppm = 100, 2000 ppm = 0
Score Cost     = MAX ( 0, MIN ( 100, 100 - [Price vs Target %] * 1000 ) )     -- +5% above target = 50
Score Stability = MAX ( 0, 100 - [Lead Time Variability %] * 500 )            -- 20% variability = 0
Score Risk ESG = AVERAGE ( dim_supplier[esg_score] ) * ( 1 - 0.3 * [Single-Source Share %] )

Supplier Score =
    0.30 * [Score Delivery] + 0.30 * [Score Quality] + 0.20 * [Score Cost]
  + 0.10 * [Score Stability] + 0.10 * [Score Risk ESG]

Score Status =
    SWITCH ( TRUE (),
        [Supplier Score] >= 85, "Keep & grow",
        [Supplier Score] >= 70, "Watch",
        "Act now" )

Score Color =                                                                  -- for conditional formatting
    SWITCH ( TRUE (),
        [Supplier Score] >= 85, "#0F766E",
        [Supplier Score] >= 70, "#E59820",
        "#B91C1C" )
```

## Targets & KPI cards
```dax
OTIF Target = 0.95
PPM Target = 500
OTIF vs Target = [OTIF %] - [OTIF Target]
OTIF Color = IF ( [OTIF %] >= [OTIF Target], "#0F766E", IF ( [OTIF %] >= 0.85, "#E59820", "#B91C1C" ) )
PPM Color  = IF ( [Defect PPM] <= [PPM Target], "#0F766E", IF ( [Defect PPM] <= 1500, "#E59820", "#B91C1C" ) )
Last Refreshed = "Data as of " & FORMAT ( MAX ( fact_po_lines[delivered_date] ), "d mmm yyyy" )
```
