# retail-medallion-fabric — Profit-Leak Analytics

Fabric medallion pipeline and Power BI semantic model for retail sales discount-leak analysis.

- **Workspace:** `retail-medallion-fabric`
- **Lakehouses:** `l_bronze` → `lh_silver` → `lh_gold`
- **Semantic model:** `sm_retail_gold` (Direct Lake on `lh_gold`, 6 tables, 42 columns)
- **Report:** 2-page "Executive Profit-Leak Overview" + "Root Cause & Action Plan" — delivered as [`report/sm_retail_gold_dashboard.pbip`](../report/sm_retail_gold_dashboard.pbip) (PBIR, 21 visuals, live-bound to `sm_retail_gold`)
- **Latest verification:** 2026-12-29 (live model) · 2026-12-30 (PBIR validated: 0 errors / 0 warnings) — see [`verified_kpis.md`](./verified_kpis.md) §9

> **Model status:** at first check (2026-12-29) `sm_retail_gold` had **0 relationships and 0 measures**. All gaps are now fixed live: **4 star-schema relationships**, **14 DAX measures** (11 in `Profit-Leak KPIs` + 3 in `03 Time Intelligence`), **`dim_date` marked as the date table**, and **1 RLS role** (`Region_East_Only` → `dim_region[region] = "East"`). Everything was re-verified live, including RLS role impersonation — see `verified_kpis.md §2`.
>
> **Recruiter-facing overview:** see the root [`README.md`](../README.md); dashboard project: [`report/sm_retail_gold_dashboard.pbip`](../report/sm_retail_gold_dashboard.pbip) and its as-built spec [`report/PBIP_DASHBOARD_SPEC.md`](../report/PBIP_DASHBOARD_SPEC.md); theme: [`report/executive_dark_theme.json`](../report/executive_dark_theme.json); auto-extracted schema: [`data_dictionary.md`](./data_dictionary.md).

---

## Repository layout

```
retail-medallion-fabric/
├─ README.md                    ← recruiter-ready project overview + Mermaid architecture
├─ docs/
│  ├─ README.md                 ← this file (model + pipeline guide)
│  ├─ verified_kpis.md          ← live DAX verification: relationships, KPIs, tiers, time intelligence, RLS, findings
│  └─ data_dictionary.md        ← schema auto-extracted from sm_retail_gold via MCP
├─ report/
│  ├─ sm_retail_gold_dashboard.pbip    ← Power BI Project (open in Desktop; live-bound to sm_retail_gold)
│  ├─ sm_retail_gold_dashboard.Report/ ← PBIR definition (2 pages, 21 visuals, registered custom theme)
│  ├─ executive_dark_theme.json        ← Power BI dark/gold theme (#111113 / #1A1A1F / #F2B134 / #EF4444 / #10B981)
│  ├─ PBIP_DASHBOARD_SPEC.md           ← as-built 2-page visual layout, field wells, map swap note, verification targets
│  └─ tools/build_pbip.py              ← regenerates the PBIR project from the spec constants
└─ notebooks/                   ← clean PySpark scripts for Fabric notebooks (run cell-by-cell or as .py notebook)
   ├─ 01_bronze_ingest.py           land raw CSVs into l_bronze (Delta + audit columns)
   ├─ 02_silver_dq_quarantine.py    DQ rules → quarantine_sales + clean silver dims/fact
   ├─ 03_gold_star_schema.py        publish dims/fact + agg_discount_profit_leak to lh_gold
   └─ 04_validate_gold.py           reconciliation checks (row counts, keys, KPI totals, agg vs fact)
```

The notebooks are written against the verified `lh_gold` schema (column names, tiers, rounding) and use OneLake ABFSS paths for the `retail-medallion-fabric` workspace. Raw landing path and file names are driven by the `RAW_DIR` parameter at the top of `01_bronze_ingest.py` — adjust to match your source drop.

---

## 1. Semantic model `sm_retail_gold`

### Tables (all Direct Lake → `lh_gold`, schema `dbo`)

| Table | Grain | Rows |
|---|---|---:|
| `fact_sales` | 1 row per order line (`order_id` × `product_key`) | 9,993 |
| `dim_date` | distinct order date (observed dates only, 2015-01-03 → 2018-12-30) | 1,236 |
| `dim_customer` | customer | 793 |
| `dim_product` | product | 1,862 |
| `dim_region` | postal/city geo | 632 |
| `agg_discount_profit_leak` | discount tier aggregate (roll-up of fact) | 4 |

### Keys & verified integrity

| Fact column | → Dimension | Unmatched fact rows |
|---|---|---:|
| `order_date_key` | `dim_date[date_key]` | 0 |
| `customer_key` | `dim_customer[customer_key]` | 0 |
| `product_key` | `dim_product[product_key]` | 0 |
| `region_key` | `dim_region[region_key]` | 11 blank `region_key` (6 orders, $8,929.37 sales, $2,244.98 profit) |

### ✅ Model objects created 2026-12-29 (were missing at first check)

1. **Relationships — all 4 created (many-to-one `*:1`, single cross-filter `OneDirection`, active, no snowflakes):**

   | Relationship name | From | To | Integrity |
   |---|---|---|---|
   | `fact_sales_order_date_dim_date` | `fact_sales[order_date_key]` | `dim_date[date_key]` | 0 unmatched |
   | `fact_sales_customer_dim_customer` | `fact_sales[customer_key]` | `dim_customer[customer_key]` | 0 unmatched |
   | `fact_sales_product_dim_product` | `fact_sales[product_key]` | `dim_product[product_key]` | 0 unmatched |
   | `fact_sales_region_dim_region` | `fact_sales[region_key]` | `dim_region[region_key]` | 11 blank fact rows (see below) |

   A model `Calculate` refresh was run after creation (Direct Lake requires recalculation before new relationship structure is queryable).

   **✅ Date table:** `dim_date` is now marked as date table on `dim_date[date]` (`dataCategory = Time`, applied 2026-12-29). Still recommended: rebuild `dim_date` as a full contiguous 2015–2018 calendar (currently only observed order dates).

2. **Measures — 11 created in `fact_sales`, display folder `Profit-Leak KPIs`:**

   | Measure | DAX | Format |
   |---|---|---|
   | Total Sales | `SUM(fact_sales[sales])` | `$#,##0.00` |
   | Total Profit | `SUM(fact_sales[profit])` | `$#,##0.00` |
   | Profit Margin % | `DIVIDE([Total Profit], [Total Sales])` | `0.00%` |
   | High-Risk Discount Loss $ | `CALCULATE([Total Profit], fact_sales[discount_tier] = "30%+ Profit-Leak Risk")` | `$#,##0.00` |
   | Loss Orders | `SUM(fact_sales[is_loss_order])` (line items) | `#,##0` |
   | Loss Orders (Distinct) | `CALCULATE(DISTINCTCOUNT(fact_sales[order_id]), fact_sales[is_loss_order] = 1)` | `#,##0` |
   | Total Orders | `DISTINCTCOUNT(fact_sales[order_id])` | `#,##0` |
   | Loss Line % | `DIVIDE([Loss Orders], COUNTROWS(fact_sales))` | `0.00%` |
   | Loss Orders % (Distinct) | `DIVIDE([Loss Orders (Distinct)], [Total Orders])` | `0.00%` |
   | Avg Discount | `AVERAGE(fact_sales[discount])` | `0.00%` |
   | Loss Line Count | `CALCULATE(COUNTROWS(fact_sales), fact_sales[profit] < 0)` | `#,##0` |

   Note `fact_sales[profit_margin_pct]` and `agg_discount_profit_leak[margin_pct]` are stored in **percentage points** (e.g. `29.51` = 29.51%), not decimals — always use the `Profit Margin %` measure in visuals.

   **Time intelligence — 3 measures created in `fact_sales`, display folder `03 Time Intelligence`:**

   | Measure | DAX | Format | Verified year-end values |
   |---|---|---|---|
   | YTD Sales | `TOTALYTD([Total Sales], dim_date[date])` | `$#,##0.00` | 2015 $483,966.13 · 2016 $470,532.51 · 2017 $609,205.60 · 2018 $733,215.26 |
   | Prior Year Sales | `CALCULATE([Total Sales], SAMEPERIODLASTYEAR(dim_date[date]))` | `$#,##0.00` | 2016 $483,966.13 · 2017 $470,532.51 · 2018 $609,205.60 (2015 blank) |
   | YoY Sales Growth % | `DIVIDE([Total Sales] - [Prior Year Sales], [Prior Year Sales], 0)` | `0.00%` | 2016 **-2.78%** · 2017 **+29.47%** · 2018 **+20.36%** (2015 = 0) |

   **Row-level security — role `Region_East_Only`:**

   - Model role `Region_East_Only` (Read) with table filter `dim_region[region] = "East"` on `dim_region`; filtering propagates to `fact_sales` via the active relationship.
   - Verified with role impersonation: Total Sales **$669,570.50**, Total Profit **$89,289.86**, Profit Margin **13.34%**, Loss Orders **552**, High-Risk Discount Loss **-$42,076.55**; visible regions = `East` only (14 states / 120 region rows / 108 cities). Admin context remains $2,296,919.49 / $286,409.08 / 1,870.
   - `GetEffectivePermissions`: `TablesWithRLS = ["dim_region"]`; `MemberCount = 0` (assign users/groups in Fabric for production).

   **Post-fix filter proof:** `Furniture` → Sales $741,718.42 / Profit $18,463.33 / Loss Orders 713 · `2015` → Sales $483,966.13 · `Texas` → Profit -$25,729.36 · `Consumer` → Sales $1,161,401.34. Values match the earlier `TREATAS` verification to the cent.

3. **Data fixes still open (P1/P2):** resolve the 11 blank `region_key` rows (or add an Unknown member `region_key = -1`), rename `loss_orders`/`agg.orders` to line-item semantics, and review 7 duplicate `(order_id, product_key)` lines. Full table in `verified_kpis.md §7`.

4. **Report — delivered 2026-12-30 as `.pbip`:** [`report/sm_retail_gold_dashboard.pbip`](../report/sm_retail_gold_dashboard.pbip) (`sm_retail_gold_dashboard.Report/`) contains both pages bound to the new measures: Page 1 — 4 `cardVisual` KPIs (Total Sales `$2.30M`, Total Profit `$286.4K`, Profit Margin `12.47%`, High-Risk Discount Loss `-$135.4K`), Year/Region/Category/Discount Tier dropdown slicers, Total Profit by tier (bar), Loss Orders by tier (column), Sales vs Profit by `year_month` (line), Category → Sub-Category matrix (sub-category collapsed by default) and the RLS footer; Page 2 — Worst States by Profit (Top-10 Bottom bar; legacy filled map is deprecated, swap-in note in spec), Avg Discount vs Profit scatter (bubble = Sales, legend = Category, Y = 0 reference line), Top 10 Loss-Making Products table (`Total Profit < 0` + Bottom-10 TopN) and the verified recommendation callout. PBIR `validate` returns 0 errors / 0 warnings. **Still to do by a user with Desktop/Fabric access:** open or publish the `.pbip` and run the value-level acceptance tests (spec §5), and assign members to `Region_East_Only` (currently 0).

---

## 2. Verified headline numbers (2026-12-29)

| KPI | Value |
|---|---:|
| Total Sales | $2,296,919.49 |
| Total Profit | $286,409.08 |
| Profit Margin % | 12.47% |
| High-Risk Discount Loss (30%+ tier profit) | -$135,364.00 |
| Loss Orders (line items, all tiers) | 1,870 of 9,993 (18.71%) |
| 30%+ tier loss lines | 1,347 of 1,392 (96.77%) |
| 30%+ tier kills share of full-price profit | 42.17% |

Top 5 loss-making states: Texas (-$25,729.36), Ohio (-$16,959.32), Pennsylvania (-$15,559.96), Illinois (-$12,607.89), North Carolina (-$7,490.91).
Only 3 sub-categories are net loss-making: Tables (-$17,725.48), Bookcases (-$3,472.56), Supplies (-$1,189.10).

Full breakdowns: [`verified_kpis.md`](./verified_kpis.md).

---

## 3. Report blueprint (what the model must support)

### Page 1 — Executive Profit-Leak Overview
Dark background `#111113`, Gold `#F2B134`, Loss Red `#EF4444`.

| Visual | Fields / measure | Needs relationships? |
|---|---|---|
| KPI cards ×4 | Total Sales, Total Profit, Profit Margin %, High-Risk Discount Loss $ | No |
| Slicers | `dim_date[year]`, `dim_region[region]`, `dim_product[category]`, `fact_sales[discount_tier]` | Yes (except tier) |
| Clustered bar | Total Profit by `fact_sales[discount_tier]` (conditional: positive gold/green, negative red) | No |
| Column chart | Loss Orders by `fact_sales[discount_tier]` (1,347 spike on 30%+) | No |
| Line chart | Total Sales & Total Profit by `dim_date[year_month]` | Yes (`dim_date`) |
| Matrix | `dim_product[category]` → `sub_category` × Total Sales, Total Profit, Profit Margin %, Loss Orders | Yes (`dim_product`) |

### Page 2 — Root Cause & Action Plan

| Visual | Fields / measure | Needs relationships? |
|---|---|---|
| Bar (map fallback; legacy filled map deprecated) | Total Profit by `dim_region[state]` — Top 10 worst states (highlight loss-making states) | Yes (`dim_region`) |
| Scatter | X = Avg Discount, Y = Total Profit, Size = Total Sales, Legend = `dim_product[category]` | Yes (`dim_product`) |
| Top 10 Loss Products table | `dim_product[product_name]` × Sales, Profit, Avg Discount, Loss Orders; sorted Profit asc; **filter Profit < 0** | Yes (`dim_product`) |
| Text box | "Cap discounts at 25% without manager approval — 96.8% of orders discounted 30%+ lose money and erase 42% of full-price profit." | — (verified, see note below) |

> Wording note: 96.77% is the share of **line items** in the 30%+ tier that lose money (1,347 / 1,392); at distinct-order level it is 97.84% (998 / 1,020 orders have at least one loss line). The 42.17% figure is verified.

---

## 4. Notebooks (clean pipeline scripts)

| Script | Reads | Writes | Purpose |
|---|---|---|---|
| `notebooks/01_bronze_ingest.py` | `l_bronze` → `Files/raw/retail/*.csv` | `l_bronze` → `dbo.bronze_<file>` (Delta) | Schema-on-read landing with `_ingested_at`, `_source_file` audit columns |
| `notebooks/02_silver_dq_quarantine.py` | `l_bronze` → `dbo.bronze_superstore` | `lh_silver` → `dbo.quarantine_sales` + `dbo.dim_*`, `dbo.fact_sales` | Normalise headers, evaluate DQ rules (fatal → `quarantine_sales` with `dq_rules_failed`; warnings like missing geo kept and flagged in logs), derive `order_date_key`, `ship_days`, `profit_margin_pct`, `is_loss_order`, `discount_tier`, deterministic surrogate keys |
| `notebooks/03_gold_star_schema.py` | `lh_silver` tables | `lh_gold` → `dbo.dim_*`, `dbo.fact_sales`, `dbo.agg_discount_profit_leak` | Publish gold layer for the Direct Lake model; `agg` rounds sales/profit to 2 dp and margin to 2 dp in percentage points |
| `notebooks/04_validate_gold.py` | `lh_gold` tables | console output + assertions | Re-checks the same invariants as `verified_kpis.md` (row counts, key uniqueness, blank region keys, tier table vs agg, KPI totals) |

**How to run in Fabric**
1. Import each `.py` into the workspace (or paste into a notebook cell-by-cell; `# %%` marks cells).
2. Attach the notebook to a lakehouse in `retail-medallion-fabric` (the scripts write across lakehouses via OneLake ABFSS paths, so the attached lakehouse only matters for Spark session defaults).
3. Update `RAW_DIR` in `01_bronze_ingest.py` if raw files live elsewhere (expected Superstore-style columns: Order ID, Order Date, Ship Date, Ship Mode, Customer ID, Customer Name, Segment, Country, City, State, Postal Code, Region, Product ID, Category, Sub-Category, Product Name, Sales, Quantity, Discount, Profit).
4. Run `01 → 02 → 03 → 04` in order. Gold tables refresh the Direct Lake model automatically on next query.

**Design rules enforced by the scripts**
- `discount_tier` thresholds: `0` → `0% No Discount`; `<0.20` → `1-19% Safe`; `<0.30` → `20-29% Caution`; `≥0.30` → `30%+ Profit-Leak Risk`.
- `is_loss_order = 1` iff `profit < 0`.
- `profit_margin_pct = round(profit / sales * 100, 1)` (percentage points, guard `sales != 0`).
- Fatal DQ rules move a row to `quarantine_sales` with `dq_rules_failed` (reason codes) and `quarantined_at`; exact-duplicate raw rows are dropped before rule evaluation; missing geography is a **warning only** (rows stay in `fact_sales` with null `region_key` so totals reconcile to the verified model).
- Surrogate keys are deterministic (`row_number` ordered by natural key) and fact rows join to dimensions on natural keys (left join, so unmatched rows stay visible with null key — this is how blank `region_key` rows are detected).
- `agg_discount_profit_leak.orders` = `count(*)` of fact rows (same as the verified agg table); `loss_orders` = `sum(is_loss_order)`.

---

## 5. Reproducing the verification

The verification was performed live through the Power BI modeling MCP (`@microsoft/powerbi-modeling-mcp`, `--start`), connecting to `sm_retail_gold` in the `retail-medallion-fabric` workspace. All DAX from that run is embedded in `verified_kpis.md §8` and can be pasted into DAX Query View.

Quick re-check checklist:
- `relationship_operations(List)` → returns **4 relationships** ✅ (verified)
- `measure_operations(List)` → returns **14 measures** in `fact_sales` (11 `Profit-Leak KPIs` + 3 `03 Time Intelligence`) ✅ (verified)
- `security_role_operations(List)` → returns **1 role** `Region_East_Only` (filter `dim_region[region] = "East"`) ✅ (verified with role impersonation)
- Run §8.1 (KPIs) or the `EVALUATE ROW(...)` over the new measures → $2,296,919.49 / $286,409.08 / 12.47% / 1,870
- Run §8.2 (tier table) → 30%+ tier: 1,392 rows, 1,347 loss lines, -$135,364.00 profit
- Run the relationship-based `SUMMARIZECOLUMNS` versions in §8.4 / §8.5 → top 5 states and sub-categories from `verified_kpis.md §5` (verified identical to the TREATAS workaround)
- Run §8.6 (time intelligence) → 2018 YoY +20.36%, 2017 +29.47%, 2016 -2.78%
- Run §8.7 (RLS) → `Region_East_Only` sees $669,570.50 sales / East only

---

## 6. Verification notes / caveats

- `verified_kpis.md` documents both the model **as found** (0 relationships, 0 measures) and the **remediation applied on 2026-12-29** (4 relationships + 11 measures + date-table mark + 3 time-intelligence measures + 1 RLS role, re-verified live). The `TREATAS` DAX in §8.4/§8.5 is retained as the pre-fix audit trail; the relationship-based `SUMMARIZECOLUMNS` versions that follow are now the live queries to use.
- `agg_discount_profit_leak` reconciles exactly to `fact_sales` (all four tiers, to 2 decimals). It is safe for the tier visuals/KPI cards, but does not help dimension-sliced visuals.
- After running `03_gold_star_schema.py` again (gold Delta overwrite), Direct Lake picks up new data automatically; existing relationships, measures, and RLS stay in the model. A model refresh is only required after changing model metadata (relationships/tables), not after data-only overwrites.
- `dim_date` is marked as date table but still contains only the 1,236 observed order dates (2015-01-03 → 2018-12-30). Time intelligence results above are verified against this table; a full contiguous calendar is the next hardening step. The report and notebooks deliberately stay consistent with the live gold tables (1,236 dates; 11 fact rows with blank `region_key` surfaced, not hidden) — optional hardening (full 2015–2018 calendar, Unknown `region_key = -1` member) is documented but **not applied** so every figure in `verified_kpis.md` remains reproducible.
- RLS role currently has `MemberCount = 0`: assign users/security groups in the Fabric/Power BI service before testing in the app.
- Line-item vs distinct-order counts differ materially: `loss_orders` sums to 1,870 lines across 5,009 distinct orders; distinct orders with at least one loss line = 1,318.
- Values in this report were read from the live model on 2026-12-29 (UTC) and rounded for display; 2-decimal figures match the model's `agg_discount_profit_leak` table.
