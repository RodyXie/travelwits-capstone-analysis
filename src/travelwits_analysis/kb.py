"""Candidate retrieval (TF-IDF) and audited, human-reviewed gap aggregation."""

from __future__ import annotations

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel


def _text(frame: pd.DataFrame, fields: tuple[str, ...]) -> pd.Series:
    columns = [frame[field].fillna("").astype(str) for field in fields]
    if not columns:
        return pd.Series("", index=frame.index)
    return pd.concat(columns, axis=1).agg(" ".join, axis=1).str.strip()


def rank_articles(jira: pd.DataFrame, articles: pd.DataFrame, top_k: int = 7) -> pd.DataFrame:
    """Rank articles by TF-IDF cosine similarity; relevance must be verified by a reviewer.

    This is candidate discovery only; a score does not establish KB coverage.
    The fixed top_k=7 default mirrors the documented capstone methodology.
    """
    if top_k <= 0:
        raise ValueError("top_k must be positive")
    columns = ["ticket_id", "article_id", "article_title", "rank", "tfidf_similarity"]
    if jira.empty or articles.empty:
        return pd.DataFrame(columns=columns)
    queries = _text(jira, ("summary", "description", "comments"))
    documents = _text(articles, ("title", "body"))
    if not documents.str.contains(r"\w", regex=True).any():
        raise ValueError("Article text is empty: cannot fit TF-IDF")
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
    # Fit on article corpus only: no leakage from queries into the document vocabulary.
    document_features = vectorizer.fit_transform(documents)
    query_features = vectorizer.transform(queries)
    similarity = linear_kernel(query_features, document_features)
    results: list[dict] = []
    for ticket_idx, scores in enumerate(similarity):
        # Stable tie-breaking: article_id ascending (not an arbitrary input-file order).
        order = sorted(range(len(scores)), key=lambda idx: (-float(scores[idx]), str(articles.iloc[idx]["article_id"])))
        for rank, doc_idx in enumerate(order[:top_k], start=1):
            article = articles.iloc[doc_idx]
            results.append({
                "ticket_id": jira.iloc[ticket_idx]["ticket_id"],
                "article_id": article["article_id"],
                "article_title": article["title"],
                "rank": rank,
                "tfidf_similarity": round(float(scores[doc_idx]), 6),
            })
    return pd.DataFrame(results, columns=columns)


def exact_article_search(articles: pd.DataFrame, phrase: str) -> pd.DataFrame:
    """Search exact quoted error/field text beyond the top-k candidate shortlist."""
    if not phrase.strip():
        raise ValueError("Search phrase cannot be blank")
    text = _text(articles, ("title", "body"))
    return articles.loc[text.str.contains(phrase, case=False, regex=False, na=False), ["article_id", "title"]].copy()


def make_review_template(candidates: pd.DataFrame) -> pd.DataFrame:
    """Generate a reviewer worksheet; deliberately leave judgment fields empty."""
    frame = candidates.copy()
    for field in ("match_type", "gap_category", "gap_subcategory", "guidance_scope", "applicability_complete", "steps_complete", "verification_complete", "kb_used", "evidence"):
        frame[field] = ""
    return frame


def summarize_gaps(reviews: pd.DataFrame, jira: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Count unique tickets per gap category/subcategory with evidence-based reviews.

    Reviews are many-to-many; each ticket counts once within a given category or
    subcategory, but can count in several categories. Never sum across categories
    to infer the number of distinct affected tickets.
    """
    needed = {"ticket_id", "article_id", "gap_category", "gap_subcategory", "evidence"}
    missing = needed - set(reviews.columns)
    if missing:
        raise ValueError(f"Review CSV lacks columns: {sorted(missing)}")
    if reviews.empty:
        raise ValueError("Review CSV is empty")
    rows = reviews.fillna("").copy()
    for col in needed:
        rows[col] = rows[col].astype(str).str.strip()
    labeled = rows["gap_category"].ne("")
    if (labeled & rows["evidence"].eq("")).any():
        raise ValueError("Every labeled gap must have review evidence")
    valid = rows.loc[labeled].copy()
    unknown = set(valid["ticket_id"]) - set(jira["ticket_id"].astype(str))
    if unknown:
        raise ValueError(f"Unknown reviewed ticket IDs (examples): {sorted(unknown)[:5]}")
    denominator = len(jira)

    def aggregate(group: list[str]) -> pd.DataFrame:
        unique = valid.drop_duplicates(["ticket_id", *group])
        report = unique.groupby(group, dropna=False).size().rename("unique_ticket_count").reset_index()
        report["total_jira_tickets"] = denominator
        report["ticket_pct"] = (100 * report["unique_ticket_count"] / denominator).round(2) if denominator else float("nan")
        return report.sort_values(group).reset_index(drop=True)

    return aggregate(["gap_category"]), aggregate(["gap_category", "gap_subcategory"])
