from __future__ import annotations

import numpy as np
import pandas as pd


def compute_churn_watchlist(reviews: pd.DataFrame, threshold: float = 1.45) -> pd.DataFrame:
    if reviews.empty:
        return pd.DataFrame(
            columns=[
                "review_id",
                "customer_id",
                "product_name",
                "product_category",
                "rating",
                "sentiment_label",
                "frustration_index",
                "churn_risk",
            ]
        )

    work = reviews.copy()
    work["reviewer_volume"] = work.groupby("customer_id")["review_id"].transform("count")
    work["sentiment_penalty"] = work["sentiment_score"].clip(upper=0).abs()
    work["helpfulness_factor"] = 1 + np.log1p(work["helpfulness_votes"].fillna(0))
    work["verified_factor"] = np.where(work["verified_purchase"].fillna(False), 1.2, 1.0)
    work["reviewer_volume_factor"] = 1 + work["reviewer_volume"].clip(upper=10) / 10
    work["frustration_index"] = (
        work["sentiment_penalty"]
        * work["helpfulness_factor"]
        * work["verified_factor"]
        * work["reviewer_volume_factor"]
    )
    if "review_text_original" in work.columns:
        work["review_text"] = work["review_text_original"].fillna(work["review_text"])

    bins = [-0.01, 0.5, 1.1, 1.8, 100]
    labels = ["low", "moderate", "high", "critical"]
    work["churn_risk"] = pd.cut(work["frustration_index"], bins=bins, labels=labels)

    filtered = work[(work["sentiment_score"] < 0) & (work["frustration_index"] >= threshold)].copy()
    columns = [
        "review_id",
        "customer_id",
        "product_name",
        "product_category",
        "review_date",
        "rating",
        "verified_purchase",
        "helpfulness_votes",
        "sentiment_label",
        "sentiment_score",
        "frustration_index",
        "churn_risk",
        "review_text",
    ]
    return filtered.sort_values("frustration_index", ascending=False)[columns].reset_index(drop=True)
