from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

from engine.aspect_analyzer import analyze_reviews, build_urgent_fixes, summarize_aspects
from engine.churn_indicator import compute_churn_watchlist
from engine.spark_processor import process_reviews
from engine.topic_modeler import build_pain_point_topics
from scrapers.review_scraper import simulate_extraction


def ensure_raw_reviews(raw_dir: Path, num_reviews: int, seed: int, force_refresh: bool) -> Path:
    raw_csv = raw_dir / "reviews_raw.csv"
    if force_refresh or not raw_csv.exists():
        simulate_extraction(raw_dir, num_reviews=num_reviews, seed=seed)
    return raw_csv


def build_sentiment_velocity(reviews: pd.DataFrame) -> pd.DataFrame:
    work = reviews.copy()
    work["review_date"] = pd.to_datetime(work["review_date"])
    work["month"] = work["review_date"].dt.to_period("M").astype(str)
    velocity = (
        work.groupby(["month", "product_category"])
        .agg(avg_sentiment=("sentiment_score", "mean"), review_volume=("review_id", "size"))
        .reset_index()
        .sort_values(["month", "product_category"])
    )
    return velocity


def build_sentiment_pulse(reviews: pd.DataFrame) -> pd.DataFrame:
    pulse = reviews["sentiment_label"].value_counts().rename_axis("sentiment_label").reset_index(name="count")
    pulse["share"] = pulse["count"] / max(pulse["count"].sum(), 1)
    return pulse


def build_pain_point_heatmap(aspect_mentions: pd.DataFrame) -> pd.DataFrame:
    if aspect_mentions.empty:
        return pd.DataFrame(columns=["product_category", "aspect", "negative_mentions", "negative_intensity", "criticality"])

    negative = aspect_mentions[aspect_mentions["sentiment_score"] < 0].copy()
    if negative.empty:
        return pd.DataFrame(columns=["product_category", "aspect", "negative_mentions", "negative_intensity", "criticality"])

    heatmap = (
        negative.groupby(["product_category", "aspect"])
        .agg(
            negative_mentions=("aspect", "size"),
            negative_intensity=("sentiment_score", lambda values: abs(values.mean())),
        )
        .reset_index()
    )
    heatmap["criticality"] = heatmap["negative_mentions"] * heatmap["negative_intensity"]
    return heatmap.sort_values("criticality", ascending=False).reset_index(drop=True)


def build_dashboard_snapshot(
    reviews: pd.DataFrame,
    aspect_matrix: pd.DataFrame,
    pain_points: pd.DataFrame,
    churn_watchlist: pd.DataFrame,
) -> dict[str, object]:
    counts = reviews["sentiment_label"].value_counts()
    top_pain_point = "No critical issue found"
    if not aspect_matrix.empty:
        top_pain_point = f"{aspect_matrix.iloc[0]['aspect']} in {aspect_matrix.iloc[0]['product_category']}"

    top_topic = "No topic data"
    if not pain_points.empty:
        top_topic = pain_points.iloc[0]["topic_label"]

    return {
        "total_reviews": int(len(reviews)),
        "positive_reviews": int(counts.get("positive", 0)),
        "neutral_reviews": int(counts.get("neutral", 0)),
        "negative_reviews": int(counts.get("negative", 0)),
        "average_sentiment": round(float(reviews["sentiment_score"].mean()), 3),
        "top_pain_point": top_pain_point,
        "top_complaint_cluster": top_topic,
        "high_risk_churn_events": int(len(churn_watchlist)),
    }


def run_pipeline(num_reviews: int, seed: int, engine: str, force_refresh: bool) -> dict[str, Path]:
    raw_dir = PROJECT_ROOT / "data" / "raw"
    processed_dir = PROJECT_ROOT / "data" / "processed"
    processed_dir.mkdir(parents=True, exist_ok=True)

    raw_csv = ensure_raw_reviews(raw_dir, num_reviews=num_reviews, seed=seed, force_refresh=force_refresh)
    reviews = process_reviews(raw_csv, processed_dir, engine=engine)

    aspect_mentions, requirements = analyze_reviews(reviews)
    aspect_matrix = summarize_aspects(aspect_mentions)
    urgent_fixes = build_urgent_fixes(aspect_mentions, requirements, top_n=12)
    negative_reviews = reviews[reviews["sentiment_label"] == "negative"].copy()
    pain_points = build_pain_point_topics(negative_reviews, num_topics=5)
    churn_watchlist = compute_churn_watchlist(reviews)
    sentiment_velocity = build_sentiment_velocity(reviews)
    sentiment_pulse = build_sentiment_pulse(reviews)
    pain_point_heatmap = build_pain_point_heatmap(aspect_mentions)
    snapshot = build_dashboard_snapshot(reviews, aspect_matrix, pain_points, churn_watchlist)

    outputs = {
        "reviews_enriched": processed_dir / "reviews_enriched.csv",
        "aspect_mentions": processed_dir / "aspect_mentions.csv",
        "aspect_matrix": processed_dir / "aspect_matrix.csv",
        "requirements": processed_dir / "requirements.csv",
        "urgent_fixes": processed_dir / "urgent_fixes.csv",
        "pain_points": processed_dir / "pain_points.csv",
        "pain_point_heatmap": processed_dir / "pain_point_heatmap.csv",
        "sentiment_velocity": processed_dir / "sentiment_velocity.csv",
        "sentiment_pulse": processed_dir / "sentiment_pulse.csv",
        "churn_watchlist": processed_dir / "churn_watchlist.csv",
        "dashboard_snapshot": processed_dir / "dashboard_snapshot.json",
    }

    aspect_mentions.to_csv(outputs["aspect_mentions"], index=False)
    aspect_matrix.to_csv(outputs["aspect_matrix"], index=False)
    requirements.to_csv(outputs["requirements"], index=False)
    urgent_fixes.to_csv(outputs["urgent_fixes"], index=False)
    pain_points.to_csv(outputs["pain_points"], index=False)
    pain_point_heatmap.to_csv(outputs["pain_point_heatmap"], index=False)
    sentiment_velocity.to_csv(outputs["sentiment_velocity"], index=False)
    sentiment_pulse.to_csv(outputs["sentiment_pulse"], index=False)
    churn_watchlist.to_csv(outputs["churn_watchlist"], index=False)
    outputs["dashboard_snapshot"].write_text(json.dumps(snapshot, indent=2), encoding="utf-8")

    return outputs


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the Customer Intelligence Nexus pipeline.")
    parser.add_argument("--num-reviews", type=int, default=1500, help="Number of demo reviews to generate when refreshing.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for demo data generation.")
    parser.add_argument(
        "--engine",
        choices=["auto", "spark", "pandas"],
        default="auto",
        help="Processing backend to use for the cleaning stage.",
    )
    parser.add_argument(
        "--force-refresh",
        action="store_true",
        help="Regenerate the raw review dataset before processing.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    arguments = parse_args()
    created_files = run_pipeline(
        num_reviews=arguments.num_reviews,
        seed=arguments.seed,
        engine=arguments.engine,
        force_refresh=arguments.force_refresh,
    )
    print("Pipeline complete. Generated artifacts:")
    for name, path in created_files.items():
        print(f"- {name}: {path}")

