# Fabric notebook: 03_gold_star_schema.py
# Layer   : Gold
# Purpose : Publish the star schema from lh_silver into lh_gold (Direct Lake source for
#           sm_retail_gold) and build the agg_discount_profit_leak summary table.
# Input   : lh_silver.dbo.dim_date, dim_customer, dim_product, dim_region, fact_sales
# Output  : lh_gold.dbo.<same 5 tables> + lh_gold.dbo.agg_discount_profit_leak
# Run in  : a Fabric notebook attached to any lakehouse in workspace retail-medallion-fabric
#
# After running, sm_retail_gold (Direct Lake) picks up the new Delta files automatically on
# the next query. Model-side objects already configured in sm_retail_gold:
#   - 4 relationships: fact_sales -> dim_date / dim_customer / dim_product / dim_region
#   - 14 DAX measures (fact_sales): 11 in 'Profit-Leak KPIs' + 3 in '03 Time Intelligence'
#   - dim_date marked as date table (dim_date[date])
#   - RLS role Region_East_Only (dim_region[region] = "East")
# See docs/README.md and docs/data_dictionary.md for exact definitions.

# %% Parameters
from pyspark.sql import functions as F

WORKSPACE = "retail-medallion-fabric"
ONELAKE = f"abfss://{WORKSPACE}@onelake.dfs.fabric.microsoft.com"
SILVER_TABLES_DIR = f"{ONELAKE}/lh_silver.Lakehouse/Tables/dbo"
GOLD_TABLES_DIR = f"{ONELAKE}/lh_gold.Lakehouse/Tables/dbo"

DIM_TABLES = ["dim_date", "dim_customer", "dim_product", "dim_region"]
FACT_TABLE = "fact_sales"
AGG_TABLE = "agg_discount_profit_leak"

# %% Read silver
silver = {
    name: spark.read.format("delta").load(f"{SILVER_TABLES_DIR}/{name}")
    for name in [*DIM_TABLES, FACT_TABLE]
}

# %% Build gold aggregate: one row per discount_tier
# orders       = fact row count (line items) -- matches verified gold semantics
# total_sales  = SUM(sales) rounded to 2 dp
# total_profit = SUM(profit) rounded to 2 dp
# margin_pct   = SUM(profit) / SUM(sales) * 100 rounded to 2 dp (percentage points)
# loss_orders  = SUM(is_loss_order) (loss-making line items)
agg_discount_profit_leak = (
    silver[FACT_TABLE]
    .groupBy("discount_tier")
    .agg(
        F.count("*").cast("int").alias("orders"),
        F.round(F.sum("sales"), 2).alias("total_sales"),
        F.round(F.sum("profit"), 2).alias("total_profit"),
        F.round(F.sum("profit") / F.sum("sales") * 100, 2).alias("margin_pct"),
        F.sum("is_loss_order").cast("int").alias("loss_orders"),
    )
    .orderBy("total_profit")
)

# %% Write gold Delta tables
def write_delta(df, table_name: str) -> None:
    target = f"{GOLD_TABLES_DIR}/{table_name}"
    (
        df.write.format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .save(target)
    )
    print(f"[OK] lh_gold.dbo.{table_name}: {df.count()} rows")


for name in [*DIM_TABLES, FACT_TABLE]:
    write_delta(silver[name], name)
write_delta(agg_discount_profit_leak, AGG_TABLE)

# %% Show aggregate + reconciliation
agg_discount_profit_leak.show(truncate=False)

fact = silver[FACT_TABLE]
totals = fact.agg(
    F.round(F.sum("sales"), 2).alias("total_sales"),
    F.round(F.sum("profit"), 2).alias("total_profit"),
    F.round(F.sum("profit") / F.sum("sales") * 100, 2).alias("margin_pct"),
    F.count("*").alias("fact_rows"),
    F.sum("is_loss_order").alias("loss_rows"),
).first()

print(
    "Gold reconciliation -> "
    f"Sales: {totals['total_sales']}, Profit: {totals['total_profit']}, "
    f"Margin %: {totals['margin_pct']}, Fact rows: {totals['fact_rows']}, "
    f"Loss rows: {totals['loss_rows']}"
)
print("Gold tables written. sm_retail_gold already has the 4 relationships, 14 measures, date-table mark and RLS role documented in docs/README.md.")
