import argparse
import os
import collections
import hashlib
import json
import math
import re
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
ROOT = Path(os.environ.get('TRAVELWITS_DATA_DIR', PROJECT / 'data'))
WORK = Path(os.environ.get('TRAVELWITS_OUTPUT_DIR', PROJECT / 'outputs')) / 'kb_gap_review'
WORK.mkdir(parents=True, exist_ok=True)

def read_jsonl(name):
    return [json.loads(line) for line in (ROOT / name).read_text(encoding='utf-8-sig').splitlines() if line.strip()]

ISSUES = read_jsonl('product_issues.jsonl')
PAGES = read_jsonl('kb_pages.jsonl')
CONVERSATIONS = read_jsonl('conversations.jsonl')
CONV = {item['conversation_id']: (line, item) for line, item in enumerate(CONVERSATIONS, 1)}
STOP = set('the a an of in for to is are was were and or on at with as it this that these those from by be been not can could would should will have has had i we you they he she our your their issue issues error problem ticket support customer client agent agency travelwits please thanks thank update updated person agency url image video handle id pcc'.split())

def tokens(text):
    words = re.findall(r'[a-z][a-z0-9_]{2,}', text.lower())
    return [word.rstrip('s') for word in words if word not in STOP and not re.match(r'(person|agency|agent)_\d+', word)]

DOCS = [collections.Counter(tokens(page['title'] + ' ' + page['title'] + ' ' + page['text'])) for page in PAGES]
DF = collections.Counter(word for doc in DOCS for word in doc)
IDF = {word: math.log(1 + (len(PAGES) - frequency + .5) / (frequency + .5)) for word, frequency in DF.items()}
AVERAGE_LENGTH = sum(sum(doc.values()) for doc in DOCS) / len(DOCS)

def candidates(issue, count=4):
    query = collections.Counter(tokens(issue['summary'] + ' ' + issue['summary'] + ' ' + (issue['description'] or '')[:2400] + ' ' + ' '.join(c['text'] for c in issue['comments'])))
    scores = []
    for page, doc in zip(PAGES, DOCS):
        length = sum(doc.values())
        score = sum(IDF.get(word, 0) * min(weight, 3) * doc[word] * 2.2 / (doc[word] + 1.2 * (.25 + .75 * length / AVERAGE_LENGTH)) for word, weight in query.items() if doc[word])
        scores.append((score, page))
    return [{'page_id': page['page_id'], 'space': page['space'], 'title': page['title'], 'score': round(score, 2)} for score, page in sorted(scores, key=lambda pair: pair[0], reverse=True)[:count]]

def clean(text, length=300):
    return re.sub(r'\s+', ' ', text or '').strip()[:length]

def brief(start, end):
    for line in range(start, min(end, len(ISSUES)) + 1):
        issue = ISSUES[line - 1]
        print(f"{line} {issue['key']} [{issue['status']}] {issue['summary']}")
        print('D', clean(issue['description'], 130))
        comments = issue['comments']
        ranked = [(n, comment) for n, comment in enumerate(comments, 1) if re.search(r'fix|config|by design|expected|root cause|need to|support|knowledge|KB|because|problem|implemented|change|enabled|disabled', comment['text'], re.I)]
        for number, comment in (ranked[-2:] if ranked else list(enumerate(comments, 1))[-1:]):
            print('C' + str(number), clean(comment['text'], 260))
        print('KB', '; '.join(p['page_id'] + ' ' + p['title'][:65] for p in candidates(issue, 2)))

def cases(keys):
    for line, issue in enumerate(ISSUES, 1):
        if issue['key'] not in keys:
            continue
        print('\nCASE', line, issue['key'], issue['summary'], issue['status'])
        print('DESCRIPTION', issue['description'])
        for n, c in enumerate(issue['comments'], 1):
            print(f"C{n} {c['created_at']} {c['text']}")
        pair = CONV.get(issue.get('intercom_conversation_id'))
        if pair:
            print('INTERCOM', pair[0], pair[1]['conversation_id'], pair[1]['state'])
            for n, message in enumerate(pair[1]['messages'], 1):
                print(f"M{n} {message['created_at']} {message['author_role']} {clean(message['text'], 1900)}")

def pages(ids):
    for line, page in enumerate(PAGES, 1):
        if page['page_id'] in ids:
            print('\nKB', line, page['page_id'], page['title'], page['last_modified'])
            print(page['text'])

if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['brief', 'case', 'page', 'save'])
    parser.add_argument('values', nargs='*')
    args = parser.parse_args()
    if args.mode == 'brief':
        brief(*map(int, args.values))
    elif args.mode == 'case':
        cases(set(args.values))
    elif args.mode == 'page':
        pages(set(args.values))
    else:
        records = []
        for line, issue in enumerate(ISSUES, 1):
            records.append({'line': line, 'key': issue['key'], 'candidates': candidates(issue)})
        (WORK / 'retrieval.json').write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding='utf-8')
        print('Retrieved candidates for', len(records), 'issues from', len(PAGES), 'pages')
