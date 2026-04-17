from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from textwrap import shorten

import pandas as pd
import plotly.express as px
import streamlit as st

try:
    from wordcloud import WordCloud
    import matplotlib.pyplot as plt
except ImportError:  # pragma: no cover
    WordCloud = None
    plt = None


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
COLORS = {
    "primary": "#1a3a52",
    "secondary": "#475569",
    "accent": "#0066cc",
    "success": "#10b981",
    "warning": "#f59e0b",
    "danger": "#ef4444",
    "light": "#f8fafc",
    "border": "#e2e8f0",
    "text": "#1e293b",
    "text_secondary": "#64748b",
}
STOP_WORDS = {
    "about", "after", "again", "also", "and", "because", "been", "before", "could", "from",
    "have", "into", "just", "needs", "overall", "really", "should", "still", "than", "that",
    "their", "there", "these", "this", "very", "with", "would",
}
SENTIMENT_COLORS = {
    "positive": COLORS["success"],
    "neutral": COLORS["warning"],
    "negative": COLORS["danger"],
}


st.set_page_config(page_title="Customer Intelligence Nexus", layout="wide")


@st.cache_data(show_spinner=False)
def load_table(filename: str) -> pd.DataFrame:
    path = PROCESSED_DIR / filename
    return pd.read_csv(path) if path.exists() else pd.DataFrame()


@st.cache_data(show_spinner=False)
def load_snapshot() -> dict[str, object]:
    path = PROCESSED_DIR / "dashboard_snapshot.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def css() -> None:
    st.markdown(
        f"""
        <style>
        * {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; }}
        [data-testid="stAppViewContainer"] {{
            background: {COLORS["light"]};
        }}
        [data-testid="stSidebar"] {{
            background: white;
            border-right: 1px solid {COLORS["border"]};
        }}
        [data-testid="stSidebar"] * {{ color: {COLORS["text"]}; }}
        .block-container {{ max-width: 1400px; padding-top: 2rem; padding-bottom: 3rem; }}
        h1, h2, h3 {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto; font-weight: 700; color: {COLORS["primary"]}; }}
        .hero {{
            background: linear-gradient(135deg, {COLORS["primary"]}, {COLORS["accent"]});
            color: white; border-radius: 12px; padding: 2rem 2.5rem; min-height: 220px;
            box-shadow: 0 4px 16px rgba(26, 58, 82, 0.12);
        }}
        .eyebrow {{ color: {COLORS["warning"]}; text-transform: uppercase; letter-spacing: .1em; font-size: 0.75rem; font-weight: 700; margin-bottom: 0.5rem; }}
        .hero h1 {{ color: white; font-size: 2.2rem; line-height: 1.2; margin: 0.5rem 0 1rem 0; }}
        .hero p {{ color: rgba(255,255,255, 0.9); font-size: 0.95rem; line-height: 1.6; margin: 0; }}
        .pill-row {{ display:flex; flex-wrap:wrap; gap: 0.75rem; margin-top: 1.25rem; }}
        .pill {{ background: rgba(255,255,255, 0.15); border: 1px solid rgba(255,255,255, 0.25); padding: 0.5rem 1rem; border-radius: 20px; font-size: 0.85rem; color: white; }}
        .brief, .card {{
            background: white; border: 1px solid {COLORS["border"]}; border-radius: 12px;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
        }}
        .brief {{ padding: 1.5rem; height: 100%; }}
        .brief .label, .metric .label {{ color: {COLORS["text_secondary"]}; font-size: 0.75rem; letter-spacing: 0.05em; text-transform: uppercase; font-weight: 700; margin-bottom: 0.5rem; }}
        .brief .value {{ color: {COLORS["primary"]}; font-size: 1.25rem; font-weight: 800; margin: 0.5rem 0 0.75rem 0; }}
        .brief .copy {{ color: {COLORS["text_secondary"]}; font-size: 0.9rem; line-height: 1.5; }}
        .mini-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.75rem; margin-top: 1rem; }}
        .mini {{ background: {COLORS["light"]}; border: 1px solid {COLORS["border"]}; border-radius: 8px; padding: 0.75rem; }}
        .mini .label {{ font-size: 0.7rem; }}
        .mini .value {{ color: {COLORS["primary"]}; font-weight: 800; margin-top: 0.5rem; font-size: 0.95rem; }}
        .metric {{ padding: 1.25rem; min-height: 130px; background: white; border: 1px solid {COLORS["border"]}; border-radius: 10px; }}
        .metric .label {{ color: {COLORS["text_secondary"]}; font-size: 0.75rem; text-transform: uppercase; font-weight: 700; }}
        .metric .value {{ color: {COLORS["primary"]}; font-size: 2rem; font-weight: 800; line-height: 1; margin: 0.5rem 0; }}
        .metric .note {{ color: {COLORS["text_secondary"]}; font-size: 0.85rem; margin-top: 0.5rem; }}
        .section {{ padding: 0; }}
        .section .title {{ color: {COLORS["primary"]}; font-size: 1.25rem; font-weight: 700; margin-bottom: 0.25rem; }}
        .section .note {{ color: {COLORS["text_secondary"]}; font-size: 0.9rem; margin-bottom: 1rem; }}
        .fix {{
            border-left: 4px solid {COLORS["danger"]}; background: #fef2f2;
            border-radius: 8px; padding: 1rem; margin-bottom: 0.75rem;
        }}
        .fix .aspect {{ color: {COLORS["danger"]}; font-weight: 700; margin-bottom: 0.25rem; }}
        .fix .phrase {{ color: {COLORS["text"]}; font-size: 0.98rem; margin-bottom: 0.5rem; }}
        .fix .meta, .review .meta {{ color: {COLORS["text_secondary"]}; font-size: 0.8rem; }}
        .review {{ background: white; border: 1px solid {COLORS["border"]}; border-radius: 8px; padding: 1rem; margin-bottom: 0.75rem; }}
        .review .title {{ color: {COLORS["primary"]}; font-weight: 700; margin: 0.5rem 0; }}
        .review .text {{ color: {COLORS["text_secondary"]}; line-height: 1.5; }}
        .stTabs [data-baseweb="tab-list"] {{
            gap: 0.5rem; background: transparent; border-bottom: 2px solid {COLORS["border"]}; padding: 0;
        }}
        .stTabs [data-baseweb="tab"] {{ height: 48px; border-radius: 0; font-weight: 600; color: {COLORS["text_secondary"]}; border-bottom: 2px solid transparent; margin-bottom: -2px; }}
        .stTabs [aria-selected="true"] {{ background: transparent; color: {COLORS["primary"]} !important; border-bottom-color: {COLORS["accent"]} !important; }}
        /* Multiselect Tags Styling */
        [data-baseweb="tag"] {{ background-color: {COLORS["accent"]} !important; }}\n        [data-baseweb="tag"] span {{ color: white !important; }}\n        [data-testid="stMultiSelect"] [data-baseweb="tag"] {{ background-color: {COLORS["accent"]} !important; border: 1px solid {COLORS["accent"]} !important; }}\n        [data-testid="stMultiSelect"] [data-baseweb="tag"] span {{ color: white !important; font-weight: 600; }}\n        [data-testid="stMultiSelect"] [data-baseweb="tag"] svg {{ color: white !important; }}
        /* Select Box */
        [data-testid="stSelectbox"] [data-baseweb="select"] {{ border-color: {COLORS["border"]} !important; }}\n        [data-testid="stRadio"] label {{ color: {COLORS["text"]} !important; }}\n        [data-testid="stRadio"] [data-baseweb="radio"] {{ border-color: {COLORS["accent"]} !important; }}\n        @media (max-width: 900px) {{ .hero h1 {{ font-size: 1.75rem; }} .mini-grid {{ grid-template-columns: 1fr; }} }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def themed(fig, height: int = 360):
    fig.update_layout(
        height=height,
        margin=dict(l=0, r=0, t=10, b=0),
        paper_bgcolor="white",
        plot_bgcolor="rgba(248, 250, 252, 0.5)",
        font=dict(color=COLORS["text"], family="-apple-system, BlinkMacSystemFont, 'Segoe UI'"),
        legend_title_text="",
        showlegend=True,
    )
    fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor="rgba(226, 232, 240, 0.5)")
    fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor="rgba(226, 232, 240, 0.5)")
    return fig


def metric_card(label: str, value: str, note: str) -> str:
    return f'<div class="metric"><div class="label">{label}</div><div class="value">{value}</div><div class="note">{note}</div></div>'


def section_header(title: str, note: str) -> str:
    return f'<div class="title">{title}</div><div class="note">{note}</div>'


def wordcloud(texts: pd.Series) -> None:
    tokens = [token for token in re.findall(r"\b[a-z][a-z0-9-]+\b", " ".join(texts.astype(str)).lower()) if token not in STOP_WORDS]
    if not tokens:
        st.info("Not enough text to build a word cloud for the current filters.")
        return
    if WordCloud is not None and plt is not None:
        cloud = WordCloud(width=1200, height=520, background_color=COLORS["light"], colormap="viridis", collocations=False).generate_from_frequencies(Counter(tokens))
        fig, axis = plt.subplots(figsize=(10, 4.2))
        axis.imshow(cloud, interpolation="bilinear")
        axis.axis("off")
        st.pyplot(fig)
        plt.close(fig)
        return
    top_terms = pd.DataFrame(Counter(tokens).most_common(12), columns=["term", "count"])
    fig = px.bar(top_terms, x="count", y="term", orientation="h", color="count", color_continuous_scale=[COLORS["warning"], COLORS["accent"], COLORS["danger"]])
    fig.update_layout(coloraxis_showscale=False)
    st.plotly_chart(themed(fig), use_container_width=True)


css()

reviews = load_table("reviews_enriched.csv")
aspect_mentions = load_table("aspect_mentions.csv")
urgent_fixes = load_table("urgent_fixes.csv")
pain_points = load_table("pain_points.csv")
churn_watchlist = load_table("churn_watchlist.csv")
requirements = load_table("requirements.csv")
snapshot = load_snapshot()

if reviews.empty:
    st.warning("Pipeline outputs were not found. Run `python engine/pipeline.py --engine auto` from the project root first.")
    st.stop()

reviews["review_date"] = pd.to_datetime(reviews["review_date"])
reviews["review_text_display"] = reviews["review_text_original"].fillna(reviews["review_text"]) if "review_text_original" in reviews.columns else reviews["review_text"]

st.sidebar.markdown("## Control Deck")
st.sidebar.caption("Tune the market lens before reading the customer story.")
categories = sorted(reviews["product_category"].dropna().unique().tolist())
selected_categories = st.sidebar.multiselect("Product Categories", categories, default=categories)
category_filtered = reviews[reviews["product_category"].isin(selected_categories)] if selected_categories else reviews
products = sorted(category_filtered["product_name"].dropna().unique().tolist())
selected_products = st.sidebar.multiselect("Products", products, default=products)
ratings = sorted(int(value) for value in reviews["rating"].dropna().unique())
selected_ratings = st.sidebar.multiselect("Ratings", ratings, default=ratings)
verified_mode = st.sidebar.radio("Purchase Lens", ["All Reviews", "Verified Only", "Unverified Only"])
wordcloud_mode = st.sidebar.selectbox("Word Cloud Focus", ["Negative Reviews", "All Reviews", "Positive Reviews"])
max_votes = int(reviews["helpfulness_votes"].fillna(0).max())
min_votes = st.sidebar.slider("Minimum Helpful Votes", 0, max_votes, 0)
min_date = reviews["review_date"].min().date()
max_date = reviews["review_date"].max().date()
selected_dates = st.sidebar.date_input("Review Window", value=(min_date, max_date), min_value=min_date, max_value=max_date)
start_date, end_date = selected_dates if isinstance(selected_dates, tuple) and len(selected_dates) == 2 else (min_date, max_date)

filtered_reviews = reviews.copy()
if selected_categories:
    filtered_reviews = filtered_reviews[filtered_reviews["product_category"].isin(selected_categories)]
if selected_products:
    filtered_reviews = filtered_reviews[filtered_reviews["product_name"].isin(selected_products)]
if selected_ratings:
    filtered_reviews = filtered_reviews[filtered_reviews["rating"].isin(selected_ratings)]
filtered_reviews = filtered_reviews[(filtered_reviews["review_date"].dt.date >= start_date) & (filtered_reviews["review_date"].dt.date <= end_date)]
filtered_reviews = filtered_reviews[filtered_reviews["helpfulness_votes"] >= min_votes]
if verified_mode == "Verified Only":
    filtered_reviews = filtered_reviews[filtered_reviews["verified_purchase"] == True]
elif verified_mode == "Unverified Only":
    filtered_reviews = filtered_reviews[filtered_reviews["verified_purchase"] == False]

if filtered_reviews.empty:
    st.error("No reviews match the current control deck. Relax the filters to continue.")
    st.stop()

filtered_aspects = aspect_mentions[aspect_mentions["review_id"].isin(filtered_reviews["review_id"])] if not aspect_mentions.empty else pd.DataFrame()
filtered_requirements = requirements[requirements["review_id"].isin(filtered_reviews["review_id"])] if not requirements.empty else pd.DataFrame()
filtered_fixes = urgent_fixes[urgent_fixes["product_category"].isin(filtered_reviews["product_category"].unique())] if not urgent_fixes.empty else pd.DataFrame()
filtered_pain = pain_points[pain_points["dominant_category"].isin(filtered_reviews["product_category"].unique())] if not pain_points.empty else pd.DataFrame()
filtered_churn = churn_watchlist[churn_watchlist["review_id"].isin(filtered_reviews["review_id"])] if not churn_watchlist.empty else pd.DataFrame()

counts = filtered_reviews["sentiment_label"].value_counts()
positive_share = counts.get("positive", 0) / len(filtered_reviews)
negative_share = counts.get("negative", 0) / len(filtered_reviews)
avg_sentiment = float(filtered_reviews["sentiment_score"].mean())
verified_share = float(filtered_reviews["verified_purchase"].mean())
aspect_summary = pd.DataFrame()
if not filtered_aspects.empty:
    aspect_summary = filtered_aspects.groupby("aspect").agg(
        mentions=("aspect", "size"),
        avg_sentiment=("sentiment_score", "mean"),
        negative_mentions=("sentiment_score", lambda values: int((values < 0).sum())),
    ).reset_index()
    aspect_summary["status"] = aspect_summary["avg_sentiment"].apply(lambda value: "Critical" if value <= -0.20 else "Watch" if value < 0 else "Healthy")
    aspect_summary = aspect_summary.sort_values(["avg_sentiment", "mentions"], ascending=[True, False]).reset_index(drop=True)

top_pain = aspect_summary.iloc[0]["aspect"] if not aspect_summary.empty else snapshot.get("top_pain_point", "No critical pain point")
top_asset = "No leading aspect found"
if not aspect_summary.empty:
    healthy = aspect_summary[aspect_summary["avg_sentiment"] > 0].sort_values(["avg_sentiment", "mentions"], ascending=[False, False])
    if not healthy.empty:
        top_asset = healthy.iloc[0]["aspect"]
top_cluster = filtered_pain.iloc[0]["topic_label"] if not filtered_pain.empty else snapshot.get("top_complaint_cluster", "No complaint cluster")

hero_left, hero_right = st.columns((1.7, 1.0))
with hero_left:
    st.markdown(
        f"""
        <div class="hero">
            <div class="eyebrow">Executive Intelligence Dashboard</div>
            <h1>Customer Intelligence Nexus</h1>
            <p>Real-time customer feedback analysis platform. Identify satisfaction trends, critical pain points, and churn risk signals.</p>
            <div class="pill-row">
                <span class="pill">{len(filtered_reviews):,} reviews in scope</span>
                <span class="pill">{len(filtered_reviews["product_name"].unique())} products</span>
                <span class="pill">{pd.Timestamp(start_date).strftime("%d %b %Y")} to {pd.Timestamp(end_date).strftime("%d %b %Y")}</span>
                <span class="pill">{verified_mode}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with hero_right:
    st.markdown(
        f"""
        <div class="brief">
            <div class="label">Market Brief</div>
            <div class="value">{top_pain}</div>
            <div class="copy">Top strength: <strong>{top_asset}</strong> | Primary concern: <strong>{top_cluster}</strong></div>
            <div class="mini-grid">
                <div class="mini"><div class="label">Verified Share</div><div class="value">{verified_share:.0%}</div></div>
                <div class="mini"><div class="label">Negative Share</div><div class="value">{negative_share:.0%}</div></div>
                <div class="mini"><div class="label">High-Risk Events</div><div class="value">{len(filtered_churn)}</div></div>
                <div class="mini"><div class="label">Avg Sentiment</div><div class="value">{avg_sentiment:+.2f}</div></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

m1, m2, m3, m4 = st.columns(4)
with m1:
    st.markdown(metric_card("Reviews In Scope", f"{len(filtered_reviews):,}", "Active customer voice after filtering"), unsafe_allow_html=True)
with m2:
    st.markdown(metric_card("Positive Share", f"{positive_share:.0%}", "Reviews reinforcing product-market fit"), unsafe_allow_html=True)
with m3:
    st.markdown(metric_card("Critical Churn Signals", f"{len(filtered_churn)}", "Reviews with elevated frustration index"), unsafe_allow_html=True)
with m4:
    st.markdown(metric_card("Products In Focus", f"{len(filtered_reviews['product_name'].unique())}", "SKUs inside the current narrative"), unsafe_allow_html=True)

overview_tab, aspect_tab, risk_tab = st.tabs(["Command Center", "Aspect Lab", "Risk Desk"])

with overview_tab:
    c1, c2 = st.columns((1.0, 1.4))
    with c1:
        st.markdown('<div class="card section">', unsafe_allow_html=True)
        st.markdown(section_header("Sentiment Pulse", "The emotional balance of the active customer voice."), unsafe_allow_html=True)
        pulse = filtered_reviews["sentiment_label"].value_counts().rename_axis("sentiment_label").reset_index(name="count")
        pulse["sentiment_label"] = pulse["sentiment_label"].str.title()
        fig = px.pie(pulse, values="count", names="sentiment_label", hole=.58, color="sentiment_label", color_discrete_map={"Positive": SENTIMENT_COLORS["positive"], "Neutral": SENTIMENT_COLORS["neutral"], "Negative": SENTIMENT_COLORS["negative"]})
        fig.update_traces(textposition="inside", textinfo="percent+label")
        st.plotly_chart(themed(fig, 360), use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
    with c2:
        st.markdown('<div class="card section">', unsafe_allow_html=True)
        st.markdown(section_header("Sentiment Velocity", "How satisfaction is moving across categories over time."), unsafe_allow_html=True)
        velocity = filtered_reviews.copy()
        velocity["month"] = velocity["review_date"].dt.to_period("M").astype(str)
        velocity = velocity.groupby(["month", "product_category"]).agg(avg_sentiment=("sentiment_score", "mean"), review_volume=("review_id", "size")).reset_index()
        fig = px.line(velocity, x="month", y="avg_sentiment", color="product_category", markers=True, hover_data=["review_volume"], color_discrete_sequence=[COLORS["primary"], COLORS["accent"], COLORS["warning"], COLORS["danger"], COLORS["success"]])
        fig.update_layout(yaxis_title="Average sentiment", xaxis_title="")
        st.plotly_chart(themed(fig, 360), use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    c3, c4 = st.columns((1.25, 0.95))
    with c3:
        st.markdown('<div class="card section">', unsafe_allow_html=True)
        st.markdown(section_header("Pain-Point Heatmap", "Where negative aspect pressure is gathering."), unsafe_allow_html=True)
        negative_aspects = filtered_aspects[filtered_aspects["sentiment_score"] < 0].copy() if not filtered_aspects.empty else pd.DataFrame()
        if negative_aspects.empty:
            st.info("No negative aspect clusters appear in this filter slice.")
        else:
            heatmap = negative_aspects.groupby(["product_category", "aspect"]).agg(criticality=("sentiment_score", lambda values: abs(values.mean()) * len(values))).reset_index()
            fig = px.density_heatmap(heatmap, x="aspect", y="product_category", z="criticality", color_continuous_scale="Turbo")
            fig.update_layout(coloraxis_colorbar_title="Pressure", xaxis_title="", yaxis_title="", coloraxis_colorbar=dict(thickness=15, len=0.7))
            fig.update_xaxes(tickangle=-45)
            st.plotly_chart(themed(fig, 395), use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
    with c4:
        st.markdown('<div class="card section">', unsafe_allow_html=True)
        st.markdown(section_header("Urgent Fix Queue", "The most actionable requirements emerging from negative feedback."), unsafe_allow_html=True)
        if filtered_fixes.empty:
            st.info("Requirement extraction did not produce urgent fixes for the current scope.")
        else:
            for record in filtered_fixes.head(5).itertuples(index=False):
                st.markdown(f'<div class="fix"><div class="aspect">{record.aspect}</div><div class="phrase">{record.requirement_phrase}</div><div class="meta">{record.product_category} | mentions: {int(record.mentions)} | urgency: {record.urgency_score:.2f}</div></div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

with aspect_tab:
    c1, c2 = st.columns((1.1, 0.9))
    with c1:
        st.markdown('<div class="card section">', unsafe_allow_html=True)
        st.markdown(section_header("Aspect-Sentiment Matrix", "A breakdown of what customers praise, tolerate, and reject."), unsafe_allow_html=True)
        if aspect_summary.empty:
            st.info("Aspect summary will appear here after the pipeline generates aspect mentions.")
        else:
            fig = px.bar(aspect_summary.sort_values(["avg_sentiment", "mentions"], ascending=[True, False]), x="avg_sentiment", y="aspect", orientation="h", color="status", text="mentions", color_discrete_map={"Critical": COLORS["danger"], "Watch": COLORS["warning"], "Healthy": COLORS["success"]})
            fig.update_layout(xaxis_title="Average sentiment", yaxis_title="")
            st.plotly_chart(themed(fig, 430), use_container_width=True)
            st.dataframe(aspect_summary.rename(columns={"aspect": "Aspect", "mentions": "Mentions", "avg_sentiment": "Avg Sentiment", "negative_mentions": "Negative Mentions", "status": "Status"}), hide_index=True, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
    with c2:
        st.markdown('<div class="card section">', unsafe_allow_html=True)
        st.markdown(section_header("Complaint Clusters", "Topic-model signals that reveal recurring pain patterns."), unsafe_allow_html=True)
        if filtered_pain.empty:
            st.info("Topic modeling output will appear here once negative review clusters are generated.")
        else:
            fig = px.bar(filtered_pain.sort_values("volume", ascending=True), x="volume", y="topic_label", color="dominant_category", orientation="h", hover_data=["keywords"], color_discrete_sequence=[COLORS["primary"], COLORS["accent"], COLORS["warning"], COLORS["danger"], COLORS["success"]])
            fig.update_layout(xaxis_title="Review volume", yaxis_title="")
            st.plotly_chart(themed(fig, 430), use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    c3, c4 = st.columns(2)
    with c3:
        st.markdown('<div class="card section">', unsafe_allow_html=True)
        st.markdown(section_header("Voice Cloud", "The language customers use most often under the current lens."), unsafe_allow_html=True)
        cloud_source = filtered_reviews["review_text_display"]
        if wordcloud_mode == "Negative Reviews":
            cloud_source = filtered_reviews[filtered_reviews["sentiment_label"] == "negative"]["review_text_display"]
        elif wordcloud_mode == "Positive Reviews":
            cloud_source = filtered_reviews[filtered_reviews["sentiment_label"] == "positive"]["review_text_display"]
        wordcloud(cloud_source)
        st.markdown('</div>', unsafe_allow_html=True)
    with c4:
        st.markdown('<div class="card section">', unsafe_allow_html=True)
        st.markdown(section_header("Requirement Signals", "The clearest feature requests and missing expectations."), unsafe_allow_html=True)
        if filtered_requirements.empty:
            st.info("No requirement phrases are available for the current scope.")
        else:
            req = filtered_requirements.groupby(["aspect", "requirement_phrase"]).size().reset_index(name="mentions").sort_values(["mentions", "aspect"], ascending=[False, True]).head(10)
            st.dataframe(req.rename(columns={"aspect": "Aspect", "requirement_phrase": "Requirement Phrase", "mentions": "Mentions"}), hide_index=True, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

with risk_tab:
    c1, c2 = st.columns((0.95, 1.05))
    with c1:
        st.markdown('<div class="card section">', unsafe_allow_html=True)
        st.markdown(section_header("Frustration Monitor", "The customers most likely to churn or amplify negative sentiment."), unsafe_allow_html=True)
        if filtered_churn.empty:
            st.success("No critical churn-risk events are present in this scope.")
        else:
            risk_chart = filtered_churn.sort_values("frustration_index", ascending=True).tail(12)
            fig = px.bar(risk_chart, x="frustration_index", y="customer_id", orientation="h", color="product_category", hover_data=["product_name", "helpfulness_votes"], color_discrete_sequence=[COLORS["primary"], COLORS["accent"], COLORS["warning"], COLORS["danger"], COLORS["success"]])
            fig.update_layout(xaxis_title="Frustration index", yaxis_title="")
            st.plotly_chart(themed(fig, 390), use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
    with c2:
        st.markdown('<div class="card section">', unsafe_allow_html=True)
        st.markdown(section_header("High-Risk Churn Watchlist", "The detailed queue for intervention or product triage."), unsafe_allow_html=True)
        if filtered_churn.empty:
            st.info("No churn watchlist is available under the active filters.")
        else:
            display = filtered_churn[["customer_id", "product_name", "product_category", "rating", "frustration_index", "helpfulness_votes", "review_text"]].head(12)
            st.dataframe(display.rename(columns={"customer_id": "Customer", "product_name": "Product", "product_category": "Category", "rating": "Rating", "frustration_index": "Frustration Index", "helpfulness_votes": "Helpful Votes", "review_text": "Review"}), hide_index=True, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="card section">', unsafe_allow_html=True)
    st.markdown(section_header("Review Explorer", "Read the sharpest review excerpts in the current market slice."), unsafe_allow_html=True)
    explorer_options = ["All Products"] + sorted(filtered_reviews["product_name"].dropna().unique().tolist())
    selected_explorer = st.selectbox("Review explorer product", explorer_options)
    review_scope = filtered_reviews if selected_explorer == "All Products" else filtered_reviews[filtered_reviews["product_name"] == selected_explorer]
    gallery = review_scope.sort_values(["sentiment_score", "helpfulness_votes"], ascending=[True, False]).head(6)
    if gallery.empty:
        st.info("No reviews available for the current explorer selection.")
    else:
        cols = st.columns(2)
        for index, record in enumerate(gallery.itertuples(index=False)):
            with cols[index % 2]:
                text = shorten(str(record.review_text_display), width=220, placeholder="...")
                st.markdown(f'<div class="review"><div class="meta">{record.product_category} | rating {int(record.rating)} | helpful votes {int(record.helpfulness_votes)}</div><div class="title">{record.title}</div><div class="text">{text}</div></div>', unsafe_allow_html=True)
    st.download_button("Download Filtered Review Slice", data=filtered_reviews.to_csv(index=False).encode("utf-8"), file_name="filtered_reviews.csv", mime="text/csv")
    st.markdown('</div>', unsafe_allow_html=True)

