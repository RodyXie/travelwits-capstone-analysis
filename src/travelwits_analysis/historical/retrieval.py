"""Exact historical Jira census retrieval from the original retrieve.py.

This is not the separate full-corpus top-five experiment. Preserve title
weighting, token rules, float32 vectors, score weights and ranking order.
"""

import csv
import math
import re
from collections import Counter
from pathlib import Path

import numpy as np

from .common import read_json, read_jsonl, unique_index, write_json

STOP_WORDS = set((
    "the a an and or to of in on for from with this that is are was were be been it its as by "
    "you your we our they their i my can could would should have has had not no do does did will "
    "please thank thanks hi hello team travelwits person agency email url image video handle booking_id "
    "number phone com www http https internal customer support agent advisor client regarding issue "
    "reported request information let know best regards update case"
).split())


def tokenize(text: str) -> list[str]:
    """Apply the original camel-case split, token pattern and stop-word filter."""
    text = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
    return [word for word in re.findall(r"[a-z][a-z0-9_]{2,}", text.lower())
            if word not in STOP_WORDS and not re.match(r"(person|agency|email)_\d+", word)]


class CensusIndex:
    """Historical sublinear-TF, smoothed-IDF, L2-normalized article index."""

    def __init__(self, articles: list[dict]):
        if not articles:
            raise ValueError("The knowledge base must contain at least one article")
        unique_index(articles, "page_id")
        self.articles = articles
        documents = [a["title"] + " " + a["title"] + " " + a["title"] + " " + a["text"] for a in articles]
        frequencies = Counter()
        for doc in documents:
            frequencies.update(set(tokenize(doc)))
        self.vocabulary = {word: index for index, word in enumerate(sorted(frequencies))}
        self.idf = np.array([math.log((len(articles) + 1) / (frequencies[w] + 1)) + 1
                             for w in self.vocabulary], dtype=np.float32)
        self.matrix = np.vstack([self.vector(doc) for doc in documents])

    def vector(self, text: str) -> np.ndarray:
        vector = np.zeros(len(self.vocabulary), np.float32)
        for word, count in Counter(tokenize(text)).items():
            if word in self.vocabulary:
                pos = self.vocabulary[word]
                vector[pos] = (1 + math.log(count)) * self.idf[pos]
        norm = np.linalg.norm(vector)
        return vector / norm if norm else vector

    def rank(self, issue: dict, packet: dict, top_k: int = 7):
        """Combine initial issue context (75%) and reviewed handling (25%)."""
        query = issue["summary"] + " " + issue["summary"] + " " + (issue.get("description") or "")[:3500]
        handling = " ".join(text for _, text in packet["handling"])
        scores = .75 * (self.matrix @ self.vector(query)) + .25 * (self.matrix @ self.vector(handling))
        return [(self.articles[int(i)], float(scores[i])) for i in np.argsort(-scores)[:top_k]]


def rank_census(issues, articles, packets, top_k=7):
    """Require complete keyed review packets; preserve Jira source order."""
    if top_k < 1:
        raise ValueError("top_k must be positive")
    issue_index = unique_index(issues, "key")
    packet_index = unique_index(packets, "key")
    if set(issue_index) != set(packet_index):
        raise ValueError("Review packets must cover exactly the supplied Jira keys")
    index = CensusIndex(articles)
    results = []
    updated_packets = []
    for issue in issues:
        packet = dict(packet_index[issue["key"]])
        candidates = index.rank(issue, packet, top_k)
        packet["candidates"] = [(article["page_id"], article["title"], round(score, 3)) for article, score in candidates]
        updated_packets.append(packet)
        for rank, (article, score) in enumerate(candidates, 1):
            results.append(dict(jira_id=issue["key"], rank=rank, page_id=article["page_id"], title=article["title"], score=round(score, 4)))
    return results, updated_packets


def run(dataset: Path, packets_path: Path, output: Path, top_k: int = 7) -> None:
    """Export ranked candidates and updated copies of the supplied packets."""
    rows, packets = rank_census(read_jsonl(dataset / "product_issues.jsonl"),
                              read_jsonl(dataset / "kb_pages.jsonl"), read_json(packets_path), top_k)
    output.mkdir(parents=True, exist_ok=True)
    with (output / "all_jira_retrieval_candidates.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=["jira_id", "rank", "page_id", "title", "score"])
        writer.writeheader()
        writer.writerows(rows)
    write_json(output / "jira_review_packets.json", packets)
