# Data Dictionary — `sm_retail_gold`

> **Auto-extracted from the live semantic model via Power BI Modeling MCP** (`table_operations(Get/List)`, `column_operations(List)`, `measure_operations(Get)`, `relationship_operations(List)`, `security_role_operations(List/GetPermissions)`).
> **Extraction date:** 2026-12-29 (UTC)
> **Workspace:** `retail-medallion-fabric` (`32f5cf5e-9d10-48ad-8383-ded99cc9b493`)
> **Semantic model:** `sm_retail_gold` (`846fdec1-c246-4b24-9615-951a304b9a51`)
> **Storage mode:** Direct Lake — every table is a `DirectLake` partition with `Entity` source on `lh_gold`, schema `dbo` (`DirectLake - lh_gold`)
> **Source endpoint:** `powerbi://api.powerbi.com/v1.0/myorg/retail-medallion-fabric`

Model totals: **6 tables · 42 columns · 14 measures · 4 relationships · 1 date table (`dim_date`, `dataCategory = Time`) · 1 RLS role (`Region_East_Only`)**.

---

## 1. Tables at a glance

| # | Table | Type | Grain | Verified rows | Primary key | Partition source |
|---:|---|---|---|---:|---|---|
| 1 | `fact_sales` | Fact (Direct Lake) | 1 row = 1 order line (`order_id` × `product_key`) | 9,993 | surrogate/composite — no declared PK | `lh_gold.dbo.fact_sales` |
| 2 | `dim_date` | Dimension — **marked date table** (`dataCategory = Time`) | 1 row per distinct order date | 1,236 | `date_key` (unique) | `lh_gold.dbo.dim_date` |
| 3 | `dim_customer` | Dimension | 1 row per customer | 793 | `customer_key` (unique) | `lh_gold.dbo.dim_customer` |
| 4 | `dim_product` | Dimension | 1 row per product | 1,862 | `product_key` (unique) | `lh_gold.dbo.dim_product` |
| 5 | `dim_region` | Dimension | 1 row per postal / city geography | 632 | `region_key` (unique) | `lh_gold.dbo.dim_region` |
| 6 | `agg_discount_profit_leak` | Pre-aggregated summary (no relationships) | 1 row per `discount_tier` | 4 | `discount_tier` (unique) | `lh_gold.dbo.agg_discount_profit_leak` |

Additional live data-domain facts extracted via DAX:
- Date range `2015-01-03` → `2018-12-30`; `dim_date` has **1,236** distinct dates (observed order dates only — not a full calendar).
- 49 states · 531 cities · 4 regions (Central, East, South, West) · 1 country ("United States").
- 3 categories (Furniture, Office Supplies, Technology) · 17 sub-categories · 1,818 distinct product names across 1,862 product keys · 3 customer segments · 4 ship modes · 4 discount tiers.
- 5,009 distinct `order_id`; 9,986 distinct `(order_id, product_key)` (7 duplicate order-product lines); **1,318** distinct orders with at least one loss line.
- **11 fact rows** (6 orders; $8,929.37 sales; $2,244.98 profit) have a blank `region_key` (no matching `dim_region` row even on natural geography attributes).

---

## 2. Columns (extracted from model metadata)

### 2.1 `fact_sales`

| Column | Data type | Format | Key / role | Description / domain |
|---|---|---|---|---|
| `order_id` | String | — | Order identifier (not unique per row — order line grain) | e.g. `CA-2015-...`; 5,009 distinct values |
| `order_date_key` | Int64 | `0` | FK → `dim_date[date_key]` | `yyyyMMdd`; 0 unmatched; all 1,236 date keys covered |
| `customer_key` | Int64 | `0` | FK → `dim_customer[customer_key]` | 0 unmatched |
| `product_key` | Int64 | `0` | FK → `dim_product[product_key]` | 0 unmatched |
| `region_key` | Int64 | `0` | FK → `dim_region[region_key]` | 0 unmatched; **11 rows blank** ($8,929.37 sales / $2,244.98 profit) |
| `ship_mode` | String | — | Attribute | 4 modes (e.g. Standard Class, Second Class, First Class, Same Day) |
| `ship_days` | Int64 | `0` | Derived | `ship_date − order_date` in days |
| `sales` | Double | — | Measure input | Line-item sales amount; total $2,296,919.49 |
| `quantity` | Int64 | `0` | Attribute | Units ordered |
| `discount` | Double | — | Measure input | Decimal 0–1; observed 0, 0.10, 0.15, 0.20, 0.30, 0.32, 0.40, 0.45, 0.50, 0.60, 0.70, 0.80 |
| `profit` | Double | — | Measure input | Line-item profit ($); total $286,409.08 |
| `profit_margin_pct` | Double | — | Derived (percentage points) | `profit / sales × 100` rounded to 1 dp (e.g. `29.5` = 29.5%) — **not** a decimal ratio |
| `is_loss_order` | Int64 | `0` | Flag | `1` iff `profit < 0`, else `0` (1,870 rows = 1,870 rows with `profit < 0`; 0 mismatches; 65 rows have profit = 0 and flag 0) |
| `discount_tier` | String | — | Grouping / RLS-independent | `0% No Discount` (4798 rows), `1-19% Safe` (146), `20-29% Caution` (3657), `30%+ Profit-Leak Risk` (1392) |

### 2.2 `dim_date` — marked date table (`dataCategory = Time`, date column `date`)

| Column | Data type | Format | Key / role | Description / domain |
|---|---|---|---|---|
| `date_key` | Int64 | `0` | Primary key (also `date` key column) | `yyyyMMdd`, unique across 1,236 rows |
| `date` | DateTime | `General Date` | **Model date column** | 2015-01-03 → 2018-12-30; used by time-intelligence measures |
| `year` | Int64 | `0` | Attribute | 2015, 2016, 2017, 2018 |
| `quarter` | String | — | Attribute | `Q1`–`Q4` |
| `month_num` | Int64 | `0` | Sort key for `month_name` | 1–12 |
| `month_name` | String | — | Attribute | `Jan`–`Dec` |
| `year_month` | String | — | Axis attribute | `YYYY-MM` (e.g. `2018-12`), 48 values |

### 2.3 `dim_customer`

| Column | Data type | Format | Key / role | Description / domain |
|---|---|---|---|---|
| `customer_key` | Int64 | `0` | Primary key | Surrogate, unique across 793 rows, deterministic order by `customer_id` |
| `customer_id` | String | — | Natural key | Business customer code; 793 distinct |
| `customer_name` | String | — | Attribute | Customer display name |
| `segment` | String | — | Attribute / slicer | 3 segments: Consumer, Corporate, Home Office |

### 2.4 `dim_product`

| Column | Data type | Format | Key / role | Description / domain |
|---|---|---|---|---|
| `product_key` | Int64 | `0` | Primary key | Surrogate, unique across 1,862 rows |
| `product_id` | String | — | Natural key | Business product code; 1,862 distinct |
| `product_name` | String | — | Attribute | 1,818 distinct names (some IDs share a name) |
| `category` | String | — | Attribute / slicer | Furniture · Office Supplies · Technology |
| `sub_category` | String | — | Attribute | 17 sub-categories (e.g. Tables, Bookcases, Supplies, Machines, Binders, Chairs …) |

### 2.5 `dim_region`

| Column | Data type | Format | Key / role | Description / domain |
|---|---|---|---|---|
| `region_key` | Int64 | `0` | Primary key | Surrogate, unique across 632 rows |
| `country` | String | — | Attribute | 1 value: United States |
| `region` | String | — | Attribute / **RLS filter column** | Central · East · South · West (used by role `Region_East_Only`) |
| `state` | String | — | Attribute / map location | 49 states |
| `city` | String | — | Attribute | 531 cities |
| `postal_code` | String | — | Attribute | Postal code (text, preserves leading zeros) |

### 2.6 `agg_discount_profit_leak`

| Column | Data type | Format | Key / role | Description / domain |
|---|---|---|---|---|
| `discount_tier` | String | — | PK / grouping | 4 tiers (same values as `fact_sales[discount_tier]`) |
| `orders` | Int64 | `0` | Summary | **Fact row count** (line items), total 9,993 — not distinct orders |
| `total_sales` | Double | — | Summary | Sum of sales rounded to 2 dp; total $2,296,919.49 |
| `total_profit` | Double | — | Summary | Sum of profit rounded to 2 dp; total $286,409.08 |
| `margin_pct` | Double | — | Summary (percentage points) | `total_profit / total_sales × 100` rounded to 2 dp (e.g. `-37.34` = -37.34%) |
| `loss_orders` | Int64 | `0` | Summary | Sum of `is_loss_order` (loss-making line items); total 1,870 |

> `agg_discount_profit_leak` reconciles exactly to `fact_sales` for all 4 tiers (to 2 dp) and has **no relationships** in the model — it is a standalone summary table.

---

## 3. Relationships (4, all active, single-direction, many-to-one)

| # | Name (model) | From (many) | To (one) | Filter direction | Integrity |
|---:|---|---|---|---|---|
| 1 | `fact_sales_order_date_dim_date` | `fact_sales[order_date_key]` | `dim_date[date_key]` | OneDirection | 0 unmatched |
| 2 | `fact_sales_customer_dim_customer` | `fact_sales[customer_key]` | `dim_customer[customer_key]` | OneDirection | 0 unmatched |
| 3 | `fact_sales_product_dim_product` | `fact_sales[product_key]` | `dim_product[product_key]` | OneDirection | 0 unmatched |
| 4 | `fact_sales_region_dim_region` | `fact_sales[region_key]` | `dim_region[region_key]` | OneDirection | 0 unmatched non-blank; 11 fact rows blank `region_key` |

No snowflake dimensions, no inactive relationships, no bidirectional filters.

---

## 4. Measures (14, all on `fact_sales`)

### 4.1 Display folder `Profit-Leak KPIs` (11)

| Measure | Format | DAX expression | Verified total (unfiltered) |
|---|---|---|---:|
| Total Sales | `$#,##0.00` | `SUM(fact_sales[sales])` | $2,296,919.49 |
| Total Profit | `$#,##0.00` | `SUM(fact_sales[profit])` | $286,409.08 |
| Profit Margin % | `0.00%` | `DIVIDE([Total Profit], [Total Sales])` | 12.47% |
| High-Risk Discount Loss $ | `$#,##0.00` | `CALCULATE([Total Profit], fact_sales[discount_tier] = "30%+ Profit-Leak Risk")` | -$135,364.00 |
| Loss Orders | `#,##0` | `SUM(fact_sales[is_loss_order])` | 1,870 |
| Loss Orders (Distinct) | `#,##0` | `CALCULATE(DISTINCTCOUNT(fact_sales[order_id]), fact_sales[is_loss_order] = 1)` | 1,318 |
| Total Orders | `#,##0` | `DISTINCTCOUNT(fact_sales[order_id])` | 5,009 |
| Loss Line % | `0.00%` | `DIVIDE([Loss Orders], COUNTROWS(fact_sales))` | 18.71% |
| Loss Orders % (Distinct) | `0.00%` | `DIVIDE([Loss Orders (Distinct)], [Total Orders])` | 26.31% |
| Avg Discount | `0.00%` | `AVERAGE(fact_sales[discount])` | 15.62% |
| Loss Line Count | `#,##0` | `CALCULATE(COUNTROWS(fact_sales), fact_sales[profit] < 0)` | 1,870 |

### 4.2 Display folder `03 Time Intelligence` (3)

| Measure | Format | DAX expression | Verified values |
|---|---|---|---:|
| YTD Sales | `$#,##0.00` | `TOTALYTD([Total Sales], dim_date[date])` | 2018 year-end $733,215.26 (full-year = year Total Sales) |
| Prior Year Sales | `$#,##0.00` | `CALCULATE([Total Sales], SAMEPERIODLASTYEAR(dim_date[date]))` | 2018 $609,205.60 · 2017 $470,532.51 · 2016 $483,966.13 · 2015 blank |
| YoY Sales Growth % | `0.00%` | `DIVIDE([Total Sales] - [Prior Year Sales], [Prior Year Sales], 0)` | 2016 -2.78% · 2017 +29.47% · 2018 +20.36% · 2015 0 |

> Time-intelligence behaviour depends on the **date table mark** (`dim_date`, `dataCategory = Time`, date column `date`), which was applied on 2026-12-29. Avoid showing the time-intelligence measures on a grand total with no date filter (`YTD Sales` returns the latest year; `Prior Year Sales` sums all shifted years currently in scope).

---

## 5. Security roles (RLS)

| Role | Model permission | Table permission | Filter expression | Members (live) |
|---|---|---|---|---:|
| `Region_East_Only` | Read | `dim_region` (Metadata: Read) | `dim_region[region] = "East"` | 0 (assign users/groups in Fabric) |

- Effective RLS (from `GetEffectivePermissions`): `TablesWithRLS = ["dim_region"]`; `TablesWithoutRLS = ["agg_discount_profit_leak", "dim_customer", "dim_date", "dim_product", "fact_sales"]`.
- Verified via role impersonation: Total Sales `$669,570.50`, Total Profit `$89,289.86`, Profit Margin `13.34%`, Loss Orders `552`, High-Risk Discount Loss `-$42,076.55`; visible regions = `East` only (14 states / 120 region rows / 108 cities).
- Because the relationship is single-direction `dim_region → fact_sales`, the `dim_region` filter propagates to fact measures without needing filters on other tables.

---

## 6. Regenerating this dictionary

Run these MCP calls against the connected Fabric model (the MCP server is configured in `opencode.json` with `--start --accept-eula` and `POWERBI_MCP_ENABLE_BROKER=0`):

```text
connection_operations(ListConnections)            → confirm Fabric-retail-medallion-fabric-sm_retail_gold
table_operations(List / Get {name})               → tables, columns list, measures list, partition source, dataCategory
column_operations(List)                           → column names, data types, format strings, summarizeBy
measure_operations(Get {name, tableName})         → expressions, format strings, display folders, descriptions, state
relationship_operations(List)                     → 4 relationships (cardinality, cross-filter, active)
security_role_operations(List / GetPermissions / GetEffectivePermissions) → role + table filter
dax_query_operations(Execute)                     → row counts, domains, verified totals
```
