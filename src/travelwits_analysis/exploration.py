"""Descriptive statistics for existing topic annotations."""
import pandas as pd


def summarize_topics(datasets: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Count records by supplied topic; do not invent labels for unreviewed rows."""
    parts = []
    for name, frame in datasets.items():
        topic = frame['topic'].astype('string').str.strip().replace('', pd.NA)
        counts = topic.fillna('(unclassified)').value_counts().rename_axis('topic').reset_index(name='count')
        counts['dataset'] = name
        counts['total_records'] = len(frame)
        counts['percent_of_all'] = (100 * counts['count'] / len(frame)).round(2)
        parts.append(counts)
    return pd.concat(parts, ignore_index=True)[['dataset','topic','count','total_records','percent_of_all']]
