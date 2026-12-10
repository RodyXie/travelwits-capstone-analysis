# Data contract

> This document describes the earlier generic normalized-CSV demonstration, not the original source reproduction workflow. See [Reproduction Guide](REPRODUCTION_GUIDE.md) for the historical JSONL methods and inputs.


Input files are UTF-8 CSVs. IDs are strings. Prepare one row per entity and preserve leading zeros. The JSON mapping uses canonical field names as keys and actual CSV headers as values. Required mappings cannot be omitted. Optional fields can be omitted and are then unknown. The example mapping matches the synthetic fixtures, not a verified client export schema.

| Dataset | Required | Optional |
| --- | --- | --- |
| Intercom | `conversation_id` | `created_at`, `first_human_reply_at`, `closed_at`, `customer_confirmed`, `customer_notified`, `topic` |
| Jira | `ticket_id`, `intercom_conversation_id` (blank allowed) | `created_at`, `resolved_at`, `summary`, `description`, `comments`, `handoff_complete`, `troubleshooting_documented`, `engineering_required`, `resolution_verified`, `resolution_type`, `topic`, `avoidable_escalation` |
| Articles | `article_id`, `title`, `body` | None |

Use ISO 8601 timestamps with an explicit timezone. Naive timestamps are treated as UTC. Review flags accept yes/no, true/false, 1/0, or blank for unknown. Free-text comments must be preselected and combined upstream. Article text should be nonempty and normalized upstream.

The KB review worksheet has `ticket_id`, `article_id`, `article_title`, `rank`, `tfidf_similarity`, `match_type`, `gap_category`, `gap_subcategory`, `guidance_scope`, `applicability_complete`, `steps_complete`, `verification_complete`, `kb_used`, and `evidence`. Use consistent reviewer-approved category labels. Missing-guidance cases can have a blank article ID. The gap summarizer requires a valid ticket ID and nonempty evidence for every labeled row. It does not validate the semantic correctness of labels or evidence.

Outputs: validation and linkage summaries, topic counts, process metrics, candidate worksheet, gap-category and subcategory counts, and aggregate figures. Candidate worksheets and exact-search results can contain confidential article titles; store them under `outputs/` only.
