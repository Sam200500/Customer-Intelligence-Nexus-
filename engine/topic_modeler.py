from __future__ import annotations

from collections import Counter

import numpy as np
import pandas as pd
from sklearn.decomposition import LatentDirichletAllocation
from sklearn.feature_extraction.text import CountVectorizer


def build_pain_point_topics(
    reviews: pd.DataFrame, num_topics: int = 5, top_n_terms: int = 6
) -> pd.DataFrame:
    if reviews.empty:
        return pd.DataFrame(columns=["topic_id", "topic_label", "keywords", "volume", "dominant_category"])

    texts = reviews["review_text"].astype(str).tolist()
    vectorizer = CountVectorizer(
        stop_words="english",
        max_df=0.9,
        min_df=2,
        ngram_range=(1, 2),
    )

    try:
        matrix = vectorizer.fit_transform(texts)
    except ValueError:
        return fallback_topics(reviews, top_n_terms=top_n_terms)

    if matrix.shape[0] == 0 or matrix.shape[1] == 0:
        return fallback_topics(reviews, top_n_terms=top_n_terms)

    actual_topics = max(1, min(num_topics, matrix.shape[0], matrix.shape[1]))
    lda = LatentDirichletAllocation(n_components=actual_topics, random_state=42, learning_method="batch")
    document_topic_matrix = lda.fit_transform(matrix)
    terms = vectorizer.get_feature_names_out()
    dominant_topics = document_topic_matrix.argmax(axis=1)

    topic_rows: list[dict[str, object]] = []
    for topic_index, topic_weights in enumerate(lda.components_):
        top_indices = np.argsort(topic_weights)[::-1][:top_n_terms]
        keywords = [terms[index] for index in top_indices]
        matching_documents = reviews.iloc[np.where(dominant_topics == topic_index)[0]]
        if matching_documents.empty:
            dominant_category = "Mixed"
            volume = 0
        else:
            dominant_category = matching_documents["product_category"].mode().iat[0]
            volume = int(len(matching_documents))

        topic_rows.append(
            {
                "topic_id": topic_index + 1,
                "topic_label": " / ".join(keywords[:3]),
                "keywords": ", ".join(keywords),
                "volume": volume,
                "dominant_category": dominant_category,
            }
        )

    topics = pd.DataFrame(topic_rows)
    return topics.sort_values(["volume", "topic_id"], ascending=[False, True]).reset_index(drop=True)


def fallback_topics(reviews: pd.DataFrame, top_n_terms: int = 6) -> pd.DataFrame:
    tokens = Counter()
    for text in reviews["review_text"].astype(str):
        for token in text.split():
            if len(token) > 3:
                tokens[token] += 1

    most_common = [term for term, _ in tokens.most_common(top_n_terms)]
    return pd.DataFrame(
        [
            {
                "topic_id": 1,
                "topic_label": " / ".join(most_common[:3]) if most_common else "general complaints",
                "keywords": ", ".join(most_common),
                "volume": int(len(reviews)),
                "dominant_category": reviews["product_category"].mode().iat[0] if not reviews.empty else "Mixed",
            }
        ]
    )

