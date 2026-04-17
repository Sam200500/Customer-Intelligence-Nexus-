from __future__ import annotations

import re
from typing import Iterable

import pandas as pd

try:
    import spacy
except ImportError:  # pragma: no cover - optional at parse time
    spacy = None

try:
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
except ImportError:  # pragma: no cover - optional at parse time
    SentimentIntensityAnalyzer = None


ASPECT_LEXICON = {
    "Battery": ["battery", "backup", "charge", "charging", "power"],
    "Camera": ["camera", "photo", "photos", "portrait"],
    "Display": ["display", "screen", "visibility"],
    "Performance": ["performance", "speed", "multitasking", "lag"],
    "Price": ["price", "value", "budget", "cost"],
    "Software UI": ["software", "ui", "interface", "update", "updates"],
    "Heating": ["heating", "hot", "warm", "thermal"],
    "Sound Quality": ["sound", "audio", "clarity", "bass"],
    "Noise Cancellation": ["noise cancellation", "noise", "commute"],
    "Comfort": ["comfort", "comfortable", "fit", "cushion"],
    "Connectivity": ["connection", "connectivity", "bluetooth", "disconnecting"],
    "Microphone": ["microphone", "calls", "call", "voice"],
    "Build Quality": ["build", "sturdy", "fragile", "hinge", "premium"],
    "Packaging Durability": ["packaging", "box", "transit", "packed"],
    "Shipping": ["shipping", "delivery", "arrived", "delay", "delayed"],
    "Power": ["power", "torque", "crushes"],
    "Ease of Use": ["easy", "simple", "controls", "operate"],
    "Noise": ["noisy", "noise", "loud", "louder"],
    "Motor": ["motor", "blade", "cooling"],
    "Cleaning": ["clean", "cleaning", "rinse", "residue"],
    "Design": ["design", "looks", "style", "sleek"],
    "Size Fit": ["size", "sizing", "fit", "smaller"],
    "Durability": ["durability", "durable", "wear", "peeling"],
    "Fitness Tracking": ["tracking", "workouts", "step", "health"],
    "Charging": ["charger", "charging", "dock", "top-up"],
    "Strap Quality": ["strap", "band", "material"],
    "General Experience": ["experience", "overall", "product"],
}

REQUIREMENT_PATTERNS = [
    re.compile(r"\bneeds?\s+([a-z0-9\s-]{3,50})", re.IGNORECASE),
    re.compile(r"\bshould\s+(?:have\s+)?([a-z0-9\s-]{3,50})", re.IGNORECASE),
    re.compile(r"\blacks?\s+([a-z0-9\s-]{3,50})", re.IGNORECASE),
    re.compile(r"\bmissing\s+([a-z0-9\s-]{3,50})", re.IGNORECASE),
    re.compile(r"\bwish(?:ed)?\s+it\s+had\s+([a-z0-9\s-]{3,50})", re.IGNORECASE),
]
CLAUSE_SPLIT_PATTERN = re.compile(r"\bbut\b|\bhowever\b|\balthough\b|[.;!?]+", re.IGNORECASE)
TOKEN_PATTERN = re.compile(r"\b[a-z][a-z0-9-]+\b")
ASPECT_PATTERNS = {
    aspect: [re.compile(rf"\b{re.escape(keyword)}\b", re.IGNORECASE) for keyword in keywords]
    for aspect, keywords in ASPECT_LEXICON.items()
}


class SimpleSentimentAnalyzer:
    positive_words = {
        "amazing",
        "awesome",
        "balanced",
        "best",
        "bright",
        "clean",
        "comfortable",
        "crisp",
        "easy",
        "excellent",
        "fair",
        "fast",
        "flagship",
        "good",
        "great",
        "impressive",
        "light",
        "love",
        "nice",
        "premium",
        "recommend",
        "reliable",
        "rich",
        "sharp",
        "smooth",
        "strong",
        "sturdy",
        "useful",
        "value",
        "worth",
    }
    negative_words = {
        "awkward",
        "bad",
        "barely",
        "cheap",
        "cluttered",
        "crushed",
        "delay",
        "delayed",
        "disconnecting",
        "disappointed",
        "drains",
        "fragile",
        "frustrating",
        "garbage",
        "hot",
        "lag",
        "late",
        "loud",
        "mediocre",
        "missing",
        "needs",
        "peeling",
        "poor",
        "problem",
        "slow",
        "terrible",
        "unreliable",
        "weak",
        "wear",
    }

    def polarity_scores(self, text: str) -> dict[str, float]:
        tokens = TOKEN_PATTERN.findall(text.lower())
        if not tokens:
            return {"compound": 0.0}
        positive_hits = sum(token in self.positive_words for token in tokens)
        negative_hits = sum(token in self.negative_words for token in tokens)
        score = (positive_hits - negative_hits) / max(len(tokens), 1)
        return {"compound": max(min(score * 3.0, 1.0), -1.0)}


def get_sentiment_analyzer():
    if SentimentIntensityAnalyzer is not None:
        return SentimentIntensityAnalyzer()
    return SimpleSentimentAnalyzer()


def get_language_pipeline():
    if spacy is None:
        return None

    try:
        nlp = spacy.load("en_core_web_sm")
    except Exception:
        nlp = spacy.blank("en")

    if "sentencizer" not in nlp.pipe_names:
        nlp.add_pipe("sentencizer")
    return nlp


def split_into_clauses(text: str, nlp) -> list[str]:
    if nlp is None:
        sentences = re.split(r"[.!?]+", text)
    else:
        doc = nlp(text)
        sentences = [sentence.text for sentence in doc.sents]

    clauses: list[str] = []
    for sentence in sentences:
        clauses.extend([chunk.strip() for chunk in CLAUSE_SPLIT_PATTERN.split(sentence) if chunk.strip()])
    return clauses or [text]


def detect_aspects(text: str) -> list[str]:
    matches = []
    for aspect, patterns in ASPECT_PATTERNS.items():
        if any(pattern.search(text) for pattern in patterns):
            matches.append(aspect)
    return matches


def extract_requirement_phrases(text: str) -> list[str]:
    phrases: list[str] = []
    for pattern in REQUIREMENT_PATTERNS:
        for match in pattern.finditer(text):
            phrase = re.sub(r"\s+", " ", match.group(1)).strip(" .,-")
            phrase = re.split(r"\b(?:because|since|as)\b", phrase, maxsplit=1)[0].strip(" .,-")
            if phrase and len(phrase.split()) >= 2 and len(phrase) >= 4:
                phrases.append(phrase)
    return list(dict.fromkeys(phrases))


def analyze_reviews(reviews: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    nlp = get_language_pipeline()
    analyzer = get_sentiment_analyzer()

    aspect_rows: list[dict[str, object]] = []
    requirement_rows: list[dict[str, object]] = []

    for row in reviews.itertuples(index=False):
        source_text = getattr(row, "review_text_original", row.review_text)
        clauses = split_into_clauses(str(source_text), nlp)
        for clause in clauses:
            sentiment = analyzer.polarity_scores(clause)["compound"]
            matched_aspects = detect_aspects(clause)
            if not matched_aspects:
                matched_aspects = ["General Experience"] if sentiment < -0.05 else []

            for aspect in matched_aspects:
                aspect_rows.append(
                    {
                        "review_id": row.review_id,
                        "product_name": row.product_name,
                        "product_category": row.product_category,
                        "review_date": row.review_date,
                        "aspect": aspect,
                        "clause_text": clause,
                        "sentiment_score": sentiment,
                    }
                )

            if sentiment < -0.05:
                phrases = extract_requirement_phrases(clause)
                target_aspect = matched_aspects[0] if matched_aspects else "General Experience"
                for phrase in phrases:
                    requirement_rows.append(
                        {
                            "review_id": row.review_id,
                            "product_name": row.product_name,
                            "product_category": row.product_category,
                            "aspect": target_aspect,
                            "requirement_phrase": phrase,
                            "clause_text": clause,
                        }
                    )

    aspect_frame = pd.DataFrame(aspect_rows)
    requirement_frame = pd.DataFrame(requirement_rows)
    return aspect_frame, requirement_frame


def _count_negative(values: Iterable[float]) -> int:
    series = pd.Series(list(values))
    return int((series < 0).sum())


def summarize_aspects(aspect_frame: pd.DataFrame) -> pd.DataFrame:
    if aspect_frame.empty:
        return pd.DataFrame(
            columns=["product_category", "aspect", "mentions", "avg_sentiment", "negative_mentions", "criticality"]
        )

    summary = (
        aspect_frame.groupby(["product_category", "aspect"])
        .agg(
            mentions=("aspect", "size"),
            avg_sentiment=("sentiment_score", "mean"),
            negative_mentions=("sentiment_score", _count_negative),
        )
        .reset_index()
    )
    summary["criticality"] = summary["negative_mentions"] * summary["avg_sentiment"].clip(upper=0).abs()
    return summary.sort_values(["criticality", "mentions"], ascending=[False, False]).reset_index(drop=True)


def build_urgent_fixes(aspect_frame: pd.DataFrame, requirement_frame: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    if aspect_frame.empty:
        return pd.DataFrame(columns=["product_category", "aspect", "requirement_phrase", "mentions", "urgency_score"])

    critical_summary = summarize_aspects(aspect_frame)
    critical_summary = critical_summary[critical_summary["negative_mentions"] > 0].copy()

    if requirement_frame.empty:
        fallback = critical_summary.assign(
            requirement_phrase=critical_summary["aspect"].map(lambda value: f"Improve {value.lower()}"),
            mentions=critical_summary["negative_mentions"],
            urgency_score=critical_summary["criticality"],
        )
        columns = ["product_category", "aspect", "requirement_phrase", "mentions", "urgency_score"]
        return fallback[columns].sort_values("urgency_score", ascending=False).head(top_n)

    requirement_counts = (
        requirement_frame.groupby(["product_category", "aspect", "requirement_phrase"])
        .size()
        .reset_index(name="mentions")
    )

    urgent = requirement_counts.merge(
        critical_summary[["product_category", "aspect", "criticality"]],
        on=["product_category", "aspect"],
        how="left",
    )
    urgent["urgency_score"] = urgent["mentions"] + urgent["criticality"].fillna(0)
    urgent = urgent.sort_values(["urgency_score", "mentions"], ascending=[False, False]).reset_index(drop=True)
    return urgent.head(top_n)
