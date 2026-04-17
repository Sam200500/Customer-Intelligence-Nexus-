from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

try:
    from wordcloud import WordCloud
    import matplotlib.pyplot as plt
except ImportError:  # pragma: no cover - dashboard fallback
    WordCloud = None
    plt = None


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
STOP_WORDS = {
    "about",
    "after",
    "again",
    "also",
    "and",
    "but",
    "because",
    "been",
    "before",
    "being",
    "could",
    "does",
    "feels",
    "from",
    "have",
    "into",
    "just",
    "needs",
    "overall",
    "really",
    "should",
    "still",
    "than",
    "that",
    "this",
    "very",
    "with",
}
SENTIMENT_COLORS = {
    "positive": "#1f8a70",
    "neutral": "#e6a93d",
    "negative": "#d1495b",
}


st.set_page_config(page_title="Customer Intelligence Nexus", layout="wide")


@st.cache_data(show_spinner=False)
def load_table(filename: str) -> pd.DataFrame:
    path = PROCESSED_DIR / filename
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


@st.cache_data(show_spinner=False)
def load_snapshot() -> dict[str, object]:
    path = PROCESSED_DIR / "dashboard_snapshot.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def inject_styles() -> None:
    st.markdown(
        """
        <style>
        [data-testid="stAppViewContainer"] {
            background:
                radial-gradient(circle at top left, rgba(255, 184, 108, 0.18), transparent 28%),
                radial-gradient(circle at top right, rgba(44, 122, 123, 0.16), transparent 30%),
                linear-gradient(180deg, #f7f3ea 0%, #eef5f3 55%, #f9f7f0 100%);
        }
        .block-container {
            max-width: 1280px;
            padding-top: 1.2rem;
            padding-bottom: 2rem;
        }
        h1, h2, h3 {
            font-family: "Bahnschrift", "Trebuchet MS", sans-serif;
            color: #103b40;
        }
        .hero {
            background: linear-gradient(135deg, rgba(16, 59, 64, 0.96), rgba(32, 110, 103, 0.88));
            border: 1px solid rgba(255,255,255,0.08);
            border-radius: 26px;
            padding: 1.4rem 1.6rem;
            color: white;
            margin-bottom: 1.2rem;
            box-shadow: 0 18px 40px rgba(16, 59, 64, 0.16);
        }
        .hero h1 {
            color: white;
            margin-bottom: 0.3rem;
        }
        .hero p {
            margin: 0;
            color: rgba(255,255,255,0.88);
            font-size: 1rem;
        }
        .metric-card {
            background: rgba(255,255,255,0.78);
            border: 1px solid rgba(16, 59, 64, 0.1);
            border-radius: 18px;
            padding: 0.9rem 1rem;
            box-shadow: 0 10px 24px rgba(16, 59, 64, 0.06);
        }
        .metric-card .label {
            color: #547072;
            font-size: 0.86rem;
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }
        .metric-card .value {
            color: #11383d;
            font-size: 1.7rem;
            font-weight: 700;
            line-height: 1.2;
        }
        .metric-card .note {
            color: #6b7f7f;
            font-size: 0.85rem;
        }
        .section-card {
            background: rgba(255,255,255,0.76);
            border: 1px solid rgba(16, 59, 64, 0.1);
            border-radius: 22px;
            padding: 0.8rem 1rem 0.2rem;
            box-shadow: 0 8px 26px rgba(16, 59, 64, 0.05);
        }
        .fix-card {
            background: linear-gradient(180deg, rgba(255,247,234,0.92), rgba(255,255,255,0.92));
            border-left: 6px solid #d1495b;
            border-radius: 14px;
            padding: 0.85rem 0.95rem;
            margin-bottom: 0.75rem;
        }
        .fix-card strong {
            color: #962c3d;
        }
        .small-note {
            color: #597174;
            font-size: 0.88rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def metric_card(label: str, value: str, note: str) -> str:
    return f"""
    <div class="metric-card">
        <div class="label">{label}</div>
        <div class="value">{value}</div>
        <div class="note">{note}</div>
    </div>
    """


def create_wordcloud(texts: pd.Series) -> None:
    combined_text = " ".join(texts.astype(str)).lower()
    tokens = [token for token in re.findall(r"\b[a-z][a-z0-9-]+\b", combined_text) if token not in STOP_WORDS]

    if not tokens:
        st.info("Not enough text to build a word cloud for the current filters.")
        return

    if WordCloud is not None and plt is not None:
        frequencies = Counter(tokens)
        cloud = WordCloud(
            width=1200,
            height=500,
            background_color="white",
            colormap="cividis",
            collocations=False,
        ).generate_from_frequencies(frequencies)
        figure, axis = plt.subplots(figsize=(10, 4))
        axis.imshow(cloud, interpolation="bilinear")
        axis.axis("off")
        st.pyplot(figure)
        plt.close(figure)
        return

    top_terms = Counter(tokens).most_common(12)
    fallback = pd.DataFrame(top_terms, columns=["term", "count"])
    fig = px.bar(
        fallback,
        x="count",
        y="term",
        orientation="h",
        color="count",
        color_continuous_scale=["#ffc15e", "#ff8b3d", "#d1495b"],
    )
    fig.update_layout(height=360, margin=dict(l=0, r=0, t=10, b=0), coloraxis_showscale=False)
    st.plotly_chart(fig, use_container_width=True)


inject_styles()

reviews = load_table("reviews_enriched.csv")
aspect_mentions = load_table("aspect_mentions.csv")
urgent_fixes = load_table("urgent_fixes.csv")
pain_points = load_table("pain_points.csv")
churn_watchlist = load_table("churn_watchlist.csv")
snapshot = load_snapshot()

if reviews.empty:
    st.warning("Pipeline outputs were not found. Run `python engine/pipeline.py --engine auto` from the project root first.")
    st.stop()

reviews["review_date"] = pd.to_datetime(reviews["review_date"])
reviews["review_text_display"] = (
    reviews["review_text_original"].fillna(reviews["review_text"])
    if "review_text_original" in reviews.columns
    else reviews["review_text"]
)

st.markdown(
    """
    <div class="hero">
        <h1>Customer Intelligence Nexus</h1>
        <p>
            A command center for sentiment pulse, aspect failures, requirement gaps, and churn risk across
            e-commerce products.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.sidebar.header("Mission Filters")
category_options = sorted(reviews["product_category"].dropna().unique().tolist())
selected_categories = st.sidebar.multiselect(
    "Product Categories",
    options=category_options,
    default=category_options,
)

category_filtered = reviews[reviews["product_category"].isin(selected_categories)] if selected_categories else reviews
product_options = sorted(category_filtered["product_name"].dropna().unique().tolist())
selected_products = st.sidebar.multiselect(
    "Products",
    options=product_options,
    default=product_options,
)

rating_options = sorted(int(value) for value in reviews["rating"].dropna().unique())
selected_ratings = st.sidebar.multiselect("Ratings", options=rating_options, default=rating_options)
wordcloud_mode = st.sidebar.selectbox("Word Cloud Focus", options=["Negative Reviews", "All Reviews", "Positive Reviews"])

min_date = reviews["review_date"].min().date()
max_date = reviews["review_date"].max().date()
selected_dates = st.sidebar.date_input("Review Window", value=(min_date, max_date), min_value=min_date, max_value=max_date)

if isinstance(selected_dates, tuple) and len(selected_dates) == 2:
    start_date, end_date = selected_dates
else:
    start_date, end_date = min_date, max_date

filtered_reviews = reviews.copy()
filtered_reviews = filtered_reviews[filtered_reviews["product_category"].isin(selected_categories)] if selected_categories else filtered_reviews
filtered_reviews = filtered_reviews[filtered_reviews["product_name"].isin(selected_products)] if selected_products else filtered_reviews
filtered_reviews = filtered_reviews[filtered_reviews["rating"].isin(selected_ratings)] if selected_ratings else filtered_reviews
filtered_reviews = filtered_reviews[
    (filtered_reviews["review_date"].dt.date >= start_date) & (filtered_reviews["review_date"].dt.date <= end_date)
]

filtered_aspects = aspect_mentions[aspect_mentions["review_id"].isin(filtered_reviews["review_id"])] if not aspect_mentions.empty else pd.DataFrame()
filtered_urgent_fixes = urgent_fixes[urgent_fixes["product_category"].isin(selected_categories)] if not urgent_fixes.empty else pd.DataFrame()
filtered_churn = churn_watchlist[churn_watchlist["review_id"].isin(filtered_reviews["review_id"])] if not churn_watchlist.empty else pd.DataFrame()

if filtered_reviews.empty:
    st.error("No reviews match the current filters. Adjust the sidebar selections to continue.")
    st.stop()

counts = filtered_reviews["sentiment_label"].value_counts()
avg_sentiment = filtered_reviews["sentiment_score"].mean()
positive_share = counts.get("positive", 0) / len(filtered_reviews)
critical_events = len(filtered_churn)

card1, card2, card3, card4 = st.columns(4)
with card1:
    st.markdown(metric_card("Reviews in scope", f"{len(filtered_reviews):,}", "Current slice of the customer voice"), unsafe_allow_html=True)
with card2:
    st.markdown(metric_card("Positive share", f"{positive_share:.0%}", "Portion of reviews with favorable sentiment"), unsafe_allow_html=True)
with card3:
    st.markdown(metric_card("Average sentiment", f"{avg_sentiment:+.2f}", "Composite polarity across the selected reviews"), unsafe_allow_html=True)
with card4:
    st.markdown(metric_card("High-risk churn", f"{critical_events}", "Events flagged by the frustration index"), unsafe_allow_html=True)

top_pain_line = snapshot.get("top_pain_point", "Derived from the active filters")
st.caption(f"Primary pressure point: {top_pain_line}")

row1_left, row1_right = st.columns((1.0, 1.4))

with row1_left:
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.subheader("Sentiment Pulse")
    pulse = (
        filtered_reviews["sentiment_label"].value_counts().rename_axis("sentiment_label").reset_index(name="count")
    )
    pulse["sentiment_label"] = pulse["sentiment_label"].str.title()
    fig = px.pie(
        pulse,
        values="count",
        names="sentiment_label",
        hole=0.55,
        color="sentiment_label",
        color_discrete_map={"Positive": SENTIMENT_COLORS["positive"], "Neutral": SENTIMENT_COLORS["neutral"], "Negative": SENTIMENT_COLORS["negative"]},
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    fig.update_layout(height=360, margin=dict(l=0, r=0, t=10, b=0), legend_title_text="")
    st.plotly_chart(fig, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

with row1_right:
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.subheader("Velocity Graph")
    velocity = filtered_reviews.copy()
    velocity["month"] = velocity["review_date"].dt.to_period("M").astype(str)
    velocity_view = (
        velocity.groupby(["month", "product_category"])
        .agg(avg_sentiment=("sentiment_score", "mean"), review_volume=("review_id", "size"))
        .reset_index()
    )
    fig = px.line(
        velocity_view,
        x="month",
        y="avg_sentiment",
        color="product_category",
        markers=True,
        hover_data=["review_volume"],
        color_discrete_sequence=["#1f8a70", "#ff8b3d", "#0f4c5c", "#d1495b", "#7a9e7e"],
    )
    fig.update_layout(height=360, margin=dict(l=0, r=0, t=10, b=0), yaxis_title="Average sentiment")
    st.plotly_chart(fig, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

row2_left, row2_right = st.columns((1.2, 1.0))

with row2_left:
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.subheader("Pain-Point Heatmap")
    if filtered_aspects.empty:
        st.info("Aspect-level records are not available for the selected filters.")
    else:
        negative_aspects = filtered_aspects[filtered_aspects["sentiment_score"] < 0].copy()
        if negative_aspects.empty:
            st.success("No negative aspect clusters appear in the current filter slice.")
        else:
            heatmap = (
                negative_aspects.groupby(["product_category", "aspect"])
                .agg(criticality=("sentiment_score", lambda values: abs(values.mean()) * len(values)))
                .reset_index()
            )
            fig = px.density_heatmap(
                heatmap,
                x="aspect",
                y="product_category",
                z="criticality",
                color_continuous_scale=["#fff2d8", "#ffb76b", "#d1495b"],
            )
            fig.update_layout(height=380, margin=dict(l=0, r=0, t=10, b=0), coloraxis_colorbar_title="Pressure")
            st.plotly_chart(fig, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

with row2_right:
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.subheader("Word Cloud")
    if wordcloud_mode == "Negative Reviews":
        wordcloud_source = filtered_reviews[filtered_reviews["sentiment_label"] == "negative"]["review_text_display"]
    elif wordcloud_mode == "Positive Reviews":
        wordcloud_source = filtered_reviews[filtered_reviews["sentiment_label"] == "positive"]["review_text_display"]
    else:
        wordcloud_source = filtered_reviews["review_text_display"]
    create_wordcloud(wordcloud_source)
    st.markdown("</div>", unsafe_allow_html=True)

row3_left, row3_right = st.columns((1.15, 0.85))

with row3_left:
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.subheader("Aspect-Sentiment Matrix")
    if filtered_aspects.empty:
        st.info("Aspect summary will appear here after the pipeline generates aspect mentions.")
    else:
        matrix = (
            filtered_aspects.groupby("aspect")
            .agg(
                mentions=("aspect", "size"),
                avg_sentiment=("sentiment_score", "mean"),
                negative_mentions=("sentiment_score", lambda values: int((values < 0).sum())),
            )
            .reset_index()
            .sort_values(["avg_sentiment", "mentions"], ascending=[True, False])
        )
        matrix["status"] = matrix["avg_sentiment"].apply(
            lambda value: "Critical" if value <= -0.25 else "Watch" if value < 0 else "Healthy"
        )
        st.dataframe(
            matrix.rename(
                columns={
                    "aspect": "Aspect",
                    "mentions": "Mentions",
                    "avg_sentiment": "Avg Sentiment",
                    "negative_mentions": "Negative Mentions",
                    "status": "Status",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )
    st.markdown("</div>", unsafe_allow_html=True)

with row3_right:
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.subheader("Top 5 Urgent Fixes")
    if filtered_urgent_fixes.empty:
        st.info("Requirement extraction has not produced urgent fixes for the current filter slice.")
    else:
        for record in filtered_urgent_fixes.head(5).itertuples(index=False):
            st.markdown(
                f"""
                <div class="fix-card">
                    <strong>{record.aspect}</strong><br/>
                    {record.requirement_phrase}<br/>
                    <span class="small-note">{record.product_category} | mentions: {int(record.mentions)} | urgency: {record.urgency_score:.2f}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
    st.markdown("</div>", unsafe_allow_html=True)

row4_left, row4_right = st.columns((1.0, 1.0))

with row4_left:
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.subheader("Complaint Clusters")
    if pain_points.empty:
        st.info("Topic modeling output will appear here once negative review clusters are generated.")
    else:
        fig = px.bar(
            pain_points,
            x="volume",
            y="topic_label",
            color="dominant_category",
            orientation="h",
            color_discrete_sequence=["#0f4c5c", "#1f8a70", "#ff8b3d", "#d1495b", "#7a9e7e"],
            hover_data=["keywords"],
        )
        fig.update_layout(height=360, margin=dict(l=0, r=0, t=10, b=0), xaxis_title="Review volume", yaxis_title="")
        st.plotly_chart(fig, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

with row4_right:
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.subheader("High-Risk Churn Watchlist")
    if filtered_churn.empty:
        st.success("No critical churn-risk events are present in this filter slice.")
    else:
        display = filtered_churn[
            [
                "customer_id",
                "product_name",
                "product_category",
                "rating",
                "frustration_index",
                "helpfulness_votes",
                "review_text",
            ]
        ].head(10)
        st.dataframe(
            display.rename(
                columns={
                    "customer_id": "Customer",
                    "product_name": "Product",
                    "product_category": "Category",
                    "rating": "Rating",
                    "frustration_index": "Frustration Index",
                    "helpfulness_votes": "Helpful Votes",
                    "review_text": "Review",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )
    st.markdown("</div>", unsafe_allow_html=True)
