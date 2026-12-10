#!/usr/bin/env python3
"""Replay the historical analyst-coded stages in an isolated private workspace."""

import argparse
import subprocess
import sys
from pathlib import Path

PRIVATE = Path(__file__).resolve().parents[1] / 'private'
CENSUS = 'outputs/kb_jira_census_20261122'
CORPUS = 'outputs/kb_full_corpus_20261122'
FINAL = 'outputs/kb_integrated_final_20261123'
CORE = ('conversations.jsonl', 'product_issues.jsonl', 'kb_pages.jsonl')
STAGES = {
    'phase1': [('build_phase1.py', CORE)],
    'phase2': [('build_phase2_bingxin.py', CORE)],
    'corpus': [(f'{CORPUS}/analyze.py', CORE),
               (f'{CORPUS}/review.py', ('kb_pages.jsonl', f'{CORPUS}/scene_design.json', f'{CORPUS}/data/record_inventory.csv', f'{CORPUS}/data/kb_reference_evidence.csv', f'{CORPUS}/data/scene_inventory.csv'))],
    'census': [(f'{CENSUS}/retrieve.py', ('product_issues.jsonl', 'kb_pages.jsonl', f'{CENSUS}/data/jira_review_packets.json')),
               (f'{CENSUS}/build_data.py', ('product_issues.jsonl', 'kb_pages.jsonl', f'{CENSUS}/jira_decisions.tsv', f'{CENSUS}/data/jira_review_packets.json'))],
    'integration': [(f'{FINAL}/integrate_data.py', ('product_issues.jsonl', 'kb_pages.jsonl', f'{CENSUS}/data/final_decisions.json', f'{CENSUS}/data/issue_register.json', f'{CENSUS}/english_findings.tsv', 'outputs/peer_analysis_review_20261123/workbook_extract.json'))],
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=[*STAGES, 'all'])
    parser.add_argument('--workspace', type=Path, default=PRIVATE / 'replay')
    args = parser.parse_args()
    workspace = args.workspace.resolve()
    if not workspace.is_relative_to(PRIVATE.resolve()) or not (workspace / 'local_config/staging_manifest.json').is_file():
        raise ValueError('Use a workspace created by stage_originals.py')
    names = list(STAGES) if args.stage == 'all' else [args.stage]
    for name in names:
        for source, required in STAGES[name]:
            missing = [p for p in (source, *required) if not (workspace / p).is_file()]
            if missing:
                raise FileNotFoundError('Required input files are missing:\n' + '\n'.join(missing))
            if source.endswith('/analyze.py'):
                (workspace / CORPUS / 'data').mkdir(parents=True, exist_ok=True)
            print(f'Running historical source: {source}', flush=True)
            subprocess.run([sys.executable, str(workspace / source)], cwd=workspace, check=True)
    print('Replay completed. Compare the output with the original approved deliverables.')


if __name__ == '__main__':
    main()
