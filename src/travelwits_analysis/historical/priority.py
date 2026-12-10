"""Reproduce the original repair-queue scoring after manual review.

One task per distinct existing article repair target; missing dedicated topics
are separate tasks. Risk and frequency are policy inputs, not measured effects.
"""

from collections import Counter
from pathlib import Path

from .common import read_json, read_jsonl, unique_index, write_json
from .gaps import summarize

HIGH_RISK_CODES = {'A1', 'A2', 'A6', 'E1'}
MEDIUM_RISK_CODES = {'A3', 'A4', 'A5', 'A7', 'B1', 'B2', 'B3', 'D2', 'E2'}


def build_queue(issues, articles, decisions, assignments, article_only, overrides):
    """Apply the original risk/frequency/knowledge score and private overrides."""
    jira = unique_index(issues, 'key')
    kb = unique_index(articles, 'page_id')
    summary = summarize(issues, articles, decisions, assignments, article_only)
    queue = []
    forced_high = set(overrides['high_risk_articles'])
    forced_medium = set(overrides['medium_risk_articles'])
    owner_check = set(overrides['owner_validation_articles'])
    for page_id in summary['current']['target_ids']:
        rows = [r for r in assignments if r['current'] and page_id in r['targets']]
        codes = sorted({r['code'] for r in rows} | {r['code'] for r in article_only if page_id in r['targets']})
        tickets = sorted({r['jira_id'] for r in rows})
        risk = 3 if HIGH_RISK_CODES.intersection(codes) or page_id in forced_high else 2 if MEDIUM_RISK_CODES.intersection(codes) else 1
        frequency = 1 if len(tickets) < 5 else 2 if len(tickets) < 20 else 3
        knowledge = 1
        score = 3 * risk + 2 * frequency + knowledge
        tier = 'P1' if risk == 3 or score >= 14 else 'P2' if risk == 2 or score >= 10 else 'P3'
        if page_id in forced_medium:
            risk = 2
            score = 3 * risk + 2 * frequency + knowledge
            tier = 'P2'
        queue.append(dict(task='KB-' + page_id, article=page_id, title=kb[page_id]['title'],
                          jira=tickets, codes=codes, R=risk, F=frequency, K=knowledge, score=score, tier=tier,
                          evidence='Schema validation required' if 'A7' in codes else 'Owner validation required' if page_id in owner_check else 'Rule or scenario validation required',
                          owner='Support Operations with Product or Engineering as applicable',
                          acceptance='Reconcile the named rules; replay each linked scenario; record result, reviewer and publication version.'))
    # Historical integration script created one new topic per C3 assignment.
    for row in assignments:
        if row['code'] != 'C3':
            continue
        ticket = row['jira_id']
        queue.append(dict(task='NEW-' + ticket, article='New topic', title=jira[ticket]['summary'], jira=[ticket], codes=['C3'],
                          R=2, F=1, K=1, score=9, tier='P2', evidence='Validate scope against live corpus',
                          owner='Support Operations and relevant product owner',
                          acceptance='Publish an indexed task guide with prerequisites, steps, expected result and handoff criteria; replay the originating case.'))
    return queue


def run(dataset: Path, decisions: Path, assignments: Path, article_only: Path, overrides: Path, output: Path) -> None:
    queue = build_queue(read_jsonl(dataset / 'product_issues.jsonl'), read_jsonl(dataset / 'kb_pages.jsonl'),
                        read_json(decisions), read_json(assignments), read_json(article_only), read_json(overrides))
    write_json(output / 'repair_queue.json', queue)
    write_json(
        output / 'priority_summary.json',
        {'repair_tasks': len(queue), 'priority_distribution': dict(Counter(r['tier'] for r in queue))},
    )
