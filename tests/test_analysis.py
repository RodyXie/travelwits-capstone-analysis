"""Synthetic examples only; no client records."""
from pathlib import Path
import pandas as pd
import pytest
from travelwits_analysis.io import load_config, read_export
from travelwits_analysis.linking import link_intercom_jira, linkage_summary
from travelwits_analysis.process import assess_process
from travelwits_analysis.kb import rank_articles, exact_article_search, summarize_gaps, make_review_template
from travelwits_analysis.exploration import summarize_topics
from travelwits_analysis.cli import main

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / 'tests/fixtures'
MAP = ROOT / 'configs/column_mapping.example.json'

@pytest.fixture
def datasets():
    mapping = load_config(MAP)
    return {k: read_export(FIX / f'{k}.csv', k, mapping) for k in ('intercom','jira','articles')}


def test_linkage(datasets):
    joined = link_intercom_jira(datasets['intercom'], datasets['jira'])
    result = linkage_summary(joined).iloc[0]
    assert result.linked_jira_tickets == 3
    assert result.linked_unique_conversations == 2
    assert result.unlinked_jira_tickets == 1


def test_metrics(datasets):
    joined = link_intercom_jira(datasets['intercom'], datasets['jira'])
    result = assess_process(joined).set_index('metric')
    assert result.loc['hours_to_first_human_reply','value'] == 2
    assert result.loc['intercom_customer_confirmed','denominator'] == 2
    assert result.loc['troubleshooting_documented','denominator'] == 2
    assert result.loc['resolution_verified','denominator'] == 3


def test_retrieval(datasets):
    ranked = rank_articles(datasets['jira'], datasets['articles'])
    assert len(ranked) == 12
    assert ranked.loc[ranked.ticket_id.eq('T1')].iloc[0].article_id == 'A1'
    assert exact_article_search(datasets['articles'], 'recovery link').article_id.tolist() == ['A1']
    assert make_review_template(ranked).gap_category.eq('').all()


def test_gap_deduplication(datasets):
    rows = pd.DataFrame([
        ('T1','A1','incomplete','applicability','Example evidence'),
        ('T1','A2','incomplete','applicability','Another example'),
        ('T1','A3','incomplete','steps','Example evidence'),
        ('T2','','missing','no match','Example evidence'),
    ], columns=['ticket_id','article_id','gap_category','gap_subcategory','evidence'])
    cat, sub = summarize_gaps(rows, datasets['jira'])
    assert cat.set_index('gap_category').loc['incomplete','unique_ticket_count'] == 1
    assert sub.unique_ticket_count.sum() == 3
    rows.loc[0,'evidence'] = ''
    with pytest.raises(ValueError, match='evidence'):
        summarize_gaps(rows, datasets['jira'])


def test_topics(datasets):
    result = summarize_topics({k: datasets[k] for k in ('intercom','jira')})
    assert result['count'].sum() == 6
    assert result.topic.eq('(unclassified)').all()


def test_cli(tmp_path):
    out = tmp_path / 'rank.csv'
    assert main(['--mapping',str(MAP),'kb-rank','--jira',str(FIX/'jira.csv'),'--articles',str(FIX/'articles.csv'),'--out',str(out)]) == 0
    assert len(pd.read_csv(out)) == 12
    counts = tmp_path / 'counts.csv'
    pd.DataFrame({'topic':['a','b'],'count':[1,2]}).to_csv(counts,index=False)
    chart = tmp_path/'chart.png'
    assert main(['plot','--input',str(counts),'--label','topic','--value','count','--out',str(chart)]) == 0
    assert chart.stat().st_size > 0
