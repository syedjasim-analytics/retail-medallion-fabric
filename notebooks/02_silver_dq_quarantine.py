# Fabric notebook: 02_silver_dq_quarantine.py
# Layer   : Silver (data quality + quarantine + star schema build)
# Purpose : Read bronze_superstore, normalise headers/types, evaluate row-level DQ rules,
#           route fatal failures to lh_silver.dbo.quarantine_sales, and write the clean
#           star schema (dim_date, dim_customer, dim_product, dim_region, fact_sales).
# Input   : l_bronze.dbo.bronze_superstore
# Output  : lh_silver.dbo.quarantine_sales, dbo.dim_*, dbo.fact_sales
# Run in  : a Fabric notebook attached to any lakehouse in workspace retail-medallion-fabric
#
# Business rules (verified against sm_retail_gold on 2026-12-29)
# - discount_tier: discount == 0 -> '0% No Discount'; < 0.20 -> '1-19% Safe';
#                  < 0.30 -> '20-29% Caution'; else '30%+ Profit-Leak Risk'
# - is_loss_order: 1 when profit < 0, else 0
# - profit_margin_pct: round(profit / sales * 100, 1)  -- percentage points (29.5 = 29.5%)
# - order_date_key: yyyyMMdd integer; ship_days = ship_date - order_date
# - dim_date contains the distinct observed order dates (gold has 1,236 rows for 2015-2018)
# - Missing geography is a WARNING, not a quarantine: such rows stay in fact_sales with a
#   null region_key so totals reconcile with the live model (11 rows / $8,929.37 in gold).

# %% Parameters
import re
from pyspark.sql import Window, functions as F

WORKSPACE = "retail-medallion-fabric"
ONELAKE = f"abfss://{WORKSPACE}@onelake.dfs.fabric.microsoft.com"
BRONZE_SOURCE = f"{ONELAKE}/l_bronze.Lakehouse/Tables/dbo/bronze_superstore"
SILVER_TABLES_DIR = f"{ONELAKE}/lh_silver.Lakehouse/Tables/dbo"

GEO_COLS = ["country", "region", "state", "city", "postal_code"]
TEXT_COLS = [
    "order_id", "ship_mode", "customer_id", "customer_name", "segment",
    "country", "city", "state", "postal_code", "region",
    "product_id", "category", "sub_category", "product_name",
]
REQUIRED_RAW_COLS = [
    "order_id", "order_date", "ship_date", "ship_mode",
    "customer_id", "customer_name", "segment",
    "country", "city", "state", "postal_code", "region",
    "product_id", "category", "sub_category", "product_name",
    "sales", "quantity", "discount", "profit",
]


def snake(name: str) -> str:
    name = name.strip().lstrip("\ufeff").lower()
    name = re.sub(r"[\s\-/]+", "_", name)
    return re.sub(r"_+", "_", name).strip("_")


# %% Read bronze & normalise headers
bronze = spark.read.format("delta").load(BRONZE_SOURCE)
raw = bronze.toDF(*[snake(c) for c in bronze.columns])
missing = [c for c in REQUIRED_RAW_COLS if c not in raw.columns]
assert not missing, f"Missing expected raw columns: {missing}. Found: {raw.columns}"

raw_count = raw.count()
raw = raw.drop("_ingested_at", "_source_file")
deduped = raw.dropDuplicates()
exact_dupes = raw_count - deduped.count()
print(f"Bronze rows: {raw_count} | exact duplicate rows dropped: {exact_dupes}")

# %% Clean & type
typed = deduped
for c in TEXT_COLS:
    typed = typed.withColumn(c, F.trim(F.col(c).cast("string")))
typed = (
    typed
    .withColumn("order_date", F.coalesce(F.to_date("order_date", "yyyy-MM-dd"), F.to_date("order_date", "M/d/yyyy")))
    .withColumn("ship_date", F.coalesce(F.to_date("ship_date", "yyyy-MM-dd"), F.to_date("ship_date", "M/d/yyyy")))
    .withColumn("sales", F.col("sales").cast("double"))
    .withColumn("quantity", F.col("quantity").cast("int"))
    .withColumn("discount", F.col("discount").cast("double"))
    .withColumn("profit", F.col("profit").cast("double"))
)

# %% Row-level DQ rules (fatal -> quarantine)
RULES = [
    ("NULL_ORDER_ID", F.col("order_id").isNull() | (F.col("order_id") == "")),
    ("NULL_CUSTOMER_ID", F.col("customer_id").isNull() | (F.col("customer_id") == "")),
    ("NULL_PRODUCT_ID", F.col("product_id").isNull() | (F.col("product_id") == "")),
    ("NULL_ORDER_DATE", F.col("order_date").isNull()),
    ("NULL_SHIP_DATE", F.col("ship_date").isNull()),
    ("SHIP_BEFORE_ORDER", F.col("ship_date") < F.col("order_date")),
    ("NULL_SALES", F.col("sales").isNull()),
    ("NEGATIVE_SALES", F.col("sales") < 0),
    ("NULL_PROFIT", F.col("profit").isNull()),
    ("NONPOSITIVE_QUANTITY", F.col("quantity").isNull() | (F.col("quantity") <= 0)),
    ("DISCOUNT_OUT_OF_RANGE", F.col("discount").isNull() | (F.col("discount") < 0) | (F.col("discount") > 1)),
]

flagged = typed
indicator_cols = []
for idx, (rule_name, condition) in enumerate(RULES):
    col_name = f"__dq_{idx}"
    flagged = flagged.withColumn(col_name, F.when(condition, F.lit(1)).otherwise(F.lit(0)))
    indicator_cols.append((rule_name, col_name))

flagged = flagged.withColumn(
    "dq_rules_failed",
    F.concat_ws(", ", *[F.when(F.col(c) == 1, F.lit(name)) for name, c in indicator_cols]),
).withColumn(
    "__dq_fail_count",
    sum(F.col(c) for _, c in indicator_cols),
)

internal_cols = [c for _, c in indicator_cols] + ["__dq_fail_count"]
quarantine = (
    flagged.where(F.col("__dq_fail_count") > 0)
    .drop(*internal_cols)
    .withColumn("quarantined_at", F.current_timestamp())
    .withColumn("quarantine_source_table", F.lit("l_bronze.dbo.bronze_superstore"))
)
clean = flagged.where(F.col("__dq_fail_count") == 0).drop("dq_rules_failed", *internal_cols)

print(f"Clean rows: {clean.count()} | Quarantined rows: {quarantine.count()}")
(quarantine.groupBy("dq_rules_failed").count().orderBy(F.col("count").desc()).show(truncate=False))

# %% Warning: missing geography (kept in fact with null region_key)
geo_required = ["country", "region", "state", "city", "postal_code"]
geo_missing_cond = None
for c in geo_required:
    cond = F.col(c).isNull() | (F.col(c) == "")
    geo_missing_cond = cond if geo_missing_cond is None else (geo_missing_cond | cond)
missing_geo_rows = clean.where(geo_missing_cond).count()
print(f"[WARN] Clean rows with incomplete geography (kept, null region_key after join): {missing_geo_rows}")

# %% Derived business columns
orders = (
    clean
    .withColumn("order_date_key", F.date_format("order_date", "yyyyMMdd").cast("int"))
    .withColumn("ship_days", F.datediff("ship_date", "order_date"))
    .withColumn(
        "profit_margin_pct",
        F.when(F.col("sales") != 0, F.round(F.col("profit") / F.col("sales") * 100, 1)),
    )
    .withColumn("is_loss_order", F.when(F.col("profit") < 0, F.lit(1)).otherwise(F.lit(0)))
    .withColumn(
        "discount_tier",
        F.when(F.col("discount") <= 0, F.lit("0% No Discount"))
        .when(F.col("discount") < 0.20, F.lit("1-19% Safe"))
        .when(F.col("discount") < 0.30, F.lit("20-29% Caution"))
        .otherwise(F.lit("30%+ Profit-Leak Risk")),
    )
)

# %% Dimensions (deterministic surrogate keys ordered by natural key)
dim_date = (
    orders.select("order_date").distinct()
    .withColumn("date_key", F.date_format("order_date", "yyyyMMdd").cast("int"))
    .withColumn("year", F.year("order_date"))
    .withColumn("quarter", F.concat(F.lit("Q"), F.quarter("order_date").cast("string")))
    .withColumn("month_num", F.month("order_date"))
    .withColumn("month_name", F.date_format("order_date", "MMM"))
    .withColumn("year_month", F.date_format("order_date", "yyyy-MM"))
    .withColumnRenamed("order_date", "date")
    .select("date_key", "date", "year", "quarter", "month_num", "month_name", "year_month")
)

dim_customer = (
    orders.select("customer_id", "customer_name", "segment")
    .dropDuplicates(["customer_id"])
    .withColumn("customer_key", F.row_number().over(Window.orderBy("customer_id")))
    .select("customer_key", "customer_id", "customer_name", "segment")
)

dim_product = (
    orders.select("product_id", "product_name", "category", "sub_category")
    .dropDuplicates(["product_id"])
    .withColumn("product_key", F.row_number().over(Window.orderBy("product_id")))
    .select("product_key", "product_id", "product_name", "category", "sub_category")
)

geo_complete = ~geo_missing_cond
dim_region = (
    orders.where(geo_complete)
    .select(*GEO_COLS)
    .dropDuplicates()
    .withColumn("region_key", F.row_number().over(Window.orderBy(*GEO_COLS)))
    .select("region_key", *GEO_COLS)
)

# %% Fact (left joins keep incomplete-geography rows with null region_key)
fact_sales = (
    orders
    .join(dim_customer.select("customer_id", "customer_key"), on="customer_id", how="left")
    .join(dim_product.select("product_id", "product_key"), on="product_id", how="left")
    .join(dim_region, on=GEO_COLS, how="left")
    .select(
        "order_id", "order_date_key", "customer_key", "product_key", "region_key",
        "ship_mode", "ship_days", "sales", "quantity", "discount", "profit",
        "profit_margin_pct", "is_loss_order", "discount_tier",
    )
)

# %% Write silver Delta tables
def write_delta(df, table_name: str) -> None:
    target = f"{SILVER_TABLES_DIR}/{table_name}"
    df.write.format("delta").mode("overwrite").option("overwriteSchema", "true").save(target)
    print(f"[OK] lh_silver.dbo.{table_name}: {df.count()} rows")


write_delta(quarantine, "quarantine_sales")
for name, frame in [
    ("dim_date", dim_date),
    ("dim_customer", dim_customer),
    ("dim_product", dim_product),
    ("dim_region", dim_region),
    ("fact_sales", fact_sales),
]:
    write_delta(frame, name)

# %% Structural checks
checks = {
    "dim_date rows": dim_date.count(),
    "dim_date distinct keys": dim_date.select("date_key").distinct().count(),
    "dim_customer rows": dim_customer.count(),
    "dim_customer distinct keys": dim_customer.select("customer_key").distinct().count(),
    "dim_product rows": dim_product.count(),
    "dim_product distinct keys": dim_product.select("product_key").distinct().count(),
    "dim_region rows": dim_region.count(),
    "dim_region distinct keys": dim_region.select("region_key").distinct().count(),
    "fact rows": fact_sales.count(),
    "fact distinct order_id": fact_sales.select("order_id").distinct().count(),
    "fact blank region_key": fact_sales.where(F.col("region_key").isNull()).count(),
}
for k, v in checks.items():
    print(f"{k}: {v}")

assert checks["dim_date rows"] == checks["dim_date distinct keys"]
assert checks["dim_customer rows"] == checks["dim_customer distinct keys"]
assert checks["dim_product rows"] == checks["dim_product distinct keys"]
assert checks["dim_region rows"] == checks["dim_region distinct keys"]
assert fact_sales.where(F.col("customer_key").isNull()).count() == 0
assert fact_sales.where(F.col("product_key").isNull()).count() == 0
print("Silver DQ + transform completed.")
