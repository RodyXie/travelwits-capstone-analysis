"""Synthetic regression tests for original-source workflows; no client records."""

import json
from pathlib import Path

import pytest

from travelwits_analysis.historical import corpus, gaps, linkage, operations, phase1, priority, retrieval


@pytest.fixture
def records():
    stamp = '2026-04-01T10:00:00Z'
    conversations = [
        {'conversation_id': 'demo-c1', 'created_at': stamp, 'category': 'Hotel', 'ticket_state': 'resolved',
         'subject': 'Hotel search error', 'description': 'Hotel search not returning results', 'messages': [],
         'stats': {'time_to_first_close_s': 3600, 'time_to_last_close_s': 7200, 'count_reopens': 1}, 'escalation': {}},
        {'conversation_id': 'demo-c2', 'created_at': stamp, 'category': None, 'ticket_state': 'open',
         'subject': 'Flight ticketing', 'description': 'Flight ticket error; KB guide', 'messages': [],
         'escalation': {'jira_issue_key': 'CRUIS-90001'}},
        {'conversation_id': 'demo-c3', 'created_at': stamp, 'category': 'Billing', 'subject': 'Invoice',
         'description': 'Invoice for month; reference CRUIS-90002', 'escalation': {}, 'messages': []},
    ]
    issues = [
        {'key': 'CRUIS-90001', 'created_at': stamp, 'summary': 'Hotel search error', 'description': 'Hotel search availability',
         'intercom_conversation_id': 'demo-c1', 'issue_type': 'Product Issue', 'status_category': 'Done', 'comments': []},
        {'key': 'CRUIS-90002', 'created_at': stamp, 'summary': 'Flight ticket error', 'description': 'Air booking and ticketing',
         'intercom_conversation_id': 'demo-c1', 'issue_type': 'Product Issue', 'status_category': 'In Progress', 'comments': []},
    ]
    articles = [
        {'page_id': 'demo-a1', 'title': 'Hotel search availability', 'text': 'Hotel search guide. Check rates and verify results.', 'space': 'IKB', 'last_modified': stamp},
        {'page_id': 'demo-a2', 'title': 'Flight ticketing guide', 'text': 'Check flight ticket deadline and verify ticket.', 'space': 'KB', 'last_modified': stamp},
        {'page_id': 'demo-a3', 'title': 'FAQ', 'text': 'General questions and answers.', 'space': 'KB', 'last_modified': stamp},
    ]
    return conversations, issues, articles


@pytest.fixture
def dataset(tmp_path, records):
    folder = tmp_path / 'input'
    folder.mkdir()
    for name, rows in zip(('conversations.jsonl', 'product_issues.jsonl', 'kb_pages.jsonl'), records):
        (folder / name).write_text(''.join(json.dumps(r) + '\n' for r in rows))
    return folder


def test_original_phase1_tables(dataset, tmp_path):
    out = tmp_path / 'phase1'
    phase1.run(dataset, out)
    result = json.loads((out / 'analysis_manifest.json').read_text())
    assert result['counts']['jira_matched_to_intercom'] == 2
    assert result['counts']['intercom'] == 3
    assert (out / 'TravelWits_Phase1_Findings.md').read_text().startswith('# TravelWits')
    assert (out / 'match_summary.csv').is_file()


def test_phase2_linkage(records):
    audit, summary = linkage.assess_linkage(*records)
    assert summary['matched_jira'] == 2
    assert summary['unique_reverse_linked_conversations'] == 1
    assert summary['unique_matched_conversations'] == 2
    assert audit[2]['evidence_group'] == linkage.OTHER
    assert summary['counts'][linkage.LINKED] == 2


def test_original_corpus(dataset, tmp_path):
    out = tmp_path / 'corpus'
    corpus.run(dataset, out, {})
    manifest = json.loads((out / 'data/manifest.json').read_text())
    assert manifest['counts']['intercom'] == 3
    assert manifest['counts']['jira'] == 2
    assert (out / 'data/record_kb_candidates.csv').is_file()
    assert (out / 'data/kb_page_rubric_signals.csv').is_file()


def test_census_rank_and_order(records):
    _, issues, articles = records
    packets = [{'key': issues[1]['key'], 'handling': [[1, 'air ticket']]}, {'key': issues[0]['key'], 'handling': [[1, 'hotel rates']]}]
    rows, updated = retrieval.rank_census(issues, articles, packets)
    assert len(rows) == 6
    assert updated[0]['key'] == issues[0]['key']
    assert rows[0]['page_id'] == 'demo-a1'
    assert rows[3]['page_id'] == 'demo-a2'
    with pytest.raises(ValueError, match='cover exactly'):
        retrieval.rank_census(issues, articles, packets[:1])


def reviewed(records):
    _, issues, articles = records
    a, b = [j['key'] for j in issues]
    decisions = [{'jira_id': a, 'page_ids': ['demo-a1'], 'relation': 'Direct'}, {'jira_id': b, 'page_ids': ['demo-a2'], 'relation': 'Partial'}]
    assignments = [
        {'jira_id': a, 'group': 'B', 'code': 'B1', 'pages': ['demo-a1'], 'targets': ['demo-a1'], 'current': True, 'basis': 'Ticket and current article comparison'},
        {'jira_id': a, 'group': 'B', 'code': 'B2', 'pages': ['demo-a1'], 'targets': ['demo-a1'], 'current': True, 'basis': 'Explicit KB feedback'},
        {'jira_id': b, 'group': 'C', 'code': 'C4', 'pages': ['demo-a2'], 'targets': [], 'current': False, 'basis': 'Explicit KB feedback'},
    ]
    extra = [{'code': 'A4', 'pages': ['demo-a3'], 'targets': ['demo-a3']}]
    return issues, articles, decisions, assignments, extra


def test_gap_counts_are_distinct_and_historical(records):
    summary = gaps.summarize(*reviewed(records))
    assert summary['all_problem']['jira'] == 2
    assert summary['current']['jira'] == 1
    assert summary['current']['targets'] == 2
    assert summary['groups'][0]['jira'] == 0  # Article-only observation.
    assert summary['groups'][1]['jira'] == 1  # Ticket has two B codes.
    assert summary['explicit_kb_feedback_jira'] == 2


def test_priority_overrides(records):
    overrides = {'high_risk_articles': ['demo-a1'], 'medium_risk_articles': ['demo-a1'], 'owner_validation_articles': []}
    queue = priority.build_queue(*reviewed(records), overrides)
    assert len(queue) == 2
    assert queue[0]['tier'] == 'P2'
    assert queue[0]['R'] == 2
    assert queue[0]['codes'] == ['B1', 'B2']
    assert queue[1]['jira'] == []


def test_operations_eligible_denominator(records):
    _, issues, _ = records
    def cell_row(index, values):
        return {f'{col}{index}': {'value': value} for col, value in values.items()}
    workbook = {'\u9010\u7968\u660e\u7ec6': [{}, cell_row(2, {'A': issues[0]['key'], 'X': 'Missing details', 'Y': 8}), cell_row(3, {'A': issues[1]['key'], 'X': 'Missing ID', 'AE': 35, 'Z': '\u662f'})]}
    summary, _ = operations.summarize_operations(issues, workbook)
    assert summary['Information requested'] == 2
    assert summary['reply_observed'] == 1
    assert summary['no_reply_observed'] == 1
    assert summary['median_reply_days'] == 8
    assert summary['Not Done and at least 30 days without comment'] == 1
