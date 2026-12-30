# Retail Medallion Analytics — Discount Profit-Leak Intelligence

**Microsoft Fabric (Lakehouse + Direct Lake) · Power BI semantic model · DAX · PySpark · Row-level security**

![Microsoft Fabric](https://img.shields.io/badge/Microsoft-Fabric-1A1A1F?style=flat-square)
![Power BI](https://img.shields.io/badge/Power_BI-Direct_Lake-F2B134?style=flat-square)
![DAX](https://img.shields.io/badge/DAX-14_Measures-10B981?style=flat-square)
![PySpark](https://img.shields.io/badge/PySpark-Medallion-F2B134?style=flat-square)
![Verified](https://img.shields.io/badge/KPIs-Verified_live-10B981?style=flat-square)

An end-to-end **Microsoft Fabric medallion pipeline + Power BI semantic model** that answers a real retail question:
> *Which discount practices leak profit, where does the leakage concentrate, and what guardrail would recover it?*

Every number in this repository was executed **live against `sm_retail_gold`** on **2026-12-29** via the Power BI Modeling MCP + DAX. Nothing is hand-typed or estimated.

---

## Headline results (verified live)

| KPI | Verified value |
|---|---:|
| **Total Sales** | **$2,296,919.49** ($2.30M) |
| **Total Profit** | **$286,409.08** ($286.4K) |
| **Profit Margin %** | **12.47%** |
| **High-Risk Discount Loss** (30%+ tier profit) | **-$135,364.00** (-$135.4K) |
| Loss-making line items (`is_loss_order = 1`) | **1,870** of 9,993 rows (18.71%) |
| Distinct orders with ≥ 1 loss line | **1,318** of 5,009 (26.31%) |
| 30%+ tier loss lines | **1,347 of 1,392 = 96.77%** |
| 30%+ tier share of full-price profit erased | **42.17%** ($135,364 / $320,988) |
| Sales growth (YoY) | 2016 **-2.78%** · 2017 **+29.47%** · 2018 **+20.36%** |

### Where the leak lives

| Discount tier | Total Sales | Total Profit | Margin | Loss lines | Avg discount |
|---|---:|---:|---:|---:|---:|
| **30%+ Profit-Leak Risk** | $362,488.78 | **-$135,364.00** | **-37.34%** | **1,347** | 58.35% |
| 20-29% Caution | $764,594.37 | $90,337.31 | 11.82% | 502 | 20.00% |
| 1-19% Safe | $81,927.87 | $10,448.17 | 12.75% | 21 | 11.78% |
| 0% No Discount | $1,087,908.47 | $320,987.60 | 29.51% | 0 | 0.00% |
| **Total** | **$2,296,919.49** | **$286,409.08** | **12.47%** | **1,870** | 15.62% |

**Worst states (Total Profit):** Texas `-$25,729.36` · Ohio `-$16,959.32` · Pennsylvania `-$15,559.96` · Illinois `-$12,607.89` · North Carolina `-$7,490.91`

**Worst sub-categories (Total Profit):** Tables `-$17,725.48` · Bookcases `-$3,472.56` · Supplies `-$1,189.10` — **only 3 of 17 sub-categories lose money**.

**Recommendation (data-backed):** cap discounts above **25%** without manager approval. The 30%+ tier loses **$135,364** (96.77% of its line items are unprofitable), equal to **42.2%** of the profit earned at 0% discount, while the 20-29% tier still earns a **+$90,337** profit at 11.82% margin.

Full verification, caveats and DAX: [`docs/verified_kpis.md`](./docs/verified_kpis.md).

---

## Architecture

### Medallion pipeline → semantic model → report

```mermaid
flowchart LR
    SRC["Source CSVs<br/>Files/raw/retail/*.csv"]

    subgraph BRONZE["Bronze · l_bronze"]
        B["bronze_* Delta tables<br/>schema-on-read + audit cols<br/>(_ingested_at · _source_file)"]
    end

    subgraph SILVER["Silver · lh_silver"]
        DQ{"Row-level<br/>DQ rules"}
        Q["quarantine_sales<br/>dq_rules_failed + quarantined_at"]
        S["Clean star schema<br/>dim_date · dim_customer<br/>dim_product · dim_region<br/>fact_sales"]
    end

    subgraph GOLD["Gold · lh_gold"]
        G["dim_* + fact_sales<br/>+ agg_discount_profit_leak"]
    end

    subgraph MODEL["Semantic model · sm_retail_gold · Direct Lake"]
        M["6 tables · 42 columns<br/>4 relationships · 14 DAX measures<br/>marked date table · RLS role"]
    end

    subgraph REPORT["Power BI report · dark gold theme"]
        P1["Page 1 · Executive<br/>Profit-Leak Overview"]
        P2["Page 2 · Root Cause<br/>& Action Plan"]
    end

    SRC -->|"01_bronze_ingest"| B
    B -->|"02_silver_dq_quarantine"| DQ
    DQ -->|"fatal failures"| Q
    DQ -->|"valid rows"| S
    S -->|"03_gold_star_schema"| G
    G -->|"Direct Lake (no import)"| M
    M --> P1
    M --> P2
```

### Star schema (`sm_retail_gold`)

```mermaid
erDiagram
    dim_date ||--o{ fact_sales : "order_date_key to date_key"
    dim_customer ||--o{ fact_sales : "customer_key"
    dim_product ||--o{ fact_sales : "product_key"
    dim_region ||--o{ fact_sales : "region_key"

    dim_date {
        int date_key PK
        date date
        int year
        string quarter
        int month_num
        string month_name
        string year_month
    }
    dim_customer {
        int customer_key PK
        string customer_id
        string customer_name
        string segment
    }
    dim_product {
        int product_key PK
        string product_id
        string product_name
        string category
        string sub_category
    }
    dim_region {
        int region_key PK
        string country
        string region
        string state
        string city
        string postal_code
    }
    fact_sales {
        string order_id
        int order_date_key FK
        int customer_key FK
        int product_key FK
        int region_key FK
        string ship_mode
        int ship_days
        double sales
        int quantity
        double discount
        double profit
        double profit_margin_pct
        int is_loss_order
        string discount_tier
    }
```

`agg_discount_profit_leak` (4 rows: one per `discount_tier`) is a standalone roll-up of `fact_sales`; it reconciles to the cent and is intentionally **not** related to dimensions.

---

## What was built

| Layer | Asset | Details |
|---|---|---|
| **Bronze** | `l_bronze.dbo.bronze_*` | Raw CSVs landed as Delta with `_ingested_at` / `_source_file` audit columns — `notebooks/01_bronze_ingest.py` |
| **Silver** | `lh_silver` | Header normalisation, type casting, DQ rule engine → `quarantine_sales` vs clean star schema (dims + `fact_sales`), derived flags (`profit_margin_pct`, `is_loss_order`, `discount_tier`) — `notebooks/02_silver_dq_quarantine.py` |
| **Gold** | `lh_gold` | Direct Lake source published from silver + `agg_discount_profit_leak` (2-dp rounding) — `notebooks/03_gold_star_schema.py` |
| **Validation** | `notebooks/04_validate_gold.py` | Row counts, key uniqueness, unmatched keys, agg-vs-fact reconciliation, baseline KPI assertions |
| **Model** | `sm_retail_gold` | 6 tables · 42 columns · **4 relationships** (*:1, single cross-filter) · **14 DAX measures** in 2 display folders · **`dim_date` marked date table** · **RLS role `Region_East_Only`** |
| **Report** | 2 pages + theme — **delivered `.pbip`** | [`report/sm_retail_gold_dashboard.pbip`](./report/sm_retail_gold_dashboard.pbip) + `sm_retail_gold_dashboard.Report/` — **21 visuals** on 2 pages (15 + 6), live-bound to `sm_retail_gold` via `definition.pbir`; dark theme `#111113` / `#1A1A1F` / gold `#F2B134` / loss red `#EF4444` / positive `#10B981`. PBIR validated with Microsoft `powerbi-report-author` CLI: **0 errors / 0 warnings** (2026-12-30). Spec: [`report/PBIP_DASHBOARD_SPEC.md`](./report/PBIP_DASHBOARD_SPEC.md) |
| **Docs** | Verified KPIs, data dictionary, model guide | [`docs/verified_kpis.md`](./docs/verified_kpis.md) · [`docs/data_dictionary.md`](./docs/data_dictionary.md) · [`docs/README.md`](./docs/README.md) |

### DAX measure library (14, all on `fact_sales`)

| Display folder | Measures |
|---|---|
| `Profit-Leak KPIs` (11) | `Total Sales` · `Total Profit` · `Profit Margin %` · `High-Risk Discount Loss $` · `Loss Orders` · `Loss Orders (Distinct)` · `Total Orders` · `Loss Line %` · `Loss Orders % (Distinct)` · `Avg Discount` · `Loss Line Count` |
| `03 Time Intelligence` (3) | `YTD Sales = TOTALYTD([Total Sales], dim_date[date])` · `Prior Year Sales = CALCULATE([Total Sales], SAMEPERIODLASTYEAR(dim_date[date]))` · `YoY Sales Growth % = DIVIDE([Total Sales] - [Prior Year Sales], [Prior Year Sales], 0)` |

### Governance highlights

- **Row-level security:** role `Region_East_Only` with `dim_region[region] = "East"`. Verified via DAX role impersonation: Sales **$669,570.50** (vs $2,296,919.49 admin), Profit **$89,289.86**, Loss Orders **552**, visible regions = `East` only (14 states / 108 cities).
- **Date table:** `dim_date` marked as model date table (`dataCategory = Time`, column `dim_date[date]`), enabling verified time intelligence (`2018 YoY +20.36%`).
- **Model hygiene:** every relationship many-to-one/single-direction; 1,236/1,236 date keys, 793/793 customer keys, 1,862/1,862 product keys, 632/632 region keys unique; 0 unmatched fact keys on date/customer/product; 11 fact rows have a blank `region_key` (exposed, not hidden).
- **Semantics documented honestly:** `Loss Orders` / `agg.loss_orders` count **line items**, not distinct orders (1,870 vs 1,318 distinct loss orders; `agg.orders` = 9,993 rows vs 5,009 distinct orders) — both `Loss Orders (Distinct)` and `Loss Orders % (Distinct)` measures cover the distinction.

---

## Repository structure

```
retail-medallion-fabric/
├─ README.md                          ← this recruiter-ready overview
├─ docs/
│  ├─ README.md                       ← semantic-model & pipeline guide
│  ├─ verified_kpis.md                ← live DAX verification, audit trail, caveats, re-runnable queries
│  └─ data_dictionary.md              ← schema auto-extracted from sm_retail_gold via MCP
├─ report/
│  ├─ sm_retail_gold_dashboard.pbip   ← Power BI Project (report definition, live-bound to sm_retail_gold)
│  ├─ sm_retail_gold_dashboard.Report/ ← PBIR: 2 pages, 21 visuals, registered custom theme (open in Desktop)
│  ├─ executive_dark_theme.json       ← Power BI report theme (also registered inside the .Report)
│  ├─ PBIP_DASHBOARD_SPEC.md          ← exact 2-page layout, field wells, formatting, acceptance tests
│  └─ tools/build_pbip.py             ← generator that (re)writes the PBIR report from the spec
└─ notebooks/
   ├─ 01_bronze_ingest.py             ← raw CSV → Delta in l_bronze
   ├─ 02_silver_dq_quarantine.py      ← DQ rules → quarantine_sales + clean silver star schema
   ├─ 03_gold_star_schema.py          ← publish gold tables + agg_discount_profit_leak
   └─ 04_validate_gold.py             ← reconciliation & baseline assertions
```

---

## Report design

| Page | Purpose | Key visuals |
|---|---|---|
| **1 · Executive Profit-Leak Overview** | Answer *how much profit is leaking, and at which discount level?* | 4 KPI cards · Year / Region / Category / Discount Tier slicers · Total Profit by discount tier (bar) · Loss Orders by discount tier (column) · Sales vs Profit by `year_month` (line) · Category → Sub-Category matrix |
| **2 · Root Cause & Action Plan** | Answer *where is the leak concentrated and what do we do about it?* | Worst 10 states by Total Profit (bar; legacy filled map is deprecated, swap-in note in spec) · Avg Discount vs Profit scatter (bubble = Sales, colour = Category, Y=0 reference line) · Top 10 loss-making products (filter Total Profit < 0 + Bottom 10 by Total Profit) · Recommendation callout (cap discounts >25% without approval) |

- **Delivered report project:** [`report/sm_retail_gold_dashboard.pbip`](./report/sm_retail_gold_dashboard.pbip) → `sm_retail_gold_dashboard.Report/` (PBIR report 3.3.0, page 2.1.0, visualContainer 2.9.0). Page 1 has 4 KPI cards, 4 dropdown slicers, 3 charts, the Category → Sub-Category matrix (sub-category collapsed by default, expandable) and the RLS footer; Page 2 has the worst-states bar, the discount-vs-profit bubble scatter, the Top-10 loss-product table and the recommendation callout. `definition.pbir` binds the report to workspace `retail-medallion-fabric` / model `sm_retail_gold` (Direct Lake, no local model copy).
- **Validation & current limits:** `powerbi-report-author validate` → **0 errors / 0 warnings**; custom checks confirm unique 20-hex visual/filter ids, every binding exists in the live model, no overlapping visuals and UTF-8 (no BOM). Power BI Desktop is not installed on the authoring machine, so open the `.pbip` in Desktop or publish it to the workspace to run the value-level acceptance tests in the spec §5. RLS role `Region_East_Only` has **0 assigned members** — assign users in Fabric → model → Security.
- **Theme:** [`report/executive_dark_theme.json`](./report/executive_dark_theme.json) — background `#111113`, card `#1A1A1F`, text `#F4F4F5`, gold accent `#F2B134`, loss red `#EF4444`, positive emerald `#10B981`, Segoe UI. Registered inside the report via `report.json` → `themeCollection.customTheme`.
- **Build spec:** [`report/PBIP_DASHBOARD_SPEC.md`](./report/PBIP_DASHBOARD_SPEC.md) (exact X/Y/W/H coordinates on a 1280×720 canvas, field wells, conditional colours, verified expected values, RLS test steps, accessibility checklist).
- **Top 10 loss products (verified model output):** 297 of 1,818 product names are loss-making; the #1 loss product is *Cubify CubeX 3D Printer Double Head Print* at `-$8,879.97`, followed by *Lexmark MX611dhe Monochrome Laser Printer* (`-$4,589.97`) and *Cubify CubeX 3D Printer Triple Head Print* (`-$3,839.99`).

---

## Data quality findings (and how they are handled)

| Finding | Impact | Handling |
|---|---|---|
| Model initially had **0 relationships, 0 measures** | Dimension slicers did not filter fact; visuals showed grand totals | Created 4 star-schema relationships + `Calculate` refresh; created 14 measures; re-verified filter propagation live |
| 11 fact rows (6 orders, $8,929.37 sales, $2,244.98 profit) have **blank `region_key`** | They appear blank on state/region visuals | Preserved in facts (totals reconcile), flagged as DQ warning in silver; recommended Unknown member (`region_key = -1`) or source fix |
| Loss counts are **line-item** granularity | "Loss Orders 1,870" vs 1,318 distinct orders | Documented; added distinct-order measures and % measures; recommendation wording uses "line items" |
| 7 duplicate `(order_id, product_key)` rows | 9,993 fact rows vs 9,986 unique combinations | Kept (could be legitimate multi-line items); exact-duplicate raw rows removed in silver; decision documented for business sign-off |
| `dim_date` has only 1,236 observed order dates (2015-01-03 → 2018-12-30) | Time intelligence is fragile if a full calendar is expected | Marked as date table for verified time intel; full contiguous 2015–2018 calendar recommended as next hardening step |
| `profit_margin_pct` / `margin_pct` stored in **percentage points** (29.51 = 29.51%) | Mixing with `%`-formatted DAX can mislead | Report uses `Profit Margin % = DIVIDE([Total Profit], [Total Sales])` formatted `0.00%` |
| `agg_discount_profit_leak` has no relationships | Cannot slice it by dimensions | Used only as a standalone summary; exact reconciliation to `fact_sales` verified (all 4 tiers) |

Full findings table: [`docs/verified_kpis.md §7`](./docs/verified_kpis.md).

---

## Verify it yourself

Connection: Fabric XMLA endpoint `powerbi://api.powerbi.com/v1.0/myorg/retail-medallion-fabric` → model `sm_retail_gold` (workspace `retail-medallion-fabric`). MCP config uses `@microsoft/powerbi-modeling-mcp --start --accept-eula` with `POWERBI_MCP_ENABLE_BROKER=0` (browser sign-in).

Quick checks (copy/paste into DAX Query View or the MCP `dax_query_operations`):

```dax
EVALUATE ROW(
    "Total Sales", [Total Sales],
    "Total Profit", [Total Profit],
    "Profit Margin %", [Profit Margin %],
    "High-Risk Discount Loss $", [High-Risk Discount Loss $],
    "Loss Orders", [Loss Orders],
    "Loss Orders (Distinct)", [Loss Orders (Distinct)]
)
```

```dax
EVALUATE
SUMMARIZECOLUMNS(
    dim_date[year],
    "Sales", [Total Sales],
    "YTD Sales", [YTD Sales],
    "Prior Year Sales", [Prior Year Sales],
    "YoY Sales Growth %", [YoY Sales Growth %]
)
ORDER BY dim_date[year] ASC
```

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

Model inventory checklist: `relationship_operations(List)` → 4 · `measure_operations(List)` → 14 · `security_role_operations(List)` → 1 (`Region_East_Only`) · `table_operations(Get "dim_date")` → `dataCategory = Time`.

---

## Documentation index

| Document | What it covers |
|---|---|
| [`docs/verified_kpis.md`](./docs/verified_kpis.md) | Live verification transcript: model inventory, relationships & key integrity, headline KPIs, tier analysis, top/bottom lists, time intelligence, RLS impersonation results, discrepancy log, re-runnable DAX |
| [`docs/data_dictionary.md`](./docs/data_dictionary.md) | Auto-extracted schema from MCP: every table, column, data type, format, key, relationship, measure expression, RLS role and data domain |
| [`docs/README.md`](./docs/README.md) | Semantic-model & pipeline engineer guide (objects, post-fix proofs, notebook notes, caveats) |
| [`report/sm_retail_gold_dashboard.pbip`](./report/sm_retail_gold_dashboard.pbip) | Delivered Power BI Project — 2 pages / 21 visuals, live-bound to `sm_retail_gold` (open in Power BI Desktop) |
| [`report/PBIP_DASHBOARD_SPEC.md`](./report/PBIP_DASHBOARD_SPEC.md) | Pixel-precise 2-page dashboard specification (as-built coordinates), map swap note, acceptance tests |
| [`report/executive_dark_theme.json`](./report/executive_dark_theme.json) | Power BI dark/gold theme file (registered in the report) |

---

*Verified snapshot: 2026-12-29 (UTC) · Data coverage: 2015-01-03 → 2018-12-30 · Source: Superstore-style retail order extract · All figures in USD.*
