"""Recompute the peer-reviewed supplemental operational indicators.

Based on the workbook-extract block in integrate_data.py. This is not an
independent reproduction of the peer's manual annotations or a causal study.
"""

import re
import statistics
from pathlib import Path

from .common import read_json, read_jsonl, unique_index, write_json


def summarize_operations(issues, workbook):
    """Read the original workbook extraction schema and preserve its labels."""
    jira = unique_index(issues, 'key')
    sheet = '\u9010\u7968\u660e\u7ec6'  # Original worksheet name, retained for compatibility.
    rows = []
    for row in workbook[sheet][1:]:
        record = {re.sub(r'\d+', '', cell): str(value['value'] or '') for cell, value in row.items()}
        if record.get('A', '').startswith('CRUIS-'):
            rows.append(record)
    if set(unique_index(rows, 'A')) != set(jira):
        raise ValueError('Peer workbook must contain exactly the supplied Jira tickets')
    indicators = {
        'Information requested': [r['A'] for r in rows if r.get('X')],
        'Workaround recorded': [r['A'] for r in rows if r.get('N')],
        'Closed without cause or action recorded': [r['A'] for r in rows if r.get('Z') == '\u662f'],
        'Not Done and at least 30 days without comment': [r['A'] for r in rows if jira[r['A']]['status_category'] != 'Done' and r.get('AE') and float(r['AE']) >= 30],
    }
    waits = [float(r['Y']) for r in rows if r.get('X') and r.get('Y')]
    summary = {key: len(ids) for key, ids in indicators.items()}
    summary.update(reply_observed=len(waits), no_reply_observed=sum(bool(r.get('X')) and not r.get('Y') for r in rows),
                   median_reply_days=statistics.median(waits) if waits else None,
                   mean_reply_days=statistics.mean(waits) if waits else None,
                   reply_at_least_seven_days=sum(wait >= 7 for wait in waits))
    return summary, indicators


def run(dataset: Path, workbook: Path, output: Path) -> None:
    summary, ids = summarize_operations(read_jsonl(dataset / 'product_issues.jsonl'), read_json(workbook))
    write_json(output / 'operational_summary.json', summary)
    write_json(output / 'operational_ids.json', ids)
