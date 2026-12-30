# Fabric notebook: 01_bronze_ingest.py
# Layer   : Bronze
# Purpose : Land every raw CSV under Files/raw/retail in l_bronze as a Delta table
#           (one bronze_<file> table per source file) with ingestion audit columns.
# Run in  : a Fabric notebook attached to any lakehouse in workspace retail-medallion-fabric
#
# Notes
# - Full overwrite keeps the ingest idempotent at this dataset size.
# - Headers are preserved as-is in bronze; snake_case normalisation happens in silver.
# - Adjust RAW_DIR if raw files live elsewhere.

# %% Parameters
from datetime import datetime, timezone
from pyspark.sql import functions as F

WORKSPACE = "retail-medallion-fabric"
BRONZE_LAKEHOUSE = "l_bronze"
ONELAKE = f"abfss://{WORKSPACE}@onelake.dfs.fabric.microsoft.com"
RAW_DIR = f"{ONELAKE}/{BRONZE_LAKEHOUSE}.Lakehouse/Files/raw/retail"
BRONZE_TABLES_DIR = f"{ONELAKE}/{BRONZE_LAKEHOUSE}.Lakehouse/Tables/dbo"

# %% Discover raw files
try:
    entries = dbutils.fs.ls(RAW_DIR)
except NameError:  # running outside a Fabric notebook UI
    from notebookutils import mssparkutils

    entries = mssparkutils.fs.ls(RAW_DIR)

csv_files = [e for e in entries if e.name.lower().endswith(".csv")]
assert csv_files, f"No CSV files found under {RAW_DIR}"
print(f"Found {len(csv_files)} CSV file(s) under {RAW_DIR}")


# %% Helpers
def table_name_for(file_name: str) -> str:
    """orders.csv -> bronze_orders; 'Sales 2024-01.csv' -> bronze_sales_2024_01"""
    stem = file_name.rsplit(".", 1)[0].lower()
    safe = "".join(ch if ch.isalnum() else "_" for ch in stem).strip("_")
    while "__" in safe:
        safe = safe.replace("__", "_")
    return f"bronze_{safe}"


def read_csv(path: str):
    return (
        spark.read.option("header", True)
        .option("inferSchema", True)
        .option("multiLine", True)
        .option("escape", '"')
        .csv(path)
    )


# %% Ingest each CSV -> Delta table in bronze
ingested_at = datetime.now(timezone.utc)
summary = []

for entry in csv_files:
    table = table_name_for(entry.name)
    target = f"{BRONZE_TABLES_DIR}/{table}"
    df = (
        read_csv(entry.path)
        .withColumn("_ingested_at", F.lit(ingested_at))
        .withColumn("_source_file", F.lit(entry.name))
    )
    row_count = df.count()
    (
        df.write.format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .save(target)
    )
    summary.append((table, entry.name, row_count, len(df.columns)))
    print(f"[OK] {entry.name} -> dbo.{table} ({row_count} rows, {len(df.columns)} cols)")

# %% Summary
summary_df = spark.createDataFrame(
    summary, schema=["bronze_table", "source_file", "rows", "columns"]
)
summary_df.show(truncate=False)
