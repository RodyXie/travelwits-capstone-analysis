# Reproduction guide

## 1. Scope and source provenance

This implementation was recovered from the supplied 37-file Python archive, not from the report alone. The historical phases have different units and methods. Do not mix them into a single denominator. The original date-stamped folders are preserved inside the local-only workspace because several scripts rely on their relative layout. See `SOURCE_INVENTORY.md` for the exact paths and dispositions, and `SOURCE_MANIFEST.json` for checksums.

The earlier generic CSV workflow is retained for compatibility, but it does not reproduce the original methods. Use `travelwits-original` for historical export workflows.

## 2. Private inputs

Stage the original archive using `scripts/stage_originals.py`. The following files must exist in the original dataset to run all analytical phases:

| Input (relative to original dataset) | Purpose |
| --- | --- |
| `conversations.jsonl` | Intercom source records |
| `product_issues.jsonl` | Jira Product Issue records and comments |
| `kb_pages.jsonl` | Confluence article snapshot |
| `outputs/kb_full_corpus_20261122/scene_design.json` | Analyst-defined scene route design |
| `outputs/kb_jira_census_20261122/data/jira_review_packets.json` | Per-ticket handling comments and review packets |
| `outputs/kb_jira_census_20261122/jira_decisions.tsv` | Original manually reviewed article matches and issue codes |
| `outputs/kb_jira_census_20261122/english_findings.tsv` | English analyst rationales |
| `outputs/peer_analysis_review_20261123/workbook_extract.json` | Peer-reviewed operational labels and wait measurements |

The archive contains Python scripts only; none of these non-code files are included. The staging tool extracts the original manual scene override, article-only observation and priority overrides to ignored JSON configuration files. It also copies available final reviewed outputs for numerical verification. It does not infer missing reviewer decisions or generate substitute customer records.

## 3. Execution order

From the repository root, after installation and staging:

```bash
W=private/replay
CENSUS="$W/outputs/kb_jira_census_20261122"
FINAL="$W/outputs/kb_integrated_final_20261123"
```

Run the primary English workflow described in the README. The historical full-corpus review is optional to the Jira census because the latter starts from its own reviewer packets. The original manual review and integration stages may be replayed using:

```bash
# Full-corpus automated screen and manually coded scene review:
python scripts/replay_originals.py corpus

# Jira census: weighted retrieval and reviewed assignments:
python scripts/replay_originals.py census

# Merge the November final case corrections and peer workbook indicators:
python scripts/replay_originals.py integration
```

All commands write only to the staged copy. These original scripts retain their historical mixed-language input labels and output names; the tracked computational modules and documentation are in English. The old report revision utilities are retained in the staging workspace but are not part of the automated numerical replay.

If the approved final JSON outputs already exist in the original dataset, staging copies them and the following English commands can be run directly without replaying the manual scripts:

```bash
travelwits-original gaps --dataset "$W" \
  --decisions "$FINAL/data/final_decisions.json" \
  --assignments "$FINAL/data/issue_register.json" \
  --article-only "$W/local_config/article_only.json" \
  --out "$W/english/gaps"

travelwits-original operations --dataset "$W" \
  --workbook "$W/outputs/peer_analysis_review_20261123/workbook_extract.json" \
  --out "$W/english/operations"

travelwits-original priority --dataset "$W" \
  --decisions "$FINAL/data/final_decisions.json" \
  --assignments "$FINAL/data/issue_register.json" \
  --article-only "$W/local_config/article_only.json" \
  --priority-overrides "$W/local_config/priority_overrides.json" \
  --out "$W/english/priority"
```

Compare the English output summary to the approved final `census_summary.json` by numerical field; relation labels are translated. Compare queue entries to `repair_queue.json` and operational measures to the `operations` section. Review any discrepancy before publishing.

## 4. Original statistical rules

### Phase 1

Preserve original fields alongside normalized fields, inspect duplicates without deleting records, and apply deterministic first-match keyword themes. Formal linking uses the Jira `intercom_conversation_id` and Intercom `conversation_id` only. The original first-pass theme categorization is not a validated business taxonomy. The original `handling_metrics.csv` labels the median of `median_time_to_reply_s` as first reply; this historical label is preserved for regression, but should not be presented as a verified first-human-reply measure without checking source semantics. The workbook listed in historical documentation was not generated by the supplied `build_phase1.py` script.

### Phase 2

Use the reverse Jira ID mapping plus valid Intercom structured Jira keys. Text references are a distinct unverified evidence group. Count unique conversations separately from Jira records, retain one-to-many mappings, and distinguish a resolved system status from a verified outcome. The original code counts null-category linked conversations using a null comparison; this convention is retained.

### Full-corpus KB screening (November 22)

The original regex scene taxonomy assigns provisional labels to all retained records, with an analyst scene override externalized to local configuration. Exact page identifiers and normalized long-title matches are evidence of article identity, not confirmed use. The nine rubric signals are lexical cues, not validated quality scores. Article titles are doubled in this earlier corpus retrieval; the algorithm uses sublinear TF and smoothed IDF, L2-normalized float32 vectors, top five results, and scene-query weights of 0.70/0.25/0.05. Original set iteration in scene vocabulary frequency can change tie ordering across different Python hash seeds. Use a fixed `PYTHONHASHSEED` for repeatable new runs and retain approved historical artifacts. The manifest's historical run date is not the current execution date.

### Jira census retrieval (November 22)

Title text is repeated three times. Query summary is repeated twice; description is truncated to 3,500 characters. The algorithm combines 75% initial issue query and 25% selected handling text, using the original custom stop-word list, sublinear TF, smoothed IDF, L2 normalization, float32 scores and `numpy.argsort` top seven. Unlike the original positional zip, the refactor validates matching packet IDs and joins by ticket key to prevent silent misalignment. Candidate score is not evidence of sufficient guidance. Manual exact-phrase inspection and article comparison remain necessary.

### Final KB gaps and operations (November 23)

Count distinct Jira IDs, associated articles and repair targets independently. A ticket can receive multiple codes; group totals are not additive across categories. Include article-only observations without inventing an associated Jira. Separate historical/call-use feedback from current repair opportunities. The peer workbook is a supplemental lens: information requested, workaround recorded, closure without cause/action, and non-Done tickets with at least 30 days without comment. Reply-time statistics use only recorded numeric waits; no reply recorded is a separate count. These indicators do not establish KB causation. The prior script converts spreadsheet numeric zero to blank; this compatibility behavior is preserved and must be reviewed if the workbook format changes.

### Repair priority

Use the original risk (R), frequency (F), and knowledge (K) policy: `score = 3*R + 2*F + K`, with frequency thresholds of five and twenty distinct linked Jira tickets and `K=1`. Preserve article-specific risk and validation overrides in private configuration. An existing article is counted once as a repair target; C3 new-topic assignments become separate tasks. The original policy is a prioritization heuristic, not measured financial or causal impact.

## 5. Report and visualization utilities

All 37 original scripts are preserved byte-for-byte by staging. Report-generation and PDF QA scripts are not automatically executed: some depend on omitted intermediate files, hardcoded macOS fonts, an old local Node/Sharp runtime, document templates, or report pagination. The English core intentionally does not merge or overwrite report revisions with different content. The latest integrated English report builder supplied was `build_formal_contents.py` with `verify_formal_contents.py` as its associated QA script. The original Chinese client guide is archived privately, not silently translated or represented as part of the English public-facing code.

## 6. Verification and limitations

- All supplied Python files parse successfully and their source digests are recorded.
- 13 automated tests pass on synthetic records. The tests cover original export processing, structured linkage, corpus screen, census ranking, distinct counts, priority overrides and eligible operational denominators.
- The original Phase 1 CSV outputs and manifest, Phase 2 linkage fields and core counts, and Jira census candidate CSV and packets were compared to the source scripts on synthetic data. The full-corpus comparison matched CSVs in the same process; cross-process vocabulary tie order is not guaranteed.
- No original raw exports, full review ledgers, or workbook extraction were supplied in this archive, so the final client totals and report formatting cannot be verified until the local files are available. Do not claim a complete numerical reproduction based on tests alone.
