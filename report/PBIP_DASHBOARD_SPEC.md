# PBIP Dashboard Spec — `sm_retail_gold`

Two-page Power BI report for the `retail-medallion-fabric` workspace.
**Model:** `sm_retail_gold` (Direct Lake, 6 tables, 4 relationships, 14 measures, date table `dim_date`, RLS role `Region_East_Only`).
**Canvas:** 1280 × 720 px (16:9), Custom page background `#111113`.
**Theme:** [`report/executive_dark_theme.json`](./executive_dark_theme.json) — already registered inside the project (`report.json` → `themeCollection.customTheme` + `StaticResources/RegisteredResources/executive_dark_theme.json`).
**Implemented project:** [`report/sm_retail_gold_dashboard.pbip`](./sm_retail_gold_dashboard.pbip) → `sm_retail_gold_dashboard.Report/` (hand-authored PBIR: report schema 3.3.0, page 2.1.0, visualContainer 2.9.0). It is bound to the live model through `definition.pbir` (`byConnection.connectionString` → workspace `retail-medallion-fabric`, model `sm_retail_gold`, `semanticModelId=846fdec1-c246-4b24-9615-951a304b9a51`).
**Authoring note:** the report was built without Power BI Desktop on the authoring machine and verified with Microsoft `powerbi-report-author` CLI v0.5.0 (`validate`: 0 errors / 0 warnings; `preview-pages` / `preview-visuals` / `preview-filters` / `preview-themes`) plus custom checks (unique 20-hex visual/filter ids, every field/measure exists in the live model, rectangles inside 1280×720 and non-overlapping, UTF-8 without BOM). Open the `.pbip` in Power BI Desktop (signed in to Fabric) or publish it to `retail-medallion-fabric` and run the §5 acceptance tests to confirm rendering.
**Verified snapshot:** 2026-12-29 — every expected value below was read live from `sm_retail_gold` (see [`docs/verified_kpis.md`](../docs/verified_kpis.md)).

> All visuals bind to **model measures** in `fact_sales` — never re-create SUM aggregations on raw columns. Folder names: `Profit-Leak KPIs` (11 measures) and `03 Time Intelligence` (3 measures). The `.pbip` contains only the report definition (live connection); the semantic model stays in Fabric.

---

## 0. Theme & canvas (already applied in the `.pbip`)

1. **Theme:** `report/executive_dark_theme.json` is registered in `definition/report.json` (`themeCollection.customTheme`, type `RegisteredResources`) and copied to `StaticResources/RegisteredResources/executive_dark_theme.json`. Its internal `name` is `executive_dark_theme.json` — it must match the registered file name or Power BI silently skips the theme. `$schema` points at the published report-theme JSON schema (`reportThemeSchema-2.143.json`). The scaffold's `Fluent2-CY26SU10` base theme stays as `baseTheme` (dark-neutral, Segoe UI).
2. **Canvas:** both pages are `1280 × 720`, `displayOption: FitToPage`, page background `#111113` via `page.json → objects.background[0].properties.color`.
3. **Palette:** Background `#111113` · Card/visual `#1A1A1F` · Header row `#22222A` · Border/grid `#2A2A33` · Text `#F4F4F5` · Muted text `#A1A1AA` · Accent Gold `#F2B134` · Loss Red `#EF4444` · Positive Emerald `#10B981` · Neutral bar `#71717A` · Font **Segoe UI** (Semibold for headings/values).
4. **Chrome:** every visual carries explicit `visualContainerObjects` (title text/font/size, background `#1A1A1F`, border `#2A2A33` radius 8, `padding` in px, `visualHeader.show = false`) so the formatting does not depend on the base theme. Text boxes are transparent with no border; the Page 2 callout is the only card-styled text box (gold 1.5px border).
5. **In Power BI Desktop** the theme can still be swapped from **View → Themes → Browse for themes**; if you do, re-check the custom theme name rule above.

**Conditional colour rules used on both pages**

| Situation | Colour |
|---|---|
| Negative profit / loss value / 30%+ tier bar & column | `#EF4444` (Loss Red) |
| Positive profit, safe tiers, positive margin | `#10B981` (Positive Emerald) |
| Primary accent, selected slicer value, warning / neutral emphasis | `#F2B134` (Gold) |
| 0% No Discount / regular bars when not using conditional rules | `#F2B134` |
| Axis labels, card titles | `#A1A1AA` |

---

## 1. Page 1 — `Executive Profit-Leak Overview`

### Wireframe

```
+------------------------------------------------------------------------------+
| Executive Profit-Leak Overview                 retail-medallion-fabric      |
| Retail discount leakage & margin control · FY2015–FY2018                    |
|                                                                              |
| [ Total Sales ] [ Total Profit ] [ Profit Margin % ] [ High-Risk Disc. Loss ]|
| [ Year v ]      [ Region v ]     [ Category v ]       [ Discount Tier v ]    |
|                                                                              |
| [ Bar: Total Profit by tier ] [ Col: Loss Orders by tier ] [ Line: Sales vs  |
|                                                                  Profit ]    |
| [ Matrix: Category > Sub-Category  ×  Sales | Profit | Margin % | Loss Orders ] |
+------------------------------------------------------------------------------+
```

### Visual layout (exact px on 1280×720 — as implemented in the `.pbip`)

| ID (folder `…Visual`) | Visual type | X | Y | W | H | Field wells | Formatting notes |
|---|---|---|---:|---:|---:|---:|---|---|
| P1-01 `P1_01_Header` | Text box (title + subtitle) | 24 | 8 | 800 | 66 | Paragraph 1: **Executive Profit-Leak Overview** · Paragraph 2: `Retail discount leakage & margin control · FY2015–FY2018 · Source: sm_retail_gold` | Segoe UI Semibold 22pt `#F4F4F5`; Segoe UI 10pt `#A1A1AA`; transparent background, no border (title + subtitle merged into one header text box) |
| P1-01R `P1_01R_Tag` | Text box (workspace tag) | 936 | 22 | 320 | 34 | `retail-medallion-fabric · sm_retail_gold` | Segoe UI 9pt `#A1A1AA`, right-aligned, transparent |
| P1-03 `P1_03_Card_Total_Sales` | Card (`cardVisual`, modern) | 24 | 76 | 296 | 108 | Data: `[Total Sales]` | Title `Total Sales` (10pt `#A1A1AA`, top-left); value 28pt Semibold `#F4F4F5`; display units Millions, 2 decimals → **$2.30M**; card bg `#1A1A1F`, border `#2A2A33`, radius 8; built-in label hidden |
| P1-04 `P1_04_Card_Total_Profit` | Card | 336 | 76 | 296 | 108 | Data: `[Total Profit]` | Title `Total Profit`; display units Thousands, 1 decimal → **$286.4K**; value `#10B981` |
| P1-05 `P1_05_Card_Profit_Margin` | Card | 648 | 76 | 296 | 108 | Data: `[Profit Margin %]` | Title `Profit Margin %`; measure format `0.00%` → **12.47%**; value `#F4F4F5` |
| P1-06 `P1_06_Card_High_Risk_Loss` | Card | 960 | 76 | 296 | 108 | Data: `[High-Risk Discount Loss $]` | Title `High-Risk Discount Loss`; display units Thousands, 1 decimal → **-$135.4K**; value `#EF4444` |
| P1-07 `P1_07_Slicer_Year` | Slicer (dropdown) | 24 | 190 | 296 | 76 | Values: `dim_date[year]` | Header `Year` 9pt Semibold `#A1A1AA`; multi-select on, select-all checkbox off; item text 10pt `#F4F4F5`; border `#2A2A33` radius 4. Height raised from 48 → 76 px (dropdown header + one-line tile needs ≥ 60 px + padding) |
| P1-08 `P1_08_Slicer_Region` | Slicer (dropdown) | 336 | 190 | 296 | 76 | Values: `dim_region[region]` | Header `Region`; blank member is shown by the model if present |
| P1-09 `P1_09_Slicer_Category` | Slicer (dropdown) | 648 | 190 | 296 | 76 | Values: `dim_product[category]` | Header `Category` |
| P1-10 `P1_10_Slicer_Discount_Tier` | Slicer (dropdown) | 960 | 190 | 296 | 76 | Values: `fact_sales[discount_tier]` | Header `Discount Tier`; members: `0% No Discount`, `1-19% Safe`, `20-29% Caution`, `30%+ Profit-Leak Risk` |
| P1-11 `P1_11_Bar_Profit_by_Tier` | Clustered bar chart — **Total Profit by Discount Tier** | 24 | 272 | 402 | 198 | Y-axis (Category): `fact_sales[discount_tier]` · X-axis (Y): `[Total Profit]` | Title `Total Profit by Discount Tier`; sorted by `[Total Profit]` **descending** so 0% No Discount is at the top and the loss-making `30%+ Profit-Leak Risk` bar (worst) sits at the bottom; data labels on (measure format `$#,##0.00`: `$320,987.60` … `-$135,364.00`); conditional fill `[Total Profit] < 0` → `#EF4444`, else `#F2B134`; legend off; horizontal gridlines `#2A2A33` |
| P1-12 `P1_12_Column_Loss_Orders_by_Tier` | Clustered column chart — **Loss Orders by Discount Tier** | 442 | 272 | 392 | 198 | X-axis (Category): `fact_sales[discount_tier]` · Y-axis (Y): `[Loss Orders]` | Title `Loss Orders by Discount Tier`; sorted `[Loss Orders]` descending (1,347 → 502 → 21 → 0); data labels on (`#,##0`); conditional fill `[Loss Orders] ≥ 1000` → `#EF4444`, else `#71717A`; legend off |
| P1-13 `P1_13_Line_Sales_vs_Profit` | Line chart — **Sales vs Profit by Year-Month** | 850 | 272 | 406 | 198 | X-axis (Category): `dim_date[year_month]` · Y-axis (Y): `[Total Sales]`, `[Total Profit]` | Title `Sales vs Profit by Year-Month`; Sales line `#F2B134`, Profit line `#10B981`, width 2.5, markers off; legend top-center 8pt `#A1A1AA`; labels off; category axis `dim_date[year_month]` ascending; value-axis labels in thousands (`labelDisplayUnits 1000`); gridlines `#2A2A33` |
| P1-14 `P1_14_Matrix_Category_SubCategory` | Pivot table (matrix) — **Category → Sub-Category Profitability** | 24 | 476 | 1232 | 200 | Rows: `dim_product[category]` → `dim_product[sub_category]` · Values: `[Total Sales]`, `[Total Profit]`, `[Profit Margin %]`, `[Loss Orders]` | Title `Category → Sub-Category Profitability`; stepped layout; both levels pinned, **sub_category collapsed by default** (`isCollapsed`) — click `+` on a category to expand its sub-categories; row subtotals + grand total on; grid horizontal `#2A2A33`, vertical off; column headers bg `#22222A` 9pt Semibold; values right-aligned, display units Auto: Total Sales `$#,##0` (precision 0), Total Profit `$#,##0` (precision 0), Profit Margin % `0.00%`, Loss Orders `#,##0`; conditional font: `[Total Profit] < 0` → `#EF4444` else `#F4F4F5`, `[Loss Orders] ≥ 300` → `#EF4444`; `stylePreset = None` so the theme preset does not override the dark header |
| P1-15 `P1_15_Footer_RLS` | Text box (RLS footer) | 24 | 680 | 1232 | 34 | `RLS demo: Region_East_Only → East region only (Sales $669,570.50 vs $2,296,919.49 total).` | Segoe UI 8pt `#A1A1AA`, transparent |

**Spacing/margins:** 24 px outer left/right margins; 16 px gutters (cards/slicers at x = 24, 336, 648, 960; charts at x = 24, 442, 850 → 402 + 16 + 392 + 16 + 406 = 1232). The footer bottom is at 714 px (6 px safety inside the 720 px canvas).

**Visual ids / tab order:** every visual has a unique 20-hex `name` and ascending `z`/`tabOrder` (1000…15000) in visual order: P1-01 → P1-01R → P1-03…P1-06 → P1-07…P1-10 → P1-11…P1-14 → P1-15. Visual-level filters use separate md5-derived 20-hex ids.

### Expected default values (no slicer selection, all filters cleared)

| KPI card | Verified value |
|---|---:|
| Total Sales | **$2,296,919.49** → `$2.30M` |
| Total Profit | **$286,409.08** → `$286.4K` |
| Profit Margin % | **12.47%** |
| High-Risk Discount Loss $ | **-$135,364.00** → `-$135.4K` |

**Bar / column chart by discount tier (verified):**

| `discount_tier` | `[Total Profit]` | `[Loss Orders]` (line items) | Rows | Distinct orders |
|---|---:|---:|---:|---:|
| 30%+ Profit-Leak Risk | **-$135,364.00** | **1,347** | 1,392 | 1,020 |
| 20-29% Caution | $90,337.31 | 502 | 3,657 | 2,407 |
| 1-19% Safe | $10,448.17 | 21 | 146 | 140 |
| 0% No Discount | $320,987.60 | 0 | 4,798 | 2,644 |
| **Total** | **$286,409.08** | **1,870** | **9,993** | **5,009** |

**Line chart (verified year boundaries; monthly points are live in the model):**

| Year | `[Total Sales]` | `[Total Profit]` | Loss orders |
|---|---:|---:|---:|
| 2015 | $483,966.13 | $49,556.03 | 376 |
| 2016 | $470,532.51 | $61,618.60 | 397 |
| 2017 | $609,205.60 | $81,795.17 | 477 |
| 2018 | $733,215.26 | $93,439.27 | 620 |

**Matrix (category roll-up, verified; sub-category rows expand from the model):**

| Category | Total Sales | Total Profit | Profit Margin % | Loss Orders |
|---|---:|---:|---:|---:|
| Furniture | $741,718.42 | $18,463.33 | 2.49% | 713 |
| Office Supplies | $719,047.03 | $122,490.80 | 17.04% | 886 |
| Technology | $836,154.03 | $145,454.95 | 17.40% | 271 |

Only 3 of 17 sub-categories are net loss-making: **Tables** -$17,725.48 · **Bookcases** -$3,472.56 · **Supplies** -$1,189.10.

**Slicer behaviour (Edit interactions):**
- The `.pbip` keeps Power BI's default interactions: every slicer filters every visual on Page 1 (cards, charts and matrix). Example: Year = 2018 → Total Sales `$733,215.26`; Region = East → Total Sales `$669,570.50`, Total Profit `$89,289.86`, Loss Orders `552`.
- If the four KPI cards should stay at grand-total values while a Discount Tier is selected, open **Format → Edit interactions** in Desktop and set the P1-10 → P1-03…P1-06 interaction to **None**.

**Optional time-intelligence add-on (does not change the required layout):** add `[YoY Sales Growth %]`, `[YTD Sales]`, `[Prior Year Sales]` to the P1-13 line-chart **tooltips** (they are date-aware; with `dim_date[year_month]` on the axis the tooltip shows e.g. 2018-12 YoY `-13.58%`, YTD `$733,215.26`). Verified full-year YoY: 2016 `-2.78%`, 2017 `+29.47%`, 2018 `+20.36%`. Do **not** place them on a card without a date filter — at grand total `YTD Sales` shows the latest year only and `Prior Year Sales` sums all shifted years (see `verified_kpis.md §2.3`).

---

## 2. Page 2 — `Root Cause & Action Plan`

### Wireframe

```
+------------------------------------------------------------------------------+
| Root Cause & Action Plan                                                     |
| Where the leak concentrates — states, products, discount bands               |
|                                                                              |
| [ Bar: Worst States by Profit (map fallback) ] [ Scatter: Avg Discount vs   |
|   (Top 10 worst states, red/green)                Profit, bubble=Sales,      |
|                                                   legend=Category ]          |
| [ Top 10 Loss-Making Products table        ] [ Recommendation callout       |
|   (filter Total Profit < 0, sorted asc)      Cap discounts >25% w/o approval]|
+------------------------------------------------------------------------------+
```

### Visual layout (exact px on 1280×720 — as implemented in the `.pbip`)

| ID (folder `…Visual`) | Visual type | X | Y | W | H | Field wells | Formatting notes |
|---|---|---|---:|---:|---:|---:|---|---|
| P2-01 `P2_01_Header` | Text box (title + subtitle) | 24 | 8 | 860 | 66 | Paragraph 1: **Root Cause & Action Plan** · Paragraph 2: `Where the leak concentrates — states, products and discount bands` | Segoe UI Semibold 22pt `#F4F4F5`; Segoe UI 10pt `#A1A1AA`; transparent |
| P2-01R `P2_01R_Tag` | Text box (workspace tag) | 936 | 22 | 320 | 34 | `retail-medallion-fabric · sm_retail_gold` | Segoe UI 9pt `#A1A1AA`, right-aligned, transparent |
| P2-03 `P2_03_Bar_Worst_States` | **Clustered bar chart — "Worst States by Profit" (shipped bar fallback; see map note below)** | 24 | 76 | 608 | 300 | Y-axis (Category): `dim_region[state]` · X-axis (Y): `[Total Profit]` | Visual-level filter: **Top N = 10, Bottom** (`Direction 1`, ascending) by `[Total Profit]` written as a subquery TopN filter; sorted `[Total Profit]` ascending (worst state, Texas -$25,729.36, at the top); data labels on (`$#,##0.00`); conditional fill `[Total Profit] < 0` → `#EF4444`, else `#10B981`; legend off; title `Worst States by Profit`; value axis thousands; gridlines `#2A2A33` |
| P2-04 `P2_04_Scatter_Avg_Discount_vs_Profit` | **Scatter chart — Avg Discount vs Profit** | 648 | 76 | 608 | 300 | Details (Category): `dim_product[sub_category]` · Legend (Series): `dim_product[category]` · X: `[Avg Discount]` · Y: `[Total Profit]` · Size: `[Total Sales]` · Tooltips: `[Loss Orders]`, `[Total Sales]` | Title `Avg Discount vs Profit`; X-axis fixed 0 → 0.35 (`start 0D`, `end 0.35D`, title `Avg Discount`, 8pt `#A1A1AA`); Y-axis fixed -25000 → 25000 (title `Total Profit`, labels in thousands); Y = 0 reference line (`y1AxisReferenceLine`, dashed 1px `#A1A1AA`); bubble size multiplier 20, range scaling `magnitude`; bubble border `#111113` 1px; category labels off (decluttered; sub-category shows in tooltip); legend top-center 8pt `#A1A1AA`; series colours come from the theme `dataColors` (gold, emerald, blue) |
| P2-05 `P2_05_Table_Top10_Loss_Products` | **Table (`tableEx`) — Top 10 Loss-Making Products** | 24 | 384 | 772 | 312 | Values: `dim_product[product_name]` (Product), `dim_product[category]` (Category), `dim_product[sub_category]` (Sub-Category), `[Total Sales]` (Sales), `[Total Profit]` (Profit), `[Avg Discount]` (Avg Disc.), `[Loss Orders]` (Loss Orders) | Title `Top 10 Loss-Making Products`; **visual-level filters:** Advanced `[Total Profit] < 0` (`ComparisonKind 3`, literal `0D`) **and** Top N = 10 Bottom by `[Total Profit]` (subquery pattern); sorted `[Total Profit]` ascending; fixed column widths (`columnAdjustment: fixedWidth`, `autoSizeColumnWidth: false`): Product 268 · Category 84 · Sub-Category 86 · Sales 70 · Profit 76 · Avg Disc. 80 · Loss Orders 68 px (sum 732 px); column headers bg `#22222A` 9pt Semibold; grid horizontal `#2A2A33`, vertical off; values 9pt `#F4F4F5`, word-wrap on, row padding 1; Sales/Profit display units Auto precision 0 (`$11,100`, `-$8,880`), Avg Discount precision 2 (`53.33%`), Loss Orders precision 0; conditional font `[Total Profit] < 0` → `#EF4444`; `stylePreset = None` |
| P2-06 `P2_06_Callout_Recommendation` | **Text box / card — Recommendation callout** | 812 | 384 | 444 | 312 | Rich text (below) | Background `#1A1A1F`; border `#F2B134` 1.5 px, radius 8; inner padding 16 px (left 18); heading Segoe UI Semibold 12pt `#F2B134`; body Segoe UI 9.5pt `#F4F4F5`; loss figures bold `#EF4444`; `Guardrail:` bold `#F2B134`; bullets are rendered as `•  ` text prefixes (plain text runs, not HTML lists) so the wording stays identical in Desktop and in the PBIR |

**Map note — why P2-03 ships as a bar chart:** Microsoft's visual catalog marks the legacy `filledMap` / `map` visuals as **deprecated** (legacy Bing Maps), and the replacement `azureMap` needs Azure Maps enabled on the tenant and is not a simple diverging choropleth. The `.pbip` therefore ships the spec's bar fallback ("Worst States by Profit"). **To swap in a map in Power BI Desktop:** add an **Azure Maps** visual (or a Shape Map where enabled), set Location = `dim_region[state]` (region = United States), Colour saturation = `[Total Profit]`, tooltips `[Total Sales]`, `[Total Profit]`, `[Loss Orders]`, title `Profit by State`, diverging colours min `#EF4444` / centre `#F2B134` / max `#10B981`, dark map style, zoom controls off; then delete the `P2_03_Bar_Worst_States.Visual` folder. Note: the 11 fact rows with a blank `region_key` (6 orders, $8,929.37 sales, $2,244.98 profit) show as a blank location on a map and are not among the bottom-10 bars.

### Recommendation callout content (verified wording — use exactly)

> **Action: Cap discounts above 25% without manager approval**
>
> - The 30%+ tier loses **-$135,364.00** on **$362,488.78** sales (**-37.34%** margin).
> - **96.8%** of 30%+ discounted line items lose money (**1,347 of 1,392**) and the tier erases **42.2%** of full-price profit (**$320,987.60** at 0% discount).
> - Only **3 of 17** sub-categories are net loss-making: **Tables -$17,725.48**, **Bookcases -$3,472.56**, **Supplies -$1,189.10**.
> - Start with **Texas -$25,729.36**, **Ohio -$16,959.32**, **Pennsylvania -$15,559.96** — highest-loss states.
>
> **Guardrail:** 20-29% tier is still profitable (+$90,337.31 profit, 11.82% margin); 0% No Discount earns 29.51% margin.

### Verified data behind Page 2

**Worst 5 states by `[Total Profit]` (ascending):**

| Rank | State | Total Sales | Total Profit | Loss Orders | Rows |
|---:|---|---:|---:|---:|---:|
| 1 | Texas | $170,188.05 | **-$25,729.36** | 486 | 985 |
| 2 | Ohio | $77,976.76 | **-$16,959.32** | 208 | 468 |
| 3 | Pennsylvania | $116,511.91 | **-$15,559.96** | 278 | 587 |
| 4 | Illinois | $80,166.10 | **-$12,607.89** | 255 | 492 |
| 5 | North Carolina | $55,603.16 | **-$7,490.91** | 68 | 249 |

Note: 11 fact rows (6 orders, $8,929.37 sales, $2,244.98 profit) have a blank `region_key` → they appear as a blank location on the map / excluded from state bars. Disclose this in the map subtitle or tooltip if needed.

**Region roll-up (for cross-checking map/bars):**

| Region | Total Sales | Total Profit | Profit Margin % | Loss Orders |
|---|---:|---:|---:|---:|
| Central | $501,239.89 | $39,706.36 | 7.92% | 741 |
| South | $391,721.91 | $46,749.43 | 11.93% | 259 |
| East | $669,570.50 | $89,289.86 | 13.34% | 552 |
| West | $725,457.82 | $108,418.45 | 14.94% | 318 |
| (blank) | $8,929.37 | $2,244.98 | 25.14% | 0 |

**Scatter expected bubbles (17 sub-categories; 3 loss-making in red zone below Y = 0):**

| Sub-category | Category | Total Profit | Avg Discount | Avg-lines reference |
|---|---|---:|---:|---|
| Tables | Furniture | -$17,725.48 | 26.13% | 203 loss lines |
| Bookcases | Furniture | -$3,472.56 | 21.11% | 109 loss lines |
| Supplies | Office Supplies | -$1,189.10 | 7.68% | 33 loss lines |
| Machines | Technology | $3,384.76 | 30.61% | highest avg discount among top-5 by profit |

**Top 10 loss-making products (exactly what the table must show when sorted `Total Profit` ascending, filtered `< 0`):**

| # | Product | Category / Sub-Category | Total Sales | Total Profit | Avg Discount | Loss Orders |
|---:|---|---|---:|---:|---:|---:|
| 1 | Cubify CubeX 3D Printer Double Head Print | Technology / Machines | $11,099.96 | **-$8,879.97** | 53.33% | 2 |
| 2 | Lexmark MX611dhe Monochrome Laser Printer | Technology / Machines | $16,829.90 | **-$4,589.97** | 40.00% | 3 |
| 3 | Cubify CubeX 3D Printer Triple Head Print | Technology / Machines | $7,999.98 | **-$3,839.99** | 50.00% | 1 |
| 4 | Chromcraft Bull-Nose Wood Oval Conference Tables & Bases | Furniture / Tables | $9,917.64 | **-$2,876.12** | 28.00% | 4 |
| 5 | Bush Advantage Collection Racetrack Conference Table | Furniture / Tables | $9,544.73 | **-$1,934.40** | 35.00% | 6 |
| 6 | GBC DocuBind P400 Electric Binding System | Office Supplies / Binders | $17,965.07 | **-$1,878.17** | 45.00% | 3 |
| 7 | Cisco TelePresence System EX90 Videoconferencing Unit | Technology / Machines | $22,638.48 | **-$1,811.08** | 50.00% | 1 |
| 8 | Martin Yale Chadless Opener Electric Letter Opener | Office Supplies / Supplies | $16,656.20 | **-$1,299.18** | 10.00% | 3 |
| 9 | Balt Solid Wood Round Tables | Furniture / Tables | $6,518.75 | **-$1,201.06** | 20.00% | 2 |
| 10 | BoxOffice By Design Rectangular and Half-Moon Meeting Room Tables | Furniture / Tables | $1,706.25 | **-$1,148.44** | 48.33% | 3 |

Sanity check: **297 of 1,818 distinct product names** have a negative total profit — the `[Total Profit] < 0` filter is what guarantees a true "loss-making" list (without it the list would include profitable products ranked low).

### Page 2 interactions
- The `.pbip` keeps Power BI's default cross-filtering: clicking a state bar cross-filters P2-04 (scatter) and P2-05 (table); the table's visual-level filters (`Total Profit < 0`, Top N 10 Bottom by `Total Profit`) stay active and are re-evaluated inside the filtered state.
- Scatter bubble tooltip shows `dim_product[sub_category]`, `dim_product[category]`, `Avg Discount`, `Total Profit`, `Total Sales` and `Loss Orders`; no click-through action is defined.
- No page-2 slicers are required by spec; optional "Reset filters" bookmark button in header (Format → Buttons → Bookmark).

---

## 3. RLS demo & verification (enterprise governance)

- Model role **`Region_East_Only`** already exists in `sm_retail_gold`: table filter `dim_region[region] = "East"` on `dim_region` (propagates to `fact_sales` through the active relationship).
- **Test in Power BI service:** Workspace → semantic model `sm_retail_gold` → **Security** → add a test user / security group to `Region_East_Only` (role currently has `MemberCount = 0`; adding members needs the Fabric portal or REST `groups/{groupId}/datasets/{datasetId}/users` with the role — neither was available in the authoring session), then **Test as role → Region_East_Only**.
- **Expected values when the role is active** (verified via DAX role impersonation):

| Measure | Admin (no role) | `Region_East_Only` |
|---|---:|---:|
| Total Sales | $2,296,919.49 | **$669,570.50** |
| Total Profit | $286,409.08 | **$89,289.86** |
| Profit Margin % | 12.47% | **13.34%** |
| Loss Orders | 1,870 | **552** |
| High-Risk Discount Loss $ | -$135,364.00 | **-$42,076.55** |
| Visible regions | Central, East, South, West, blank | **East only** |
| Visible states / cities | 49 / 531 | **14 / 108** |

- Page 1 already carries the RLS footer text box **P1-15** (`P1_15_Footer_RLS`): `RLS demo: Region_East_Only → East region only (Sales $669,570.50 vs $2,296,919.49 total).`

---

## 4. Accessibility & polish checklist

- [x] Theme registered (`executive_dark_theme.json` in `report.json` + `StaticResources/RegisteredResources`) and both page backgrounds set to `#111113`; every visual container is `#1A1A1F` with 8 px radius border `#2A2A33` (text boxes intentionally transparent).
- [x] Font is Segoe UI everywhere; KPI values 28 pt; headings 22 pt; chart labels 8–9 pt; body 9.5–10 pt.
- [x] Colour is never the only signal: data labels/tables carry the numbers; all 17 data visuals + the footer/callout text boxes carry alt text (`visualContainerObjects.general.altText`) — e.g. the states bar notes Texas, Ohio and Pennsylvania as the worst loss-making states. The four plain header/tag text boxes are self-describing and have no alt text.
- [x] Tab order (z 1000…15000): Page 1 P1-01 → P1-01R → P1-03 → P1-04 → P1-05 → P1-06 → P1-07 → P1-08 → P1-09 → P1-10 → P1-11 → P1-12 → P1-13 → P1-14 → P1-15; Page 2 P2-01 → P2-01R → P2-03 → P2-04 → P2-05 → P2-06.
- [x] Both pages fit 1280×720 with 24 px outer margins; rectangles do not overlap (checked programmatically); footer ends at y = 714.
- [x] Matrix/table headers bold with dark header fill; sorts deterministic (`Total Profit` ascending on both Page 2 visuals, `year_month` ascending on the line chart, discount tier charts sorted by their measure).
- [ ] Open in Power BI Desktop / service and visually confirm no label truncation or scrollbars at default filters (slicer text, table wrapped rows, callout paragraph wrapping at 444×312).
- [ ] Tooltip on Page 1 KPI cards: plain-language definition (e.g. *Total Profit = SUM(fact_sales[profit])*) — optional follow-up via a report-page tooltip.

---

## 5. Acceptance tests (run after building/publishing)

Structural validation is **done**: `powerbi-report-author validate report/sm_retail_gold_dashboard.pbip` returns `result: succeeded, errorCount: 0, warningCount: 0` (2026-12-30). The value tests below require the report opened in Power BI Desktop or the service and are **pending visual confirmation**.

| Test | Expected result | Where verified |
|---|---|---|
| PBIR structure (CLI `validate` + schema) | 0 errors, 0 warnings; unique 20-hex visual/filter ids; all bindings found in the live model | done 2026-12-30 |
| No slicer selected on Page 1 | Sales `$2.30M` · Profit `$286.4K` · Margin `12.47%` · High-Risk Loss `-$135.4K` | `verified_kpis.md §3` |
| Bar chart order | 30%+ tier bar is bottom, `-$135.4K`, red | `§4` |
| Column chart spike | 30%+ tier = `1,347` loss lines | `§4` |
| Select Year = 2018 | Sales `$733,215.26`; line chart still populated by month | `§2.3` |
| Select Region = East | Sales `$669,570.50`, Profit `$89,289.86`, Loss Orders `552` | `§2.4` |
| Page 2 states bar | Texas shows `-$25,729.36`; Ohio `-$16,959.32`; Pennsylvania `-$15,559.96`; 10 bars, worst at top | `§5` |
| Top 10 table | First row = Cubify CubeX 3D Printer Double Head Print, Profit `-$8,879.97`; 10 rows; none positive | `§5`, this spec §2 |
| RLS test as `Region_East_Only` | Only East region visible; Sales `$669,570.50` | `§2.4` |
| Date table / time intel | `dim_date` marked as date table; 2018 YoY `+20.36%` | `§2.3` |

---

## 6. Publishing notes

1. **Open** `report/sm_retail_gold_dashboard.pbip` in Power BI Desktop (File → Open; sign in with an account that can access workspace `retail-medallion-fabric`). `definition.pbir` binds the report live to `sm_retail_gold` (`byConnection`, `Integrated Security=ClaimsToken`, `semanticModelId=846fdec1-c246-4b24-9615-951a304b9a51`); connections are resolved at open time and are not stored as a local model.
2. **Or publish** from Desktop: Home → Publish → workspace **`retail-medallion-fabric`** (ID `32f5cf5e-9d10-48ad-8383-ded99cc9b493`), model `sm_retail_gold` (ID `846fdec1-c246-4b24-9615-951a304b9a51`). Opening the `.pbip` requires "Power BI Project (.pbip) save option" enabled in Desktop preview settings on older builds (GA in current builds).
3. **Run the §5 visual acceptance tests** after opening/publishing; the authoring machine had no Power BI Desktop and no `az` login, so rendering was not visually verified there.
4. After future gold-table overwrites (Direct Lake) the report refreshes on the next query — no republish needed unless measures/layout change.
5. All PBIR JSON files are UTF-8 **without BOM**; keep that encoding if editing by hand or via scripts.
6. **Regenerate:** the project is produced by [`report/tools/build_pbip.py`](./tools/build_pbip.py) (`python report/tools/build_pbip.py` → rewrites `sm_retail_gold_dashboard.Report/` from the spec constants and re-registers `executive_dark_theme.json`; run `powerbi-report-author validate report/sm_retail_gold_dashboard.pbip` afterwards). `build_pbip.py` is a convenience generator — the `.pbip` itself is the source of truth once edited in Desktop.
