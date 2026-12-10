#!/usr/bin/env python3
"""Stage the exact 37 original sources and approved input files privately.

The archived files contain client identifiers, review notes and report text.
They must remain outside Git. This script verifies the supplied archive against
its source manifest, then copies only explicitly named inputs into a new local
workspace. It never changes the original dataset directory.
"""

import argparse
import ast
import hashlib
import json
import shutil
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

REPO = Path(__file__).resolve().parents[1]
PRIVATE = REPO / 'private'
MANIFEST = REPO / 'docs/SOURCE_MANIFEST.json'
CORE = ('conversations.jsonl', 'product_issues.jsonl', 'kb_pages.jsonl')
REVIEW_INPUTS = (
    'outputs/kb_full_corpus_20261122/scene_design.json',
    'outputs/kb_jira_census_20261122/data/jira_review_packets.json',
    'outputs/kb_jira_census_20261122/jira_decisions.tsv',
    'outputs/kb_jira_census_20261122/english_findings.tsv',
    'outputs/peer_analysis_review_20261123/workbook_extract.json',
)
OPTIONAL_REVIEWED_OUTPUTS = (
    'outputs/kb_integrated_final_20261123/data/final_decisions.json',
    'outputs/kb_integrated_final_20261123/data/issue_register.json',
    'outputs/kb_integrated_final_20261123/data/census_summary.json',
    'outputs/kb_integrated_final_20261123/data/repair_queue.json',
    'outputs/kb_integrated_final_20261123/english_findings.tsv',
)


def load_tree(path):
    return ast.parse(path.read_text(encoding='utf-8'))


def extract_scene_overrides(path):
    """Recover manually coded one-ticket overrides without committing its ID."""
    result = {}
    for node in ast.walk(load_tree(path)):
        if not isinstance(node, ast.If) or not isinstance(node.test, ast.BoolOp):
            continue
        key = None
        for condition in node.test.values:
            if (isinstance(condition, ast.Compare) and isinstance(condition.left, ast.Name)
                    and condition.left.id == 'rid' and len(condition.comparators) == 1
                    and isinstance(condition.comparators[0], ast.Constant)):
                key = condition.comparators[0].value
        if key is None:
            continue
        for statement in node.body:
            if (isinstance(statement, ast.Assign) and any(isinstance(target, ast.Name)
                    and target.id == 'scores' for target in statement.targets)):
                result[key] = ast.literal_eval(statement.value)
    if len(result) != 1:
        raise ValueError('Expected one original manual scene override; inspect source revision')
    return result


def extract_article_only(path):
    """Recover original article-only pages and repair targets from source code."""
    tree = load_tree(path)
    observations = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'article_only' for t in node.targets):
            observations = ast.literal_eval(node.value)
    targets = None
    for node in ast.walk(tree):
        if isinstance(node, ast.IfExp) and isinstance(node.test, ast.Name) and node.test.id == 'extra' and isinstance(node.body, ast.Set):
            targets = sorted(ast.literal_eval(node.body))
            break
    if not observations or not targets:
        raise ValueError('Original article-only configuration could not be extracted')
    return [dict(code=code, pages=pages, targets=targets) for code, pages in observations.items()]


def extract_priority_overrides(path):
    """Extract private article-specific priority and validation rules."""
    result = {'high_risk_articles': [], 'medium_risk_articles': [], 'owner_validation_articles': []}
    for node in ast.walk(load_tree(path)):
        if not isinstance(node, ast.Compare) or len(node.ops) != 1 or len(node.comparators) != 1:
            continue
        right = node.comparators[0]
        if isinstance(node.left, ast.Name) and node.left.id == 'pid':
            if isinstance(node.ops[0], ast.Eq) and isinstance(right, ast.Constant):
                result['high_risk_articles'].append(right.value)
            elif isinstance(node.ops[0], ast.In) and isinstance(right, ast.List):
                result['owner_validation_articles'].extend(ast.literal_eval(right))
        elif (isinstance(node.left, ast.Subscript) and isinstance(node.left.value, ast.Name)
              and node.left.value.id == 'task' and isinstance(node.left.slice, ast.Constant)
              and node.left.slice.value == 'article' and isinstance(node.ops[0], ast.In)
              and isinstance(right, ast.Set)):
            result['medium_risk_articles'].extend(ast.literal_eval(right))
    # The equality checks against pid also include the article-only code. Only
    # the risk expression assigns the high-risk exception; inspect it directly.
    high_risk = []
    for node in ast.walk(load_tree(path)):
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'R' for t in node.targets):
            for child in ast.walk(node.value):
                if (isinstance(child, ast.Compare) and isinstance(child.left, ast.Name)
                    and child.left.id == 'pid' and isinstance(child.ops[0], ast.Eq)
                    and isinstance(child.comparators[0], ast.Constant)):
                    high_risk.append(child.comparators[0].value)
    result['high_risk_articles'] = high_risk
    if not all(result.values()):
        raise ValueError('Original priority overrides could not be extracted')
    return {key: sorted(set(values)) for key, values in result.items()}


def stage(archive: Path, dataset: Path, workspace: Path):
    """Verify source hashes, then create an isolated workspace and review config."""
    dataset = dataset.resolve()
    workspace = workspace.resolve()
    if not workspace.is_relative_to(PRIVATE.resolve()) or workspace == PRIVATE.resolve():
        raise ValueError('Workspace must be a new subdirectory of the repository private/ folder')
    if workspace.exists():
        raise FileExistsError(f'Workspace already exists: {workspace}')
    if workspace.is_relative_to(dataset) or dataset.is_relative_to(workspace):
        raise ValueError('Original dataset and staged workspace must be separate')
    for name in CORE:
        if not (dataset / name).is_file():
            raise FileNotFoundError(dataset / name)
    entries = json.loads(MANIFEST.read_text(encoding='utf-8'))
    expected = {entry['source']: entry['sha256'] for entry in entries}
    with ZipFile(archive) as zipped:
        names = [entry.filename for entry in zipped.infolist() if not entry.is_dir()]
        if len(names) != len(set(names)) or set(names) != set(expected):
            raise ValueError('Archive differs from the 37-file source manifest')
        for name, digest in expected.items():
            member = PurePosixPath(name)
            if member.is_absolute() or '..' in member.parts or '\\' in name:
                raise ValueError('Unsafe archive member')
            if hashlib.sha256(zipped.read(name)).hexdigest() != digest:
                raise ValueError(f'Source checksum mismatch: {name}')
        workspace.mkdir(parents=True)
        # Read only validated regular-file content; no archive permissions or symlinks are restored.
        for name in expected:
            target = workspace / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(zipped.read(name))
    copied, missing = [], []
    for name in (*CORE, *REVIEW_INPUTS, *OPTIONAL_REVIEWED_OUTPUTS):
        source = dataset / name
        if source.is_file():
            target = workspace / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            copied.append(name)
        else:
            missing.append(name)
    (workspace / 'outputs/kb_integrated_final_20261123/data').mkdir(parents=True, exist_ok=True)
    config = workspace / 'local_config'
    config.mkdir()
    scene = extract_scene_overrides(workspace / 'outputs/kb_full_corpus_20261122/analyze.py')
    article = extract_article_only(workspace / 'outputs/kb_jira_census_20261122/build_data.py')
    (config / 'scene_overrides.json').write_text(json.dumps(scene, indent=2) + '\n', encoding='utf-8')
    (config / 'article_only.json').write_text(json.dumps(article, indent=2) + '\n', encoding='utf-8')
    overrides = extract_priority_overrides(workspace / 'outputs/kb_integrated_final_20261123/integrate_data.py')
    (config / 'priority_overrides.json').write_text(json.dumps(overrides, indent=2) + '\n', encoding='utf-8')
    (config / 'staging_manifest.json').write_text(json.dumps({'source_files': len(expected), 'copied_inputs': copied, 'missing_inputs': missing}, indent=2) + '\n', encoding='utf-8')
    print(f'Staged {len(expected)} original scripts and {len(copied)} inputs in {workspace}')
    for name in missing:
        print(f'NOT AVAILABLE: {name}')
    print('All staged client data and original source scripts must remain private and untracked.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--dataset', type=Path, required=True)
    parser.add_argument('--workspace', type=Path, default=PRIVATE / 'replay')
    args = parser.parse_args()
    stage(args.archive, args.dataset, args.workspace)


if __name__ == '__main__':
    main()
