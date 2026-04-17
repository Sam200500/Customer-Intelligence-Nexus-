# Customer Intelligence Nexus

Customer Intelligence Nexus is a mini big-data project for e-commerce review intelligence. It ingests raw customer feedback, cleans it through a Spark-first processing layer, extracts aspect-level sentiment and requirement gaps, clusters pain points, flags churn risk, and presents the results in a Streamlit dashboard.

## What this project demonstrates

- Distributed-style ingestion with a reusable review generator that simulates large e-commerce review feeds.
- Spark-first processing with a pandas fallback for demo environments.
- NLP enrichment with SpaCy-friendly aspect extraction and VADER-style sentiment scoring.
- Topic modeling for complaint clustering and recurring pain-point discovery.
- A customer frustration index that highlights high-risk churn events.
- A dashboard that turns review data into executive-ready insight.

## Repository layout

```text
.
├── data/
│   ├── raw/
│   └── processed/
├── scrapers/
│   └── review_scraper.py
├── engine/
│   ├── __init__.py
│   ├── aspect_analyzer.py
│   ├── churn_indicator.py
│   ├── pipeline.py
│   ├── spark_processor.py
│   └── topic_modeler.py
├── dashboard/
│   └── app.py
├── .gitignore
├── README.md
└── requirements.txt
```

## Architecture

### 1. Data ingestion

`scrapers/review_scraper.py` generates structured review data with:

- product category
- verified purchase flags
- helpfulness votes
- review dates
- mixed customer sentiment
- requirement-style complaint language

The output lands in `data/raw/`, which acts as a simulated HDFS landing zone.

### 2. Processing engine

`engine/spark_processor.py` is designed to:

- clean text with Spark DataFrames
- normalize review content
- classify sentiment into `positive`, `neutral`, and `negative`
- partition processed data by `product_category`

If Spark is unavailable, the same processing can run in pandas so the mini project still works on a laptop.

### 3. The NLP brain

`engine/aspect_analyzer.py` performs:

- aspect detection
- clause-level sentiment scoring
- requirement phrase extraction
- aspect matrix generation
- urgent fix ranking

`engine/topic_modeler.py` uses LDA to surface complaint clusters from negative reviews.

`engine/churn_indicator.py` builds a customer frustration index from sentiment, helpfulness votes, verified purchase status, and reviewer activity.

### 4. Executive dashboard

`dashboard/app.py` turns the processed outputs into:

- Sentiment Pulse
- Pain-Point Heatmap
- Velocity Graph
- Aspect-Sentiment Matrix
- Top 5 Urgent Fixes
- High-Risk Churn Watchlist

## Quick start

### 1. Install dependencies

```bash
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

### 2. Generate raw data and run the pipeline

```bash
python engine/pipeline.py --num-reviews 1500 --engine auto
```

This creates dashboard-ready outputs inside `data/processed/`.

### 3. Launch the dashboard

```bash
streamlit run dashboard/app.py
```

## Run In VS Code

This repository now includes [launch.json](/C:/Users/Syamdharsan/OneDrive/Desktop/New%20folder%20(2)/.vscode/launch.json) and [tasks.json](/C:/Users/Syamdharsan/OneDrive/Desktop/New%20folder%20(2)/.vscode/tasks.json) so you can run everything from the VS Code Run and Debug panel.

Use these options inside VS Code:

- `Run Review Pipeline (Pandas)` to regenerate the processed outputs.
- `Launch Streamlit Dashboard` to refresh the pipeline first and then start the app at `http://localhost:8501`.

If you prefer the terminal inside VS Code, this command works there as well:

```bash
python -m streamlit run dashboard/app.py --server.headless=true --server.port=8501
```

## Useful commands

Generate a larger demo dataset:

```bash
python scrapers/review_scraper.py --num-reviews 5000
```

Force a fresh end-to-end rebuild:

```bash
python engine/pipeline.py --num-reviews 2500 --engine spark --force-refresh
```

Run with the lightweight fallback:

```bash
python engine/pipeline.py --num-reviews 1500 --engine pandas
```

## Output artifacts

After the pipeline runs, `data/processed/` will contain:

- `reviews_enriched.csv`
- `aspect_mentions.csv`
- `aspect_matrix.csv`
- `requirements.csv`
- `pain_points.csv`
- `pain_point_heatmap.csv`
- `sentiment_velocity.csv`
- `sentiment_pulse.csv`
- `urgent_fixes.csv`
- `churn_watchlist.csv`
- `dashboard_snapshot.json`
- `reviews_enriched_parquet/` when Spark is available

## Why this project stands out

- Scalability: Spark-style partitioning by `product_category`.
- Precision: aspect-level sentiment instead of only review-level sentiment.
- Actionability: requirement extraction and urgent fix ranking.
- Executive usability: a polished dashboard instead of terminal-only output.
