"""Phase 2 escalation baseline, derived from build_phase2_bingxin.py."""

import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from .common import read_jsonl, unique_index, write_json

LINKED = "Linked Product Issue ID"
OTHER = "Other Jira reference; relationship unverified"
NO_LINK = "No explicit Jira linkage found"


def assess_linkage(conversations, issues, articles):
    """Keep conversation-level evidence distinct from Jira-level counts."""
    conversation_index = unique_index(conversations, "conversation_id")
    issue_index = unique_index(issues, "key")
    unique_index(articles, "page_id")
    reverse = defaultdict(list)
    for issue in issues:
        cid = issue.get("intercom_conversation_id")
        if cid in conversation_index:
            reverse[cid].append(issue["key"])
    records = []
    for line, conversation in enumerate(conversations, 1):
        cid = conversation["conversation_id"]
        escalation = conversation.get("escalation", {})
        refs = sorted(set(re.findall(r"CRUIS-\d+", json.dumps(conversation))))
        key = escalation.get("jira_issue_key")
        keys = sorted(set(reverse.get(cid, []) + ([key] if key in issue_index else [])))
        group = LINKED if keys else OTHER if refs or escalation.get("has_jira_link") else NO_LINK
        records.append(dict(
            intercom_id=cid, source_line=line, category=conversation.get("category"),
            ticket_state=conversation.get("ticket_state"), matched_product_jira=keys,
            text_jira_references=refs,
            other_structured_jira_key=key if key not in issue_index else None,
            generic_escalated=escalation.get("escalated"), evidence_group=group,
            resolution_review=("Marked resolved; actual resolution unverified"
                               if conversation.get("ticket_state") == "resolved"
                               else "Not marked resolved or status missing"),
            necessity="Not manually reviewed",
        ))
    known = {row["intercom_id"] for row in records if row["matched_product_jira"]}
    counts = Counter(row["evidence_group"] for row in records)
    category_rows = []
    for category, count in Counter(row.get("category") or "Unclassified" for row in conversations).most_common():
        # This retains the original category convention: missing categories are null.
        matched = sum(row.get("category") == (None if category == "Unclassified" else category)
                      and row["conversation_id"] in known for row in conversations)
        category_rows.append(dict(category=category, conversations=count, linked_conversations=matched))
    summary = dict(
        counts=dict(counts), intercom=len(conversations), jira=len(issues), kb=len(articles),
        matched_jira=sum(map(len, reverse.values())),
        unique_reverse_linked_conversations=len(reverse),
        unique_matched_conversations=len(known),
        jira_missing_conversation_id=sum(not x.get("intercom_conversation_id") for x in issues),
        jira_unmatched_conversation_id=sum(bool(x.get("intercom_conversation_id")) and x["intercom_conversation_id"] not in conversation_index for x in issues),
        intercom_missing_category=sum(not x.get("category") for x in conversations),
        generic_escalated=sum(bool((x.get("escalation") or {}).get("escalated")) for x in conversations),
        has_jira_link=sum(bool((x.get("escalation") or {}).get("has_jira_link")) for x in conversations),
        kb_spaces=dict(Counter(x.get("space") for x in articles)),
        category_distribution=category_rows,
        one_to_many={key: value for key, value in reverse.items() if len(value) > 1},
        unlinked_ticket_states=dict(Counter(row["ticket_state"] or "Missing" for row in records if row["evidence_group"] == NO_LINK)),
    )
    assert sum(counts.values()) == len(conversations)
    assert sum(row["conversations"] for row in category_rows) == len(conversations)
    return records, summary


def run(dataset: Path, output: Path) -> None:
    """Write the English baseline, audit records and source hashes."""
    names = ["conversations.jsonl", "product_issues.jsonl", "kb_pages.jsonl"]
    records, summary = assess_linkage(*(read_jsonl(dataset / name) for name in names))
    output.mkdir(parents=True, exist_ok=True)
    summary["sha256"] = {name: hashlib.sha256((dataset / name).read_bytes()).hexdigest() for name in names}
    with (output / "audit.jsonl").open("w", encoding="utf-8") as stream:
        for row in records:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    write_json(output / "verification.json", summary)
    lines = ["# Phase 2: Escalation evidence baseline", "", "| Metric | Count |", "| --- | ---: |"]
    for key in (
        "intercom",
        "jira",
        "kb",
        "matched_jira",
        "unique_reverse_linked_conversations",
        "unique_matched_conversations",
        "jira_missing_conversation_id",
        "jira_unmatched_conversation_id",
        "intercom_missing_category",
    ):
        lines.append(f"| {key.replace('_', ' ').capitalize()} | {summary[key]} |")
    lines += ["", "## Evidence groups", "", "| Group | Conversations |", "| --- | ---: |"]
    lines += [f"| {key} | {count} |" for key, count in summary["counts"].items()]
    lines += [
        "",
        "Text references are not confirmed escalations. Resolved is a system status, not evidence of successful resolution. The export contains Product Issues, not all Jira types. These counts are not a product-issue escalation rate or an avoidable-escalation rate.",
        "",
    ]
    (output / "escalation_baseline.md").write_text("\n".join(lines), encoding="utf-8")
