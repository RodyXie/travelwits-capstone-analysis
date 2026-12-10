"""English entry point for the original-export analysis modules."""

import argparse
from pathlib import Path

from . import corpus, gaps, linkage, operations, phase1, priority, retrieval
from .common import read_json


def main(argv=None):
    parser = argparse.ArgumentParser(prog='travelwits-original', description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    for name, description in (
        ('phase1', 'Original data preparation and baseline'),
        ('linkage', 'Original Phase 2 evidence linkage'),
        ('corpus', 'Full-corpus screening and top-five retrieval'),
        ('census', 'Exact weighted top-seven Jira-to-KB retrieval'),
        ('gaps', 'Final reviewed gap aggregation'),
        ('priority', 'Original repair queue and priority scoring'),
        ('operations', 'Supplemental peer workbook metrics'),
    ):
        command = sub.add_parser(name, help=description)
        command.add_argument('--dataset', required=True, type=Path, help='Directory containing original JSONL exports')
        command.add_argument('--out', required=True, type=Path, help='Private output directory')
        if name == 'corpus':
            command.add_argument('--scene-overrides', required=True, type=Path, help='Private mapping, or an explicit empty JSON object for a new dataset')
        elif name == 'census':
            command.add_argument('--packets', required=True, type=Path)
            command.add_argument('--top-k', default=7, type=int)
        elif name in ('gaps', 'priority'):
            for option in ('decisions', 'assignments', 'article-only'):
                command.add_argument('--' + option, required=True, type=Path)
            if name == 'priority':
                command.add_argument('--priority-overrides', required=True, type=Path)
        elif name == 'operations':
            command.add_argument('--workbook', required=True, type=Path)
    args = parser.parse_args(argv)
    if args.command == 'phase1':
        phase1.run(args.dataset, args.out)
    elif args.command == 'linkage':
        linkage.run(args.dataset, args.out)
    elif args.command == 'corpus':
        corpus.run(args.dataset, args.out, read_json(args.scene_overrides))
    elif args.command == 'census':
        retrieval.run(args.dataset, args.packets, args.out, args.top_k)
    elif args.command == 'gaps':
        gaps.run(args.dataset, args.decisions, args.assignments, args.article_only, args.out)
    elif args.command == 'priority':
        priority.run(args.dataset, args.decisions, args.assignments, args.article_only, args.priority_overrides, args.out)
    elif args.command == 'operations':
        operations.run(args.dataset, args.workbook, args.out)


if __name__ == '__main__':
    main()
