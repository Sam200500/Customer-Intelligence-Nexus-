"""
Competitor Benchmarking Module

Scrapes and analyzes competitor reviews for comparative market intelligence.
Creates side-by-side benchmarks and competitive advantage analysis.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Optional

import pandas as pd
import plotly.graph_objects as go
import plotly.express as px


def calculate_sentiment_metrics(reviews: pd.DataFrame) -> dict:
    """Calculate key sentiment metrics for a product."""
    total_reviews = len(reviews)
    positive_share = (reviews["sentiment_label"] == "positive").mean()
    negative_share = (reviews["sentiment_label"] == "negative").mean()
    avg_sentiment = reviews["sentiment_score"].mean()
    verified_share = reviews.get("verified_purchase", pd.Series([True])).mean()
    
    return {
        "total_reviews": total_reviews,
        "positive_share": positive_share,
        "negative_share": negative_share,
        "avg_sentiment": avg_sentiment,
        "verified_share": verified_share,
        "avg_rating": reviews.get("rating", pd.Series([0])).mean(),
        "churn_risk_count": len(reviews[reviews.get("frustration_index", 0) > 0.7]) if "frustration_index" in reviews.columns else 0,
    }


def benchmark_against_competitors(
    our_reviews: pd.DataFrame,
    competitor_reviews: dict[str, pd.DataFrame],
) -> pd.DataFrame:
    """
    Create competitive benchmark comparison.
    
    Args:
        our_reviews: Our product reviews
        competitor_reviews: Dictionary mapping competitor names to their reviews
        
    Returns:
        DataFrame with comparative metrics
    """
    benchmarks = []
    
    # Add our product
    our_metrics = calculate_sentiment_metrics(our_reviews)
    benchmarks.append({
        "Product": "Our Product",
        "Total Reviews": our_metrics["total_reviews"],
        "Positive%": our_metrics["positive_share"] * 100,
        "Negative%": our_metrics["negative_share"] * 100,
        "Avg Sentiment": our_metrics["avg_sentiment"],
        "Avg Rating": our_metrics["avg_rating"],
        "Verified Purchase%": our_metrics["verified_share"] * 100,
    })
    
    # Add competitors
    for product_name, reviews in competitor_reviews.items():
        metrics = calculate_sentiment_metrics(reviews)
        benchmarks.append({
            "Product": product_name,
            "Total Reviews": metrics["total_reviews"],
            "Positive%": metrics["positive_share"] * 100,
            "Negative%": metrics["negative_share"] * 100,
            "Avg Sentiment": metrics["avg_sentiment"],
            "Avg Rating": metrics["avg_rating"],
            "Verified Purchase%": metrics["verified_share"] * 100,
        })
    
    return pd.DataFrame(benchmarks)


def create_competitive_radar_chart(
    our_reviews: pd.DataFrame,
    competitor_reviews: dict[str, pd.DataFrame],
    aspects: list[str],
) -> go.Figure:
    """
    Create radar chart comparing our product against competitors across aspects.
    """
    
    def calculate_aspect_sentiment(reviews: pd.DataFrame, aspect: str) -> float:
        """Calculate average sentiment for an aspect."""
        if "aspect" in reviews.columns:
            aspect_data = reviews[reviews["aspect"].str.lower().str.contains(aspect.lower(), na=False)]
            if not aspect_data.empty:
                return aspect_data["sentiment_score"].mean()
        return 0
    
    categories = aspects
    
    # Our product
    our_values = [calculate_aspect_sentiment(our_reviews, aspect) for aspect in categories]
    
    # Create figure
    fig = go.Figure()
    
    fig.add_trace(go.Scatterpolar(
        r=our_values,
        theta=categories,
        fill='toself',
        name='Our Product',
        line_color='#0066cc',
    ))
    
    # Add competitors
    colors = ['#ef4444', '#f59e0b', '#10b981', '#8b5cf6']
    for idx, (product_name, reviews) in enumerate(competitor_reviews.items()):
        comp_values = [calculate_aspect_sentiment(reviews, aspect) for aspect in categories]
        fig.add_trace(go.Scatterpolar(
            r=comp_values,
            theta=categories,
            fill='toself',
            name=product_name,
            line_color=colors[idx % len(colors)],
        ))
    
    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[-1, 1]
            )
        ),
        showlegend=True,
        title="Competitive Sentiment Analysis by Aspect",
        height=500,
    )
    
    return fig


def create_market_positioning_chart(
    benchmark_df: pd.DataFrame,
) -> go.Figure:
    """Create scatter plot showing market positioning."""
    fig = px.scatter(
        benchmark_df,
        x="Avg Sentiment",
        y="Positive%",
        size="Total Reviews",
        hover_name="Product",
        hover_data=["Negative%", "Avg Rating"],
        color="Product",
        title="Market Positioning: Sentiment vs Positivity",
        labels={
            "Avg Sentiment": "Average Sentiment Score",
            "Positive%": "Positive Review %",
        },
    )
    
    fig.update_layout(height=500, hovermode='closest')
    
    return fig


def identify_competitive_gaps(
    our_reviews: pd.DataFrame,
    competitor_reviews: dict[str, pd.DataFrame],
    aspect_column: str = "aspect",
) -> list[dict]:
    """
    Identify gaps where competitors score better.
    
    Returns:
        List of opportunities to improve relative to competitors
    """
    opportunities = []
    
    if aspect_column not in our_reviews.columns:
        return opportunities
    
    our_aspects = our_reviews.groupby(aspect_column)["sentiment_score"].mean()
    
    for competitor_name, comp_reviews in competitor_reviews.items():
        if aspect_column not in comp_reviews.columns:
            continue
        
        comp_aspects = comp_reviews.groupby(aspect_column)["sentiment_score"].mean()
        
        for aspect in set(our_aspects.index) & set(comp_aspects.index):
            our_sentiment = our_aspects[aspect]
            comp_sentiment = comp_aspects[aspect]
            
            if comp_sentiment - our_sentiment > 0.2:
                opportunities.append({
                    "aspect": aspect,
                    "competitor": competitor_name,
                    "gap": comp_sentiment - our_sentiment,
                    "our_sentiment": our_sentiment,
                    "competitor_sentiment": comp_sentiment,
                })
    
    return sorted(opportunities, key=lambda x: x["gap"], reverse=True)[:5]


def create_benchmark_summary_report(
    our_reviews: pd.DataFrame,
    competitor_reviews: dict[str, pd.DataFrame],
) -> str:
    """Generate executive summary of competitive positioning."""
    
    our_metrics = calculate_sentiment_metrics(our_reviews)
    
    report = f"""
COMPETITIVE MARKET INTELLIGENCE REPORT
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

OUR POSITION:
- Total Reviews Analyzed: {our_metrics['total_reviews']:,}
- Average Sentiment Score: {our_metrics['avg_sentiment']:.3f}
- Positive Review Share: {our_metrics['positive_share']:.1%}
- Negative Review Share: {our_metrics['negative_share']:.1%}
- Average Product Rating: {our_metrics['avg_rating']:.2f}

COMPETITIVE LANDSCAPE:
"""
    
    for comp_name, comp_reviews in competitor_reviews.items():
        comp_metrics = calculate_sentiment_metrics(comp_reviews)
        sentiment_delta = our_metrics["avg_sentiment"] - comp_metrics["avg_sentiment"]
        position = "leading" if sentiment_delta > 0 else "trailing"
        
        report += f"\n{comp_name}:\n"
        report += f"  - Avg Sentiment: {comp_metrics['avg_sentiment']:.3f} (we are {abs(sentiment_delta):.3f} {position})\n"
        report += f"  - Positive Share: {comp_metrics['positive_share']:.1%}\n"
    
    report += "\n\nRECOMMENDATIONS:\n"
    report += "1. Focus on aspects where competitors have 0.2+ sentiment advantage\n"
    report += "2. Leverage strengths in positive-sentiment aspects in marketing\n"
    report += "3. Monitor competitor improvements in real-time for market share threats\n"
    
    return report
