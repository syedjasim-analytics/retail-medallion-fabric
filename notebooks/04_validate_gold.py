# Fabric notebook: 04_validate_gold.py
# Layer   : Gold validation
# Purpose : Re-run the reconciliation checks from docs/verified_kpis.md directly on lh_gold.
#           Hard assertions cover structural invariants; baseline KPIs are compared when
#           STRICT_BASELINE = True (2026-12-29 verified snapshot).
# Input   : lh_gold.dbo.dim_date, dim_customer, dim_product, dim_region, fact_sales, agg_discount_profit_leak
# Run in  : a Fabric notebook attached to any lakehouse in workspace retail-medallion-fabric

# %% Parameters
from pyspark.sql import functions as F

WORKSPACE = "retail-medallion-fabric"
ONELAKE = f"abfss://{WORKSPACE}@onelake.dfs.fabric.microsoft.com"
GOLD_TABLES_DIR = f"{ONELAKE}/lh_gold.Lakehouse/Tables/dbo"

STRICT_BASELINE = False  # set True to fail on any KPI drift from the verified 2026-12-29 snapshot

BASELINE = {
    "total_sales": 2296919.4883,
    "total_profit": 286409.0805,
    "profit_margin_pct": 12.4693,
    "loss_rows": 1870,
    "fact_rows": 9993,
    "distinct_orders": 5009,
    "tier_30_loss_rows": 1347,
    "tier_30_profit": -135363.9972,
}
TOLERANCE = 0.05  # currency tolerance for baseline comparison

# %% Read gold
TABLES = ["dim_date", "dim_customer", "dim_product", "dim_region", "fact_sales", "agg_discount_profit_leak"]
gold = {name: spark.read.format("delta").load(f"{GOLD_TABLES_DIR}/{name}") for name in TABLES}
fact, agg = gold["fact_sales"], gold["agg_discount_profit_leak"]

failures = []


def check(name: str, passed: bool, detail: str = "") -> None:
    status = "PASS" if passed else "FAIL"
    print(f"[{status}] {name} {detail}")
    if not passed:
        failures.append(name)


# %% 1. Dimension key uniqueness & fact key coverage
for dim, key in [("dim_date", "date_key"), ("dim_customer", "customer_key"), ("dim_product", "product_key"), ("dim_region", "region_key")]:
    total = gold[dim].count()
    distinct = gold[dim].select(key).distinct().count()
    check(f"{dim}[{key}] unique", total == distinct, f"({distinct}/{total})")

for fact_key, dim, dim_key in [
    ("order_date_key", "dim_date", "date_key"),
    ("customer_key", "dim_customer", "customer_key"),
    ("product_key", "dim_product", "product_key"),
]:
    unmatched = (
        fact.join(gold[dim].select(dim_key), fact[fact_key] == gold[dim][dim_key], "left_anti").count()
    )
    check(f"fact -> {dim} unmatched rows = 0", unmatched == 0, f"(found {unmatched})")

blank_region = fact.where(F.col("region_key").isNull()).count()
print(f"[INFO] fact rows with blank region_key: {blank_region} (expected 11 in baseline; fix in silver ETL or add Unknown member)")

# %% 2. Headline KPIs
kpi = fact.agg(
    F.round(F.sum("sales"), 4).alias("total_sales"),
    F.round(F.sum("profit"), 4).alias("total_profit"),
    F.round(F.sum("profit") / F.sum("sales") * 100, 4).alias("profit_margin_pct"),
    F.sum("is_loss_order").alias("loss_rows"),
    F.count("*").alias("fact_rows"),
    F.countDistinct("order_id").alias("distinct_orders"),
).first().asDict()
print("Headline KPIs:", kpi)

# %% 3. Discount tier table from fact
tier = (
    fact.groupBy("discount_tier")
    .agg(
        F.count("*").alias("rows"),
        F.countDistinct("order_id").alias("distinct_orders"),
        F.sum("is_loss_order").alias("loss_rows"),
        F.round(F.avg("discount") * 100, 2).alias("avg_discount_pct"),
        F.round(F.sum("sales"), 2).alias("total_sales"),
        F.round(F.sum("profit"), 2).alias("total_profit"),
        F.round(F.sum("profit") / F.sum("sales") * 100, 2).alias("margin_pct"),
    )
    .orderBy("total_profit")
)
tier.show(truncate=False)

# %% 4. Aggregate table reconciliation (per tier, tolerance 0.01)
a = agg.alias("a")
t = tier.alias("t")
recon = a.join(t, a.discount_tier == t.discount_tier, "full_outer").select(
    F.coalesce(a.discount_tier, t.discount_tier).alias("discount_tier"),
    F.coalesce(t.rows, F.lit(0)).alias("fact_rows"),
    F.coalesce(a.orders, F.lit(0)).alias("agg_orders"),
    F.coalesce(t.loss_rows, F.lit(0)).alias("fact_loss_rows"),
    F.coalesce(a.loss_orders, F.lit(0)).alias("agg_loss_orders"),
    F.abs(F.coalesce(a.total_sales, F.lit(0)) - F.coalesce(t.total_sales, F.lit(0))).alias("sales_diff"),
    F.abs(F.coalesce(a.total_profit, F.lit(0)) - F.coalesce(t.total_profit, F.lit(0))).alias("profit_diff"),
    F.abs(F.coalesce(a.margin_pct, F.lit(0)) - F.coalesce(t.margin_pct, F.lit(0))).alias("margin_diff"),
)
recon.show(truncate=False)
bad = recon.where(
    (F.col("fact_rows") != F.col("agg_orders"))
    | (F.col("fact_loss_rows") != F.col("agg_loss_orders"))
    | (F.col("sales_diff") > 0.01)
    | (F.col("profit_diff") > 0.01)
    | (F.col("margin_diff") > 0.01)
).count()
check("agg_discount_profit_leak matches fact roll-up for every tier", bad == 0, f"(mismatched tiers: {bad})")

# %% 5. Top 5 loss-making states & sub-categories
by_state = (
    fact.join(gold["dim_region"].select("region_key", "state"), "region_key", "left")
    .groupBy("state")
    .agg(
        F.round(F.sum("sales"), 2).alias("total_sales"),
        F.round(F.sum("profit"), 2).alias("total_profit"),
        F.sum("is_loss_order").alias("loss_rows"),
    )
    .orderBy(F.col("total_profit").asc())
    .limit(5)
)
print("Top 5 loss-making states (profit asc):")
by_state.show(truncate=False)

by_subcat = (
    fact.join(gold["dim_product"].select("product_key", "category", "sub_category"), "product_key", "left")
    .groupBy("category", "sub_category")
    .agg(
        F.round(F.sum("sales"), 2).alias("total_sales"),
        F.round(F.sum("profit"), 2).alias("total_profit"),
        F.sum("is_loss_order").alias("loss_rows"),
        F.round(F.avg("discount") * 100, 2).alias("avg_discount_pct"),
    )
    .orderBy(F.col("total_profit").asc())
    .limit(5)
)
print("Top 5 lowest-profit sub-categories (profit asc):")
by_subcat.show(truncate=False)

# %% 6. Baseline snapshot comparison (optional)
if STRICT_BASELINE:
    check("total_sales baseline", abs(kpi["total_sales"] - BASELINE["total_sales"]) <= TOLERANCE)
    check("total_profit baseline", abs(kpi["total_profit"] - BASELINE["total_profit"]) <= TOLERANCE)
    check("profit_margin_pct baseline", abs(kpi["profit_margin_pct"] - BASELINE["profit_margin_pct"]) <= 0.01)
    check("loss_rows baseline", kpi["loss_rows"] == BASELINE["loss_rows"])
    check("fact_rows baseline", kpi["fact_rows"] == BASELINE["fact_rows"])
    check("distinct_orders baseline", kpi["distinct_orders"] == BASELINE["distinct_orders"])
    t30 = tier.where(F.col("discount_tier") == "30%+ Profit-Leak Risk").first()
    check("30%+ loss rows baseline", t30["loss_rows"] == BASELINE["tier_30_loss_rows"])
    check("30%+ profit baseline", abs(t30["total_profit"] - BASELINE["tier_30_profit"]) <= TOLERANCE)

# %% Final result
if failures:
    raise AssertionError(f"Validation failed: {failures}")
print("All gold validation checks passed.")
