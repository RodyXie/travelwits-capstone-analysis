# Analysis methods

## Resolution outcomes and customer follow-up

`full_analysis.py` reads all three exports and joins Jira records to Intercom conversations by exact conversation ID. It distinguishes parent tickets, focal subproblems, and distinct conversations.

Outcome decisions are recorded in the `VF`, `VW`, `EX`, and `UN` sets and case-specific overrides, including the `split` and `manual_notes` structures. These encode the earlier review of the supplied records. Comment and message searches gather evidence references and support conversation screening. They are not a new independent adjudication of those records.

The outcome categories are verified correction, verified workaround, explanation or limitation, explicitly unresolved, and insufficient evidence. A closed ticket is not automatically a verified correction. An executed workaround is separate from a permanent fix. Customer acknowledgment is separate from explicit confirmation of successful use.

Metrics use different units and eligibility rules. The JSON retains numerators, denominators, source locations, and review fields. Follow-up completeness fields retain their recorded validation status. Review-sample worksheets are review templates; their presence does not mean an independent second review was completed.

## KB retrieval and case review

`prepare_review.py` builds a lexical article index. It uses token counts, inverse document frequency, document-length normalization, and term-frequency saturation. Article titles are weighted by including them twice. The formula is BM25-style lexical ranking, not TF-IDF vector similarity or an embedding model.

`build_analysis.py` retrieves candidate articles for every Jira ticket. It also contains the earlier focused review of 32 cases, with Jira keys, article IDs, comment references, findings, and action IDs. A retrieved article is a candidate. A reviewed mapping is a recorded case decision.

All 276 Jira records remain in the register. The customer-ticket cohort excludes four duplicate-status records and two internal tasks, leaving 270 tickets. The 32 focused reviews and 244 screening-only rows remain identifiable in the output.

The three historically mapped existing-guidance cases are an identified evidence subset. The script does not classify all other tickets as avoidable or unavoidable. Current article text and modification dates do not reconstruct earlier article versions.

The 15 proposed actions use P0, P1, and P2 action priorities. They include article changes, prerequisites, access considerations, verification, and handoff steps. A KB article cannot replace a product code change, supplier action, or authorized configuration change.

## Handoff changes

The handoff preserves the recorded decisions and aggregation logic. Machine-specific paths were replaced with configurable directories. The meeting transcript became optional source provenance. A CSV export helper and source-hash checks were added. The original KB Excel fallback now preserves XML-incompatible source control characters as literal Unicode escape sequences.

The source-file provenance lists the original paths within the project and the original SHA-256 hashes. Regression metrics are taken from the previously saved analysis JSON files.
