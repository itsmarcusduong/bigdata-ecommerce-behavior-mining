"""Data loading: REES46 e-commerce events (CSV -> Parquet) and Instacart baskets."""

from __future__ import annotations

import hashlib
import os
import urllib.request

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType, LongType, StringType, StructField, StructType

from . import config

REES46_SCHEMA = StructType([
    StructField("event_time", StringType()),
    StructField("event_type", StringType()),
    StructField("product_id", LongType()),
    StructField("category_id", LongType()),
    StructField("category_code", StringType()),
    StructField("brand", StringType()),
    StructField("price", DoubleType()),
    StructField("user_id", LongType()),
    StructField("user_session", StringType()),
])

REES46_FILES = ("2019-Oct.csv", "2019-Nov.csv")
# ADR-0012: months the dataset page links outside Kaggle (same store, same terms: free use with attribution).
REES46_EXTRA_URLS = {"2019-Dec": "https://data.rees46.com/datasets/marketplace/2019-Dec.csv.gz"}


def sample_by_user(df: DataFrame, fraction: float, col: str = "user_id") -> DataFrame:
    """Deterministic user-level sample (keeps each sampled user's full history/sessions)."""
    if fraction >= 1.0:
        return df
    buckets = 10_000
    return df.filter((F.abs(F.hash(col)) % buckets) < int(fraction * buckets))


def download_extra_month(month: str, dest_dir: str, url: str | None = None, chunk: int = 1 << 22) -> dict:
    """Stream one extra REES46 month to ``dest_dir`` and return its provenance (url, bytes, sha256, headers).

    ``url`` overrides the known address (a ``file://`` URL in tests and smoke runs). The file is written to
    ``<month>.csv.gz`` under ``dest_dir``; nothing is decompressed (Spark reads gzip directly).
    """
    url = url or REES46_EXTRA_URLS[month]
    os.makedirs(dest_dir, exist_ok=True)
    path = os.path.join(dest_dir, f"{month}.csv.gz")
    h, n = hashlib.sha256(), 0
    with urllib.request.urlopen(url, timeout=120) as r, open(path, "wb") as out:  # noqa: S310 - fixed https/file URL
        headers = {k: r.headers.get(k) for k in ("Content-Length", "Last-Modified", "ETag")} if r.headers else {}
        while True:
            b = r.read(chunk)
            if not b:
                break
            h.update(b)
            out.write(b)
            n += len(b)
    return {"month": month, "url": url, "path": path, "bytes": n, "sha256": h.hexdigest(), "headers": headers}


def read_rees46_csv(spark: SparkSession, files=REES46_FILES, fraction: float = 1.0,
                    paths: list[str] | None = None) -> DataFrame:
    """Read REES46 CSV (plain or .gz) with the fixed schema; ``paths`` bypasses the file lookup."""
    paths = paths or [config.find_file(f) for f in files]
    df = spark.read.csv(paths, header=True, schema=REES46_SCHEMA, mode="DROPMALFORMED")
    df = (
        df.withColumn("event_time", F.to_timestamp(F.substring("event_time", 1, 19)))
        .withColumn("event_date", F.to_date("event_time"))
        .filter(F.col("event_time").isNotNull() & F.col("user_id").isNotNull()
                & F.col("product_id").isNotNull())
    )
    return sample_by_user(df, fraction)


def write_events_parquet(df: DataFrame, out_dir: str) -> None:
    (df.repartition("event_date").write.mode("overwrite").partitionBy("event_date").parquet(out_dir))


EVENT_COLUMNS = ("event_time", "event_type", "product_id", "category_id", "category_code", "brand", "price",
                 "user_id", "user_session", "event_date")


def load_events(spark: SparkSession, fraction: float = 1.0, extra_paths: list[str] | None = None) -> DataFrame:
    """Prefer the Parquet copy produced by notebook 01; fall back to the raw CSV files.

    ``extra_paths`` (ADR-0012) appends further months read from CSV with the same parsing and the same user sample,
    so a sampled user keeps all of their events across months.
    """
    pq = config.find_dir("events_parquet")
    base = sample_by_user(spark.read.parquet(pq), fraction) if pq else read_rees46_csv(spark, fraction=fraction)
    if not extra_paths:
        return base
    extra = read_rees46_csv(spark, fraction=fraction, paths=list(extra_paths))
    cols = list(EVENT_COLUMNS)
    return base.select(*cols).unionByName(extra.select(*cols))


def read_instacart(spark: SparkSession) -> dict[str, DataFrame]:
    """Load the Instacart relational tables (orders, prior, train, products, aisles, departments)."""
    def rd(name: str, int_cols: list[str]) -> DataFrame:
        df = spark.read.csv(config.find_file(name), header=True)
        for c in int_cols:
            df = df.withColumn(c, F.col(c).cast("int"))
        return df

    return {
        "orders": rd("orders.csv", ["order_id", "user_id", "order_number", "order_dow",
                                    "order_hour_of_day"]).withColumn(
            "days_since_prior_order", F.col("days_since_prior_order").cast("double")),
        "prior": rd("order_products__prior.csv", ["order_id", "product_id", "add_to_cart_order",
                                                   "reordered"]),
        "train": rd("order_products__train.csv", ["order_id", "product_id", "add_to_cart_order",
                                                   "reordered"]),
        "products": rd("products.csv", ["product_id", "aisle_id", "department_id"]),
        "aisles": rd("aisles.csv", ["aisle_id"]),
        "departments": rd("departments.csv", ["department_id"]),
    }
