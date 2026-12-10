# Analysis methodology

> This document describes the earlier generic normalized-CSV demonstration, not the original source reproduction workflow. See [Reproduction Guide](REPRODUCTION_GUIDE.md) for the historical JSONL methods and inputs.


## Data preparation and exploration

Normalize each export to one row per conversation, ticket or article. Validate unique identifiers, explicitly map fields, and report missingness. Topic counts use supplied labels only; unclassified records are reported separately. The original issue-labeling and message/comment extraction logic has not been recovered.

## Support process assessment

Link Jira tickets to Intercom conversations by explicit conversation ID. Retain unmatched Jira tickets and report linked tickets and unique linked conversations separately.

| Area | Metric | Population in this implementation |
| --- | --- | --- |
| Handling path | Complete handoff, documented troubleshooting, engineering required, avoidable escalation | Jira tickets with known review labels |
| Handling efficiency | Median first human reply and conversation closure time | Unique linked conversations with valid timestamp pairs |
| Handling efficiency | Median Jira resolution time | Jira tickets with valid timestamp pairs |
| Resolution outcomes | Verified resolution | Jira tickets with known review labels |
| Customer follow-up | Customer notified and confirmed | Unique linked conversations with known review labels |

Unknown labels are excluded from the yes-rate denominator, not treated as no. Negative or unparseable durations are excluded. Durations are elapsed hours (not business hours). Duration numerator is the count of valid pairs; denominator is population size. The original report's detailed eligibility criteria and outcome categories must be checked before using these results as official metrics.

## Knowledge base assessment

Fit a TF-IDF vectorizer to article title and body (English stop words, unigrams and bigrams, sublinear TF). Query using ticket summary, description and selected comments. Rank by cosine similarity with deterministic article-ID tie breaking. The top seven articles are candidates only; exact literal searches supplement the shortlist. These vectorizer parameters are reconstruction choices, not verified original settings.

Human reviewers determine direct, partial or background relevance, applicability conditions, steps, verification, evidence of use and gap category. A single ticket may map to multiple articles. Capture an evidence reference for every labeled gap. Deduplicate by ticket and category, then by ticket/category/subcategory. Percentages use all supplied Jira tickets; categories can overlap. Blank categories are not evidence of no gap. An unreviewed ticket remains unreviewed.
