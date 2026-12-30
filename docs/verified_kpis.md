# Verified KPIs — `sm_retail_gold`

> **Verification date:** 2026-12-29 (UTC)
> **Workspace:** `retail-medallion-fabric` (ID `32f5cf5e-9d10-48ad-8383-ded99cc9b493`)
> **Semantic model:** `sm_retail_gold` (ID `846fdec1-c246-4b24-9615-951a304b9a51`)
> **Connection:** Fabric XMLA endpoint `powerbi://api.powerbi.com/v1.0/myorg/retail-medallion-fabric`
> **Source:** Direct Lake on `lh_gold` (6 partitions, `Entity` source, schema `dbo`)
> **Method:** Power BI modeling MCP → `relationship_operations`, `measure_operations`, `column_operations`, `table_operations`, `partition_operations`, `dax_query_operations` (live DAX executed against the model)

> **✅ Remediation applied 2026-12-29 (after verification):** the 4 missing relationships were created on `sm_retail_gold`, 11 DAX measures were added to `fact_sales` (display folder `Profit-Leak KPIs`), and a model `Calculate` refresh was run. Re-verified live: dimension slicers now filter `fact_sales` correctly and relationship-driven top-5 state/sub-category results match the TREATAS workaround to the cent. The report below keeps the original "as found" findings and marks the applied items in §2 and §7.
>
> **✅ Governance & time-intelligence upgrade 2026-12-29 (later same day):** `dim_date` was marked as the model date table (`dataCategory = Time`, date column `dim_date[date]`); 3 time-intelligence measures were added in display folder `03 Time Intelligence` (`YTD Sales`, `Prior Year Sales`, `YoY Sales Growth %` — model now has **14 measures**); and 1 RLS role `Region_East_Only` was created with table filter `dim_region[region] = "East"` on `dim_region`. All were verified live via DAX (including role impersonation) — see §2.3–§2.4 and §8.6–§8.7.

> **📊 Report delivered 2026-12-30:** the 2-page PBIP dashboard is at [`report/sm_retail_gold_dashboard.pbip`](../report/sm_retail_gold_dashboard.pbip) (`sm_retail_gold_dashboard.Report/`), live-bound to `sm_retail_gold` and validated with Microsoft `powerbi-report-author` CLI (`validate`: 0 errors / 0 warnings, 21 visuals, 3 visual filters). No model values changed — every number in this file remains the live snapshot. See §9 for what was verified and what still needs Power BI Desktop / Fabric portal access.

---

## 1. Model inventory (as found)

| Item | Count | Notes |
|---|---:|---|
| Tables | 6 | `agg_discount_profit_leak`, `dim_customer`, `dim_date`, `dim_product`, `dim_region`, `fact_sales` |
| Columns | 42 | see §2 |
| Measures | **0** (at check) → **11** → **14** (after upgrade) | 11 in `Profit-Leak KPIs` + 3 in `03 Time Intelligence`, all in `fact_sales` (§2.2–§2.3) |
| Relationships | **0** (at check) → **4** (after fix) | all 4 star-schema relationships were missing at check; created on 2026-12-29 (§2) |
| Date table | `dim_date` marked | `dataCategory = Time`, date column `dim_date[date]` (applied 2026-12-29, §2.3) |
| Security roles (RLS) | **1** | `Region_East_Only` → `dim_region[region] = "East"` (created 2026-12-29, §2.4) |
| Storage mode | Direct Lake | every table, partitions `Ready`, source `DirectLake - lh_gold.dbo.<table>` |

### Table / column profile

| Table | Grain | Columns |
|---|---|---|
| `fact_sales` | 1 row = 1 order line (order × product) | `order_id`, `order_date_key`, `customer_key`, `product_key`, `region_key`, `ship_mode`, `ship_days`, `sales`, `quantity`, `discount`, `profit`, `profit_margin_pct`, `is_loss_order`, `discount_tier` |
| `dim_date` | 1 row per distinct order date (1,236 rows) | `date_key` (yyyyMMdd), `date`, `year`, `quarter`, `month_num`, `month_name`, `year_month` (`YYYY-MM`) |
| `dim_customer` | 1 row per customer (793) | `customer_key`, `customer_id`, `customer_name`, `segment` |
| `dim_product` | 1 row per product (1,862) | `product_key`, `product_id`, `product_name`, `category`, `sub_category` |
| `dim_region` | 1 row per postal/city geo (632) | `region_key`, `country`, `region`, `state`, `city`, `postal_code` |
| `agg_discount_profit_leak` | 1 row per discount tier (4) | `discount_tier`, `orders`, `total_sales`, `total_profit`, `margin_pct`, `loss_orders` |

### Data domain

- Fact rows: **9,993**; distinct `order_id`: **5,009**; distinct `(order_id, product_key)`: **9,986** (7 duplicate order-product lines — see §8)
- Date range: **2015-01-03 → 2018-12-30** (years 2015–2018); `dim_date` has 1,236 rows = exactly the distinct `order_date_key` values in `fact_sales` (it is an *observed-date* table, not a full calendar; **now marked as the model date table**, §2.3)
- 49 states · 531 cities · 4 regions (East, Central, South, West) · 1 country · 3 categories · 17 sub-categories · 3 customer segments (Consumer, Corporate, Home Office) · 4 ship modes
- Observed discount values: `0, 0.10, 0.15, 0.20, 0.30, 0.32, 0.40, 0.45, 0.50, 0.60, 0.70, 0.80`
- `discount_tier` rule (verified from data):
  - `discount = 0` → `0% No Discount`
  - `0 < discount < 0.20` → `1-19% Safe`
  - `0.20 ≤ discount < 0.30` → `20-29% Caution`
  - `discount ≥ 0.30` → `30%+ Profit-Leak Risk`
- `is_loss_order = 1` ⇔ `profit < 0` (exact match: 1,870 rows flagged, 1,870 rows with `profit < 0`, 0 mismatches; 65 rows have `profit = 0` and are not flagged)

---

## 2. Star-schema relationship verification

**Result (initial check): 0 relationships existed in `sm_retail_gold`.** `relationship_operations(List)` returned `Found 0 relationships`. All four expected relationships were **NOT DEFINED** at check time; **all four were created on 2026-12-29** (status below reflects the post-fix state):

| # | Expected relationship | From (many) | To (one) | Active | Status | Key integrity check |
|---|---|---|---|---|---|---|
| 1 | Fact → Date | `fact_sales[order_date_key]` | `dim_date[date_key]` | Yes | ✅ **Created** `fact_sales_order_date_dim_date` | `dim_date[date_key]` unique 1,236 / 1,236; fact distinct dates 1,236; **0 unmatched** |
| 2 | Fact → Customer | `fact_sales[customer_key]` | `dim_customer[customer_key]` | Yes | ✅ **Created** `fact_sales_customer_dim_customer` | `dim_customer[customer_key]` unique 793 / 793; **0 unmatched** |
| 3 | Fact → Product | `fact_sales[product_key]` | `dim_product[product_key]` | Yes | ✅ **Created** `fact_sales_product_dim_product` | `dim_product[product_key]` unique 1,862 / 1,862; **0 unmatched** |
| 4 | Fact → Region | `fact_sales[region_key]` | `dim_region[region_key]` | Yes | ✅ **Created** `fact_sales_region_dim_region` | `dim_region[region_key]` unique 632 / 632; 0 non-blank unmatched; **11 fact rows have blank `region_key`** |

### Impact observed (live proof)

- **Before fix:** `SUMMARIZECOLUMNS(dim_region[state], ...)` returned **49 states, each with the identical grand total** (Sales $2,296,919.49 / Profit $286,409.08 / Loss Orders 1,870) — dimension filters did **not** propagate to `fact_sales`.
- Workaround used for the original DAX verification below: explicit `TREATAS` filter from the dimension key(s) onto the fact key.
- **After fix (re-verified live):** dimension filter context now propagates correctly. Sample `CALCULATE` results from the model's measures:

| Filter | Measure | Result |
|---|---|---:|
| (none) | Total Sales / Total Profit / Loss Orders | $2,296,919.49 / $286,409.08 / 1,870 |
| `dim_product[category] = "Furniture"` | Total Sales / Total Profit / Loss Orders | $741,718.42 / $18,463.33 / 713 |
| `dim_date[year] = 2015` | Total Sales | $483,966.13 |
| `dim_region[state] = "Texas"` | Total Sales / Total Profit | $170,188.05 / -$25,729.36 |
| `dim_customer[segment] = "Consumer"` | Total Sales | $1,161,401.34 |
| `dim_customer[segment] = "Home Office"` | Total Sales | $429,371.78 |

- Relationship-driven `SUMMARIZECOLUMNS` results matched the earlier `TREATAS` results to the cent:
  - Top 5 states: Texas -$25,729.36 · Ohio -$16,959.32 · Pennsylvania -$15,559.96 · Illinois -$12,607.89 · North Carolina -$7,490.91
  - Bottom sub-categories: Tables -$17,725.48 · Bookcases -$3,472.56 · Supplies -$1,189.10 · Fasteners +$949.52 · Machines +$3,384.76 (only Tables, Bookcases, Supplies are net loss-making)
  - By year: 2015 $483,966.13 / 2016 $470,532.51 / 2017 $609,205.60 / 2018 $733,215.26
  - By region: Central $501,239.89 (profit $39,706.36) · South $391,721.91 ($46,749.43) · East $669,570.50 ($89,289.86) · West $725,457.82 ($108,418.45) · blank $8,929.37 ($2,244.98)

### Blank region keys (11 fact rows)

| Metric | Value |
|---|---:|
| Fact rows with blank `region_key` | 11 |
| Distinct `order_id` affected | 6 |
| Sales | $8,929.37 |
| Profit | $2,244.98 |

These rows will appear as blank in `dim_region` even after the relationship is created. Fix in ETL (populate region attributes) or add an "Unknown" member (`region_key = -1`) to `dim_region`.

### Relationship definitions (applied 2026-12-29)

Created via `relationship_operations(Create)` with `Many` → `One`, `CrossFilteringBehavior = OneDirection`, `IsActive = true`; a `model_operations(RefreshWithXMLA, refreshType = Calculate)` was then run so Direct Lake recalculated the relationship structures (the first queries after creation returned *"relationship ... needs to be recalculated"* until that refresh). Post-fix verification:

| From table | From column | To table | To column | Cardinality | Cross-filter |
|---|---|---|---|---|---|
| `fact_sales` | `order_date_key` | `dim_date` | `date_key` | Many-to-one (*:1) | Single |
| `fact_sales` | `customer_key` | `dim_customer` | `customer_key` | Many-to-one (*:1) | Single |
| `fact_sales` | `product_key` | `dim_product` | `product_key` | Many-to-one (*:1) | Single |
| `fact_sales` | `region_key` | `dim_region` | `region_key` | Many-to-one (*:1) | Single |

~~Also recommended (not yet applied): mark `dim_date` as date table (`dim_date[date]`) or rebuild it as a full calendar~~ → **✅ Applied 2026-12-29:** `dim_date` marked as date table on `dim_date[date]` (`dataCategory = Time`, verified via `table_operations(Get)` and working `TOTALYTD` / `SAMEPERIODLASTYEAR`). Still recommended: rebuild `dim_date` as a full contiguous 2015-01-01 → 2018-12-31 calendar (currently 1,236 observed dates only).

### Measures added — Profit-Leak KPIs (11 of 14 total; table `fact_sales`, display folder `Profit-Leak KPIs`)

| Measure | DAX | Format |
|---|---|---|
| Total Sales | `SUM(fact_sales[sales])` | `$#,##0.00` |
| Total Profit | `SUM(fact_sales[profit])` | `$#,##0.00` |
| Profit Margin % | `DIVIDE([Total Profit], [Total Sales])` | `0.00%` |
| High-Risk Discount Loss $ | `CALCULATE([Total Profit], fact_sales[discount_tier] = "30%+ Profit-Leak Risk")` | `$#,##0.00` |
| Loss Orders | `SUM(fact_sales[is_loss_order])` | `#,##0` |
| Loss Orders (Distinct) | `CALCULATE(DISTINCTCOUNT(fact_sales[order_id]), fact_sales[is_loss_order] = 1)` | `#,##0` |
| Total Orders | `DISTINCTCOUNT(fact_sales[order_id])` | `#,##0` |
| Loss Line % | `DIVIDE([Loss Orders], COUNTROWS(fact_sales))` | `0.00%` |
| Loss Orders % (Distinct) | `DIVIDE([Loss Orders (Distinct)], [Total Orders])` | `0.00%` |
| Avg Discount | `AVERAGE(fact_sales[discount])` | `0.00%` |
| Loss Line Count | `CALCULATE(COUNTROWS(fact_sales), fact_sales[profit] < 0)` | `#,##0` |

Live check of all 11 measures: Total Sales $2,296,919.49 · Total Profit $286,409.08 · Profit Margin % 12.47% · High-Risk Discount Loss $ -$135,364.00 · Loss Orders 1,870 · Loss Orders (Distinct) 1,318 · Total Orders 5,009 · Loss Line % 18.71% · Loss Orders % (Distinct) 26.31% · Avg Discount 15.62% · Loss Line Count 1,870 (matches `SUM(is_loss_order)` exactly).

### 2.3 Time intelligence (folder `03 Time Intelligence`, added 2026-12-29)

Prerequisite applied: **`dim_date` marked as date table** with `dim_date[date]` as date column (`table_operations(MarkAsDateTable)`, table `dataCategory` verified as `Time`). Before marking, `SAMEPERIODLASTYEAR(dim_date[date])` returned blank per year; after marking it resolves correctly.

| Measure | DAX | Format | Verified 2018 | Verified 2017 | Verified 2016 | Verified 2015 |
|---|---|---|---:|---:|---:|---:|
| Total Sales (ref) | `SUM(fact_sales[sales])` | `$#,##0.00` | $733,215.26 | $609,205.60 | $470,532.51 | $483,966.13 |
| YTD Sales | `TOTALYTD([Total Sales], dim_date[date])` | `$#,##0.00` | $733,215.26 | $609,205.60 | $470,532.51 | $483,966.13 |
| Prior Year Sales | `CALCULATE([Total Sales], SAMEPERIODLASTYEAR(dim_date[date]))` | `$#,##0.00` | $609,205.60 | $470,532.51 | $483,966.13 | blank |
| YoY Sales Growth % | `DIVIDE([Total Sales] - [Prior Year Sales], [Prior Year Sales], 0)` | `0.00%` | **+20.36%** | **+29.47%** | **-2.78%** | 0 (no prior year) |

Notes:
- At the full-year grain, `YTD Sales` equals the year's Total Sales (year-end YTD); YTD semantics verified in a month-by-year matrix (e.g., 2018 cumulative: Jan $43,971.37 → Jun $256,909.23 → Dec $733,215.26).
- At the **grand total with no date filter**, `YTD Sales` returns the latest year's YTD ($733,215.26 for 2018) and `Prior Year Sales` returns the sum of all shifted years present ($1,563,704.23 = 2015+2016+2017) — normal time-intelligence behaviour; always put `dim_date[year]` / `dim_date[year_month]` on an axis for meaningful values.
- `YoY Sales Growth %` returns `0` for 2015 because `DIVIDE(..., 0)` fallback is used; blank-vs-zero can be changed by removing the third argument if preferred.

### 2.4 Row-level security (RLS) — role `Region_East_Only` (added 2026-12-29)

| Property | Value |
|---|---|
| Role name | `Region_East_Only` |
| Model permission | Read |
| Description | `RLS demo: restricts dim_region to region = East` |
| Table permission | `dim_region` — filter `dim_region[region] = "East"`, metadata permission Read |
| Other tables | No direct RLS; filtering flows `dim_region` → `fact_sales` via the active relationship |

Verified live with **role impersonation** (`dax_query_operations` + `impersonation.roles = ["Region_East_Only"]`):

| Query | Admin context (no role) | `Region_East_Only` context |
|---|---:|---:|
| Total Sales | $2,296,919.49 | **$669,570.50** (matches the East region total from the region roll-up) |
| Total Profit | $286,409.08 | **$89,289.86** |
| Profit Margin % | 12.47% | **13.34%** |
| Loss Orders (line items) | 1,870 | **552** |
| High-Risk Discount Loss $ | -$135,364.00 | **-$42,076.55** |
| Avg Discount | 15.62% | **14.59%** |
| Regions visible in `dim_region[region]` | 5 values (East, Central, South, West, blank) | **East only** |
| Visible states / region rows / cities | 49 / 632 / 531 | **14 / 120 / 108** |
| 2018 sales (with role) | $733,215.26 | **$212,240.69** (YoY +19.43% vs 2017 $177,718.76) |
| East-region state ranking (profit asc) | — | Ohio **-$16,959.32** · Pennsylvania **-$15,559.96** · West Virginia +$185.92 · Maine +$454.49 · District of Columbia +$1,059.59 |

`security_role_operations(GetEffectivePermissions)` confirms: role `Region_East_Only`, `TablesWithRLS = ["dim_region"]`, `TablesWithoutRLS = ["agg_discount_profit_leak", "dim_customer", "dim_date", "dim_product", "fact_sales"]`, `MemberCount = 0` (no users assigned yet — assign in Fabric/Power BI service for production).

---

## 3. Headline KPIs (verified against `fact_sales`)

| KPI | DAX (verified originally inline; now available as same-named measures) | Verified value | Formatted | Page-spec target | Status |
|---|---|---:|---:|---|---|
| Total Sales | `SUM(fact_sales[sales])` | 2,296,919.4883 | **$2.30M** ($2,296,919.49) | $2.30M | ✅ Match |
| Total Profit | `SUM(fact_sales[profit])` | 286,409.0805 | **$286.4K** ($286,409.08) | $286.4K | ✅ Match |
| Profit Margin % | `DIVIDE(SUM(fact_sales[profit]), SUM(fact_sales[sales]))` | 0.124693 (12.4693%) | **12.47%** | 12.47% | ✅ Match |
| High-Risk Discount Loss $ | `CALCULATE(SUM(fact_sales[profit]), fact_sales[discount_tier] = "30%+ Profit-Leak Risk")` | -135,363.9972 | **-$135.4K** (-$135,364.00) | -$135.4K | ✅ Match |
| Loss Orders (line items) | `SUM(fact_sales[is_loss_order])` | 1,870 | **1,870** of 9,993 rows (18.71%) | — | ✅ (see naming caveat §6) |
| Distinct orders with ≥1 loss line | `CALCULATE(DISTINCTCOUNT(fact_sales[order_id]), fact_sales[is_loss_order] = 1)` | 1,318 | 1,318 of 5,009 orders (26.31%) | — | info |

---

## 4. Profit leakage by `discount_tier`

Query (run live):

```dax
EVALUATE
SUMMARIZECOLUMNS(
    fact_sales[discount_tier],
    "Rows", COUNTROWS(fact_sales),
    "DistinctOrders", DISTINCTCOUNT(fact_sales[order_id]),
    "LossRows", COUNTROWS(FILTER(fact_sales, fact_sales[is_loss_order] = 1)),
    "AvgDiscount", AVERAGE(fact_sales[discount]),
    "Total Sales", SUM(fact_sales[sales]),
    "Total Profit", SUM(fact_sales[profit]),
    "Profit Margin %", DIVIDE(SUM(fact_sales[profit]), SUM(fact_sales[sales]))
)
ORDER BY [Total Profit] ASC
```

| Discount tier | Fact rows | Distinct orders | Loss rows (`is_loss_order=1`) | Loss share (rows) | Distinct orders with ≥1 loss | Avg discount | Total Sales | Total Profit | Margin % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **30%+ Profit-Leak Risk** | 1,392 | 1,020 | **1,347** | **96.77%** | 998 | 58.35% | $362,488.78 | **-$135,364.00** | **-37.34%** |
| 1-19% Safe | 146 | 140 | 21 | 14.38% | 20 | 11.78% | $81,927.87 | $10,448.17 | 12.75% |
| 20-29% Caution | 3,657 | 2,407 | 502 | 13.73% | 448 | 20.00% | $764,594.37 | $90,337.31 | 11.82% |
| 0% No Discount | 4,798 | 2,644 | 0 | 0.00% | 0 | 0.00% | $1,087,908.47 | $320,987.60 | 29.51% |
| **Total** | **9,993** | **5,009** | **1,870** | **18.71%** | **1,318** | — | **$2,296,919.49** | **$286,409.08** | **12.47%** |

Notes:
- The 30%+ tier alone turns **-$135,364** of profit vs **+$320,988** at full price. That is **42.17%** of full-price profit erased (see §7).
- "Loss Orders" in the model (and `agg_discount_profit_leak.loss_orders`) counts **fact rows (line items)**, not distinct `order_id`. Example: the 30%+ tier has 1,347 loss *lines* across 998 distinct orders and 1,020 total distinct orders. Visual titles should say "Loss Line Items" unless the measure is changed to `CALCULATE(DISTINCTCOUNT(order_id), is_loss_order = 1)`.

### `agg_discount_profit_leak` reconciliation

| discount_tier | agg `orders` | fact rows | agg `total_sales` | fact sales | agg `total_profit` | fact profit | agg `margin_pct` | fact margin % | agg `loss_orders` | fact loss rows | Match |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 30%+ Profit-Leak Risk | 1,392 | 1,392 | 362,488.78 | 362,488.78 | -135,364.00 | -135,364.00 | -37.34 | -37.34% | 1,347 | 1,347 | ✅ |
| 1-19% Safe | 146 | 146 | 81,927.87 | 81,927.87 | 10,448.17 | 10,448.17 | 12.75 | 12.75% | 21 | 21 | ✅ |
| 20-29% Caution | 3,657 | 3,657 | 764,594.37 | 764,594.37 | 90,337.31 | 90,337.31 | 11.82 | 11.82% | 502 | 502 | ✅ |
| 0% No Discount | 4,798 | 4,798 | 1,087,908.47 | 1,087,908.47 | 320,987.60 | 320,987.60 | 29.51 | 29.51% | 0 | 0 | ✅ |
| **Total** | **9,993** | **9,993** | **2,296,919.49** | **2,296,919.49** | **286,409.08** | **286,409.08** | — | — | **1,870** | **1,870** | ✅ |

`agg_discount_profit_leak` is an exact roll-up of `fact_sales` (to 2 decimals). `agg.orders = 9,993` equals **fact row count**, while `DISTINCTCOUNT(fact_sales[order_id]) = 5,009` — the column name `orders` is misleading.

---

## 5. Top 5 loss-making states & sub-categories

> Originally computed with explicit `TREATAS` key mapping because relationships were missing. After the 2026-12-29 fix, the same values were re-verified with relationship-propagated `SUMMARIZECOLUMNS` + measures (queries in §8.4/§8.5) — identical results.

### Top 5 loss-making states (Total Profit ascending)

| Rank | State | Total Sales | Total Profit | Loss rows | Fact rows |
|---:|---|---:|---:|---:|---:|
| 1 | **Texas** | $170,188.05 | **-$25,729.36** | 486 | 985 |
| 2 | **Ohio** | $77,976.76 | **-$16,959.32** | 208 | 468 |
| 3 | **Pennsylvania** | $116,511.91 | **-$15,559.96** | 278 | 587 |
| 4 | **Illinois** | $80,166.10 | **-$12,607.89** | 255 | 492 |
| 5 | **North Carolina** | $55,603.16 | **-$7,490.91** | 68 | 249 |

Combined top-5 loss: **-$78,347.44**. Texas alone accounts for ~19% of the 30%+ tier loss and has the largest loss-row count (486). *(Note: the 11 blank-region-key rows are excluded from state totals by construction.)*

### Top 5 lowest-profit sub-categories (Total Profit ascending)

| Rank | Sub-category | Category | Total Sales | Total Profit | Loss rows | Avg Discount |
|---:|---|---|---:|---:|---:|---:|
| 1 | **Tables** | Furniture | $206,965.53 | **-$17,725.48** | 203 | 26.13% |
| 2 | **Bookcases** | Furniture | $114,880.00 | **-$3,472.56** | 109 | 21.11% |
| 3 | **Supplies** | Office Supplies | $46,673.54 | **-$1,189.10** | 33 | 7.68% |
| 4 | Fasteners | Office Supplies | $3,024.28 | $949.52 | 12 | 8.20% |
| 5 | Machines | Technology | $189,238.63 | $3,384.76 | 44 | 30.61% |

**Only 3 of 17 sub-categories are net loss-making** (Tables, Bookcases, Supplies). Ranks 4–5 (Fasteners, Machines) are the next-lowest but still profitable — the "Top 10 Loss Products" table should filter to `Total Profit < 0` (or rank ascending and label accordingly).

### Category roll-up (reference for scatter / color)

| Category | Total Sales | Total Profit | Avg Discount |
|---|---:|---:|---:|
| Furniture | $741,718.42 | $18,463.33 | 17.39% |
| Office Supplies | $719,047.03 | $122,490.80 | 15.73% |
| Technology | $836,154.03 | $145,454.95 | 13.23% |

---

## 6. Business recommendation — claim check

Page-2 text box claim:

> "Cap discounts at 25% without manager approval — 96.8% of orders discounted 30%+ lose money and erase 42% of full-price profit."

| Claim | Verification | Verdict |
|---|---|---|
| 96.8% of 30%+ **orders** lose money | 1,347 / 1,392 = **96.77%** of **fact rows (line items)**; at distinct-order level 998 / 1,020 = **97.84%** of orders in the tier have at least one loss line | ✅ number holds (clarify "line items") |
| Erase 42% of full-price profit | 135,363.997 / 320,987.603 = **42.17%** | ✅ Verified |
| Cap at 25% | Data shows 20–29% tier is profitable (11.82% margin, +$90,337 profit), while 30%+ tier is -37.34% margin; observed discount buckets jump 0.20 → 0.30, so a 25% cap is directionally supported | ✅ Directionally supported |

Suggested wording: *"Cap discounts at 25% without manager approval — 96.8% of line items discounted 30%+ lose money (1,347 of 1,392) and the tier erases $135.4K, equal to 42.2% of full-price profit."*

---

## 7. Discrepancies & action items

| Priority | Finding | Action |
|---|---|---|
| **P0** | **0 relationships defined** at check (4 expected) — dimension filters didn't reach `fact_sales` | ✅ **Done 2026-12-29:** created all 4 many-to-one relationships + `Calculate` refresh; re-verified live (see §2) |
| **P0** | **0 measures defined** at check — report pages need DAX measures | ✅ **Done 2026-12-29:** created 11 measures in `fact_sales` → `Profit-Leak KPIs` + 3 time-intelligence measures → `03 Time Intelligence` (14 total, see §2.2–§2.3); update visuals/KPI cards to bind to them |
| **P1** | 11 fact rows (6 orders, $8,929.37 sales, $2,244.98 profit) have blank `region_key` | Populate region attributes in silver/gold ETL or add Unknown member (`region_key = -1`) to `dim_region` |
| **P1** | `loss_orders` / `agg.orders` are **row counts**, not distinct orders (1,870 vs 1,318; 9,993 vs 5,009) | Rename to `loss_line_items` / `line_items`, or add distinct-order measures |
| **P2** | `dim_date` has only the 1,236 observed order dates (not a full calendar) | ✅ **Date table marked 2026-12-29** (`dim_date[date]`); remaining: generate full contiguous 2015–2018 calendar so time intelligence is robust to missing business days |
| **P2** | `fact_sales` has 7 duplicate `(order_id, product_key)` rows (9,993 rows vs 9,986 unique combos) | Decide if legitimate multi-line items or dedupe key in silver |
| **P2** | Margin stored in percentage points in `profit_margin_pct` / `agg.margin_pct` (29.51 = 29.51%) while measure should be decimal formatted as % | Use `DIVIDE([Total Profit], [Total Sales])` formatted `0.00%` in report |
| **Info** | `agg_discount_profit_leak` exactly reconciles with `fact_sales` (all 4 tiers) | No action; safe to use for tier cards if relationships are not yet fixed |

---

## 8. DAX queries used (re-runnable)

### 8.1 Headline KPIs

```dax
EVALUATE
ROW(
    "Total Sales", SUM(fact_sales[sales]),
    "Total Profit", SUM(fact_sales[profit]),
    "Profit Margin %", DIVIDE(SUM(fact_sales[profit]), SUM(fact_sales[sales])),
    "Loss Orders", SUM(fact_sales[is_loss_order]),
    "Total Orders", DISTINCTCOUNT(fact_sales[order_id]),
    "Rows", COUNTROWS(fact_sales)
)
```

### 8.2 By discount tier

```dax
EVALUATE
SUMMARIZECOLUMNS(
    fact_sales[discount_tier],
    "Orders", DISTINCTCOUNT(fact_sales[order_id]),
    "Total Sales", SUM(fact_sales[sales]),
    "Total Profit", SUM(fact_sales[profit]),
    "Profit Margin %", DIVIDE(SUM(fact_sales[profit]), SUM(fact_sales[sales])),
    "Loss Orders", SUM(fact_sales[is_loss_order])
)
ORDER BY [Total Profit] ASC
```

### 8.3 Key integrity (works without relationships)

```dax
EVALUATE
ROW(
    "dim_date rows", COUNTROWS(dim_date),
    "dim_date distinct date_key", DISTINCTCOUNT(dim_date[date_key]),
    "dim_customer rows", COUNTROWS(dim_customer),
    "dim_customer distinct customer_key", DISTINCTCOUNT(dim_customer[customer_key]),
    "dim_product rows", COUNTROWS(dim_product),
    "dim_product distinct product_key", DISTINCTCOUNT(dim_product[product_key]),
    "dim_region rows", COUNTROWS(dim_region),
    "dim_region distinct region_key", DISTINCTCOUNT(dim_region[region_key]),
    "fact rows", COUNTROWS(fact_sales),
    "fact distinct order_id", DISTINCTCOUNT(fact_sales[order_id]),
    "unmatched date keys", COUNTROWS(FILTER(fact_sales, ISBLANK(LOOKUPVALUE(dim_date[date_key], dim_date[date_key], fact_sales[order_date_key])))),
    "unmatched customer keys", COUNTROWS(FILTER(fact_sales, ISBLANK(LOOKUPVALUE(dim_customer[customer_key], dim_customer[customer_key], fact_sales[customer_key])))),
    "unmatched product keys", COUNTROWS(FILTER(fact_sales, ISBLANK(LOOKUPVALUE(dim_product[product_key], dim_product[product_key], fact_sales[product_key])))),
    "unmatched region keys", COUNTROWS(FILTER(fact_sales, ISBLANK(LOOKUPVALUE(dim_region[region_key], dim_region[region_key], fact_sales[region_key]))))
)
```

### 8.4 Top 5 loss-making states (TREATAS workaround used pre-fix; relationship-based version follows and is now the live one)

```dax
EVALUATE
TOPN(
    5,
    ADDCOLUMNS(
        VALUES(dim_region[state]),
        "Total Sales",
            VAR _st = dim_region[state]
            VAR _keys = SELECTCOLUMNS(FILTER(ALL(dim_region[region_key], dim_region[state]), dim_region[state] = _st), "k", dim_region[region_key])
            RETURN CALCULATE(SUM(fact_sales[sales]), TREATAS(_keys, fact_sales[region_key])),
        "Total Profit",
            VAR _st = dim_region[state]
            VAR _keys = SELECTCOLUMNS(FILTER(ALL(dim_region[region_key], dim_region[state]), dim_region[state] = _st), "k", dim_region[region_key])
            RETURN CALCULATE(SUM(fact_sales[profit]), TREATAS(_keys, fact_sales[region_key])),
        "Loss Rows",
            VAR _st = dim_region[state]
            VAR _keys = SELECTCOLUMNS(FILTER(ALL(dim_region[region_key], dim_region[state]), dim_region[state] = _st), "k", dim_region[region_key])
            RETURN CALCULATE(COUNTROWS(FILTER(fact_sales, fact_sales[is_loss_order] = 1)), TREATAS(_keys, fact_sales[region_key]))
    ),
    [Total Profit], ASC
)
ORDER BY [Total Profit] ASC
```

Post-fix (relationships live) this simplifies to the following — this is the version re-verified on 2026-12-29 and the one to use now:

```dax
EVALUATE
TOPN(
    5,
    SUMMARIZECOLUMNS(
        dim_region[state],
        "Total Sales", [Total Sales],
        "Total Profit", [Total Profit],
        "Loss Orders", [Loss Orders]
    ),
    [Total Profit], ASC
)
ORDER BY [Total Profit] ASC
```

### 8.5 Top 5 lowest-profit sub-categories (TREATAS workaround used pre-fix; relationship-based version follows)

```dax
EVALUATE
TOPN(
    5,
    ADDCOLUMNS(
        VALUES(dim_product[sub_category]),
        "Category",
            VAR _sc = dim_product[sub_category]
            RETURN MAXX(FILTER(ALL(dim_product[category], dim_product[sub_category]), dim_product[sub_category] = _sc), dim_product[category]),
        "Total Sales",
            VAR _sc = dim_product[sub_category]
            VAR _keys = SELECTCOLUMNS(FILTER(ALL(dim_product[product_key], dim_product[sub_category]), dim_product[sub_category] = _sc), "k", dim_product[product_key])
            RETURN CALCULATE(SUM(fact_sales[sales]), TREATAS(_keys, fact_sales[product_key])),
        "Total Profit",
            VAR _sc = dim_product[sub_category]
            VAR _keys = SELECTCOLUMNS(FILTER(ALL(dim_product[product_key], dim_product[sub_category]), dim_product[sub_category] = _sc), "k", dim_product[product_key])
            RETURN CALCULATE(SUM(fact_sales[profit]), TREATAS(_keys, fact_sales[product_key])),
        "Loss Rows",
            VAR _sc = dim_product[sub_category]
            VAR _keys = SELECTCOLUMNS(FILTER(ALL(dim_product[product_key], dim_product[sub_category]), dim_product[sub_category] = _sc), "k", dim_product[product_key])
            RETURN CALCULATE(COUNTROWS(FILTER(fact_sales, fact_sales[is_loss_order] = 1)), TREATAS(_keys, fact_sales[product_key])),
        "Avg Discount",
            VAR _sc = dim_product[sub_category]
            VAR _keys = SELECTCOLUMNS(FILTER(ALL(dim_product[product_key], dim_product[sub_category]), dim_product[sub_category] = _sc), "k", dim_product[product_key])
            RETURN CALCULATE(AVERAGE(fact_sales[discount]), TREATAS(_keys, fact_sales[product_key]))
    ),
    [Total Profit], ASC
)
ORDER BY [Total Profit] ASC
```

### 8.6 Time intelligence verification (2026-12-29)

```dax
-- Year grain: Sales, YTD, Prior Year, YoY %
EVALUATE
SUMMARIZECOLUMNS(
    dim_date[year],
    "Sales", [Total Sales],
    "YTD Sales", [YTD Sales],
    "PY Sales", [Prior Year Sales],
    "YoY %", [YoY Sales Growth %]
)
ORDER BY dim_date[year] ASC

-- YTD by month (shows cumulative reset each January)
EVALUATE
SUMMARIZECOLUMNS(
    dim_date[year_month],
    "Sales", [Total Sales],
    "YTD Sales", [YTD Sales],
    "PY Sales", [Prior Year Sales],
    "YoY %", [YoY Sales Growth %]
)
ORDER BY dim_date[year_month] ASC
```

Expected year-grain result: 2015 $483,966.13 / PY blank / 0.00% · 2016 $470,532.51 / PY $483,966.13 / -2.78% · 2017 $609,205.60 / PY $470,532.51 / +29.47% · 2018 $733,215.26 / PY $609,205.60 / +20.36%.

### 8.7 RLS verification (role impersonation)

MCP call shape:

```json
{
  "request": {
    "operation": "Execute",
    "query": "EVALUATE ROW(\"Total Sales\", [Total Sales], \"Total Profit\", [Total Profit], \"Loss Orders\", [Loss Orders], \"Regions\", CONCATENATEX(VALUES(dim_region[region]), dim_region[region], \", \"))",
    "resultMode": "Inline",
    "impersonation": { "roles": ["Region_East_Only"] }
  }
}
```

Expected under `Region_East_Only`: Total Sales $669,570.50 · Total Profit $89,289.86 · Loss Orders 552 · Regions = `East` only. Without impersonation: $2,296,919.49 / $286,409.08 / 1,870 / `Central, East, South, West, (blank)`.


---

## 9. Report project delivery & PBIR validation (2026-12-30)

**Deliverable:** [`report/sm_retail_gold_dashboard.pbip`](../report/sm_retail_gold_dashboard.pbip) → `sm_retail_gold_dashboard.Report/` (hand-authored PBIR; report schema 3.3.0, page schema 2.1.0, visualContainer 2.9.0; base theme `Fluent2-CY26SU10` + registered custom theme `executive_dark_theme.json`).

| Page | id | Visuals | Contents |
|---|---|---|---:|---|
| 1 · Executive Profit-Leak Overview | `9dca7db08e6c47e89bc0` | 15 | header (title + subtitle) + workspace tag · 4 `cardVisual` KPIs (`Total Sales` M/2, `Total Profit` K/1, `Profit Margin %`, `High-Risk Discount Loss $` K/1 red) · 4 dropdown slicers (`dim_date[year]`, `dim_region[region]`, `dim_product[category]`, `fact_sales[discount_tier]`) · clustered bar `Total Profit` by tier (conditional red/gold) · clustered column `Loss Orders` by tier (conditional red/neutral) · line `Total Sales` vs `Total Profit` by `dim_date[year_month]` · matrix `dim_product[category]` → `sub_category` (collapsed) × 4 measures with conditional font colours · RLS footer |
| 2 · Root Cause & Action Plan | `b7e4c2a91f3d4e5a8c6b` | 6 | header + tag · **Worst States by Profit** bar (visual TopN = Bottom 10 by `[Total Profit]`, red/green) · **Avg Discount vs Profit** scatter (`sub_category` details, `category` legend, bubble = Total Sales, X 0–0.35, Y -25,000…25,000, Y = 0 dashed reference line) · **Top 10 Loss-Making Products** table (visual filters `[Total Profit] < 0` + Bottom 10 by `[Total Profit]`; fixed column widths) · verified recommendation callout |

**What was verified**

- `powerbi-report-author validate report/sm_retail_gold_dashboard.pbip` → `result: succeeded, errorCount: 0, warningCount: 0`.
- `preview-pages` → 2 pages, 1280×720, `FitToPage`, background `#111113`, active page = Page 1. `preview-themes` → `executive_dark_theme.json` registered from `StaticResources/RegisteredResources`. `preview-filters` → 3 visual-level filters (2 TopN, 1 Advanced).
- Custom checks: 21/21 visual ids unique 20-hex, 3/3 filter ids unique 20-hex; all 21 visuals inside 1280×720 and pairwise non-overlapping (footer ends at y = 714); every `Column`/`Measure` binding (incl. filters) exists in `sm_retail_gold` per `data_dictionary.md`; all JSON parses and is UTF-8 **without BOM**; `definition.pbir` uses `byConnection.connectionString` → `powerbi://api.powerbi.com/v1.0/myorg/retail-medallion-fabric`, `Initial Catalog=sm_retail_gold`, `semanticModelId=846fdec1-c246-4b24-9615-951a304b9a51`.
- TopN filters use the Desktop-shaped **subquery** pattern (inner query `OrderBy` measure + `Direction 1` = Bottom + `Top 10`, outer `In` on `subquery`), not the inline `VisualTopN` form that Power BI ignores.

**Deliberate deviations from the original spec (documented in `report/PBIP_DASHBOARD_SPEC.md`)**

- Title + subtitle merged into one header text box per page; workspace tag moved to the top right (`P1_01R` / `P2_01R`).
- Slicer height 48 → 76 px (dropdown header + tile needs the room); charts 214 → 198 px and matrix 210 → 200 px to fit the 720 px canvas; footer text box at y = 680 (h = 34).
- Page 2 ships the **bar fallback** ("Worst States by Profit") instead of a filled map: the legacy `filledMap`/`map` visuals are marked deprecated in Microsoft's catalog and `azureMap` needs Azure Maps enabled on the tenant. Swap-in steps are in the spec §2.
- KPI cards use the modern `cardVisual` (role `Data`), not the legacy `card`; matrix sub-categories are collapsed by default (click `+` to expand); scatter category labels are off to avoid clutter (details remain in the tooltip).
- Default interactions are kept (every Page 1 slicer filters every Page 1 visual; clicking a Page 2 state bar cross-filters the scatter and the table).
- Chart data labels use the measures' own format strings (`$#,##0.00`, `#,##0`, `0.00%`); the table rounds money columns to 0 decimals and `Avg Discount` to 2 decimals to fit the fixed 732 px column set.

**Not done here (needs a user with Power BI Desktop / Fabric portal access)**

- Visual confirmation of the acceptance tests in the spec §5 (rendering, no truncation, slicer behaviour, KPI values after filtering) — Power BI Desktop is not installed on the authoring machine and no `az`/Fabric user login was available for a service-host preview.
- Assigning members to RLS role `Region_East_Only` (`MemberCount = 0`; use Fabric → `sm_retail_gold` → Security, then *Test as role*).
- Optional hardening (not applied, to keep the live numbers in this document reproducible): full contiguous 2015–2018 `dim_date` calendar (currently 1,236 observed order dates) and an Unknown member (`region_key = -1`) for the 11 fact rows with blank `region_key` ($8,929.37 sales, $2,244.98 profit).
