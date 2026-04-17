from __future__ import annotations

import argparse
import re
from pathlib import Path

import pandas as pd

try:
    from pyspark.sql import SparkSession
    from pyspark.sql.functions import (
        col,
        lower,
        regexp_replace,
        size,
        split,
        to_date,
        trim,
        when,
    )
except ImportError:  # pragma: no cover - import guarded for local demo environments
    SparkSession = None


TEXT_CLEANUP_PATTERNS = [
    (r"<[^>]+>", " "),
    (r"https?://\S+|www\.\S+", " "),
    (r"[^a-zA-Z0-9\s]", " "),
    (r"\s+", " "),
]


def clean_text(text: str) -> str:
    cleaned = str(text).lower()
    for pattern, replacement in TEXT_CLEANUP_PATTERNS:
        cleaned = re.sub(pattern, replacement, cleaned)
    return cleaned.strip()


def rating_to_sentiment_label(rating: int) -> str:
    if rating >= 4:
        return "positive"
    if rating == 3:
        return "neutral"
    return "negative"


def rating_to_sentiment_score(rating: int) -> float:
    return {
        5: 0.92,
        4: 0.55,
        3: 0.05,
        2: -0.48,
        1: -0.86,
    }.get(int(rating), 0.0)


def persist_local_views(dataframe: pd.DataFrame, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    dataframe.to_csv(output_dir / "reviews_enriched.csv", index=False)


def process_with_pandas(input_path: Path, output_dir: Path) -> pd.DataFrame:
    dataframe = pd.read_csv(input_path)
    dataframe = dataframe.drop_duplicates(subset=["review_id"]).copy()
    dataframe["review_text_original"] = dataframe["review_text"].astype(str)
    dataframe["review_text"] = dataframe["review_text"].map(clean_text)
    dataframe["review_date"] = pd.to_datetime(dataframe["review_date"]).dt.strftime("%Y-%m-%d")
    dataframe["token_count"] = dataframe["review_text"].str.split().str.len()
    dataframe["sentiment_label"] = dataframe["rating"].map(rating_to_sentiment_label)
    dataframe["sentiment_score"] = dataframe["rating"].map(rating_to_sentiment_score)
    dataframe["review_length_bucket"] = pd.cut(
        dataframe["token_count"],
        bins=[0, 12, 24, 40, 10_000],
        labels=["short", "standard", "detailed", "long"],
    ).astype(str)

    partition_root = output_dir / "reviews_enriched_partitioned"
    partition_root.mkdir(parents=True, exist_ok=True)

    for category, partition in dataframe.groupby("product_category"):
        safe_category = str(category).lower().replace(" ", "_")
        partition.to_csv(partition_root / f"{safe_category}.csv", index=False)

    persist_local_views(dataframe, output_dir)
    return dataframe


def process_with_spark(input_path: Path, output_dir: Path) -> pd.DataFrame:
    if SparkSession is None:
        raise RuntimeError("PySpark is not installed. Use --engine pandas or install pyspark.")

    spark = (
        SparkSession.builder.appName("Customer_Intelligence_Nexus")
        .master("local[*]")
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.executor.memory", "2g")
        .getOrCreate()
    )

    try:
        dataframe = spark.read.csv(str(input_path), header=True, inferSchema=True)
        cleaned = (
            dataframe.dropDuplicates(["review_id"])
            .withColumn("review_date", to_date(col("review_date")))
            .withColumn("review_text_original", col("review_text"))
            .withColumn("review_text", trim(lower(col("review_text"))))
            .withColumn("review_text", regexp_replace(col("review_text"), "<[^>]+>", " "))
            .withColumn("review_text", regexp_replace(col("review_text"), "https?://\\S+|www\\.\\S+", " "))
            .withColumn("review_text", regexp_replace(col("review_text"), "[^a-z0-9\\s]", " "))
            .withColumn("review_text", regexp_replace(col("review_text"), "\\s+", " "))
            .withColumn("token_count", size(split(col("review_text"), "\\s+")))
            .withColumn(
                "sentiment_label",
                when(col("rating") >= 4, "positive")
                .when(col("rating") == 3, "neutral")
                .otherwise("negative"),
            )
            .withColumn(
                "sentiment_score",
                when(col("rating") == 5, 0.92)
                .when(col("rating") == 4, 0.55)
                .when(col("rating") == 3, 0.05)
                .when(col("rating") == 2, -0.48)
                .otherwise(-0.86),
            )
            .withColumn(
                "review_length_bucket",
                when(col("token_count") <= 12, "short")
                .when(col("token_count") <= 24, "standard")
                .when(col("token_count") <= 40, "detailed")
                .otherwise("long"),
            )
        )

        parquet_root = output_dir / "reviews_enriched_parquet"
        cleaned.write.mode("overwrite").partitionBy("product_category").parquet(str(parquet_root))

        pandas_frame = cleaned.toPandas()
        pandas_frame["review_date"] = pd.to_datetime(pandas_frame["review_date"]).dt.strftime("%Y-%m-%d")
        persist_local_views(pandas_frame, output_dir)
        return pandas_frame
    finally:
        spark.stop()


def process_reviews(input_path: Path, output_dir: Path, engine: str = "auto") -> pd.DataFrame:
    selected_engine = engine.lower()
    if selected_engine not in {"auto", "spark", "pandas"}:
        raise ValueError("engine must be one of: auto, spark, pandas")

    if selected_engine in {"auto", "spark"}:
        try:
            return process_with_spark(input_path, output_dir)
        except Exception:
            if selected_engine == "spark":
                raise

    return process_with_pandas(input_path, output_dir)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Clean and enrich raw review data.")
    parser.add_argument(
        "--input",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "data" / "raw" / "reviews_raw.csv",
        help="Path to the raw reviews CSV.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "data" / "processed",
        help="Directory to store processed outputs.",
    )
    parser.add_argument(
        "--engine",
        choices=["auto", "spark", "pandas"],
        default="auto",
        help="Processing backend to use.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    arguments = parse_args()
    processed = process_reviews(arguments.input, arguments.output_dir, engine=arguments.engine)
    print(f"Processed {len(processed)} reviews into {arguments.output_dir}")
