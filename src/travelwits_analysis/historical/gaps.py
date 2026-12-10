"""Recompute the final KB census from reviewed decisions, never from similarity.

Derived from the distinct-ticket, article and repair-target aggregation in
integrate_data.py. Case-specific adjustments remain in the private original
workflow; article-only findings are supplied as private configuration.
"""

from collections import Counter
from pathlib import Path

from .common import read_json, read_jsonl, unique_index, write_json

RELATION_LABELS = dict(zip(
    (
        '\u76f4\u63a5',
        '\u90e8\u5206',
        '\u80cc\u666f',
        '\u65e0\u76f4\u63a5\u6761\u76ee',
        '\u8bc1\u636e\u4e0d\u8db3',
        '\u65e0\u6cd5\u8bc6\u522b\u88ab\u5f15\u7528\u6587\u7ae0',
    ),
    ('Direct', 'Partial', 'Background', 'No direct article', 'Insufficient evidence', 'Referenced article unknown'),
))
GROUPS = {
    'A': 'Inconsistent guidance',
    'B': 'Incomplete guidance',
    'C': 'Knowledge discovery and use',
    'D': 'Knowledge maintenance and feedback',
    'E': 'Verification and handoff gaps',
}


def summarize(issues, articles, decisions, assignments, article_only):
    """Preserve the original counting units and historical/current distinction.

    ``article_only`` is a list of records with code, pages and targets. These
    are article-level observations with no corresponding same-scenario ticket.
    """
    jira = unique_index(issues, 'key')
    kb = unique_index(articles, 'page_id')
    reviewed = unique_index(decisions, 'jira_id')
    if set(reviewed) != set(jira):
        raise ValueError('A final decision is required for every Jira ticket')
    for decision in decisions:
        if not set(decision['page_ids']) <= kb.keys():
            raise ValueError('A decision references an unknown article')
    for row in assignments:
        if row['jira_id'] not in jira or row['group'] not in GROUPS or row['code'][0] != row['group']:
            raise ValueError('Invalid issue assignment')
        if not isinstance(row['current'], bool):
            raise ValueError('Current flag must be a JSON boolean')
    for row in article_only:
        if row['code'][0] not in GROUPS:
            raise ValueError('Invalid article-only code')
    for row in [*assignments, *article_only]:
        if not (set(row['pages']) | set(row['targets'])) <= kb.keys():
            raise ValueError('An assignment references an unknown article')

    def counts(rows, extra=()):
        tickets = {r['jira_id'] for r in rows}
        pages = {p for r in [*rows, *extra] for p in r['pages']}
        targets = {p for r in [*rows, *extra] for p in r['targets']}
        return dict(jira=len(tickets), articles=len(pages),
                    internal=sum(kb[p]['space'] == 'IKB' for p in pages),
                    public=sum(kb[p]['space'] == 'KB' for p in pages),
                    targets=len(targets),
                    target_internal=sum(kb[p]['space'] == 'IKB' for p in targets),
                    target_public=sum(kb[p]['space'] == 'KB' for p in targets),
                    jira_ids=sorted(tickets), page_ids=sorted(pages), target_ids=sorted(targets))

    def relation(decision):
        value = decision['relation']
        return RELATION_LABELS.get(value, value)

    def spaces(decision):
        return {kb[p]['space'] for p in decision['page_ids']}

    current = [r for r in assignments if r['current']]
    summary = dict(total_jira=len(jira), total_kb=len(kb),
                   relations=dict(Counter(relation(d) for d in decisions)),
                   all_problem=counts(assignments, article_only), current=counts(current, article_only))
    summary['mapping'] = []
    for scope, selected in [('Task relevant', [d for d in decisions if relation(d) in {'Direct', 'Partial'}]),
                            ('Contextual', [d for d in decisions if d['page_ids']])]:
        for space in ['IKB', 'KB']:
            pages = {p for d in selected for p in d['page_ids'] if kb[p]['space'] == space}
            tickets = {d['jira_id'] for d in selected if space in spaces(d)}
            summary['mapping'].append(dict(scope=scope, space=space, articles=len(pages), jira=len(tickets)))
    summary['groups'] = [dict(code=g, category=GROUPS[g], **counts(
        [r for r in assignments if r['group'] == g], [r for r in article_only if r['code'][0] == g])) for g in GROUPS]
    codes = sorted({r['code'] for r in [*assignments, *article_only]})
    summary['subcategories'] = [dict(code=c, **counts([r for r in assignments if r['code'] == c],
                                                      [r for r in article_only if r['code'] == c])) for c in codes]
    summary['unmapped_kb'] = len(kb) - len({p for d in decisions for p in d['page_ids']})
    summary['explicit_kb_feedback_jira'] = len({r['jira_id'] for r in assignments if r['basis'] == 'Explicit KB feedback'})
    summary['exclusive'] = dict(Counter('Both spaces' if spaces(d) == {'IKB', 'KB'} else
                                        'Internal only' if spaces(d) == {'IKB'} else
                                        'Public only' if d['page_ids'] else 'No article' for d in decisions))
    carriers = {}
    for p, article in kb.items():
        title = article['title'].lower()
        carriers[p] = ('Agency issue log' if 'known issues' in title or 'troubleshooting log' in title else
                       'FAQ or reference repository' if any(word in title for word in ('faq', 'repository', 'readme')) else
                       'Other guide or reference')
    summary['carriers'] = [dict(carrier=c, articles=sum(v == c for v in carriers.values()),
                                mapped_articles=len({p for d in decisions for p in d['page_ids'] if carriers[p] == c}),
                                jira=len({d['jira_id'] for d in decisions if any(carriers[p] == c for p in d['page_ids'])}))
                           for c in ['Agency issue log', 'FAQ or reference repository', 'Other guide or reference']]
    return summary


def run(dataset: Path, decisions: Path, assignments: Path, article_only: Path, output: Path) -> None:
    """Rebuild English summary from existing final reviewed records."""
    result = summarize(read_jsonl(dataset / 'product_issues.jsonl'), read_jsonl(dataset / 'kb_pages.jsonl'),
                       read_json(decisions), read_json(assignments), read_json(article_only))
    write_json(output / 'census_summary.json', result)
