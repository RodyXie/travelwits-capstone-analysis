# Jira Product Issues and Confluence knowledge base, PII removed

Companion to the Intercom support conversations dataset: same six-month window, same placeholders.

- `product_issues.jsonl`: 276 Jira escalations whose `Type` is "Product Issue", created 2026-03-08 to 2026-09-08,
  with 1,769 comments.
- `kb_pages.jsonl`: 456 knowledge base pages as of 2026-09-23: 86 from the client-facing KB and 370 from the internal
  KB (IKB).
- `product_issues_summary.json`, `kb_pages_summary.json`: counts for sanity checking.

## Joining with the Intercom dataset

- `intercom_conversation_id` equals `conversation_id` in the Intercom file. 219 issues link a conversation; 215 of those
  conversations are in the Intercom file.
- Placeholders are shared across all three files: `AGENCY_12`, `PERSON_40`, `EMAIL_7`, or `AGENT_3` refers to the same
  entity in the Intercom, Jira, and Confluence data.
- Each issue's `agency` field names the customer agency that raised it (271 of 276 issues).

## Redaction conventions

| Placeholder | Meaning |
|---|---|
| `PERSON_n` | any named person in text (advisors, travelers, customers, staff named in prose) |
| `AGENCY_n` | travel agency or host agency, in text, in the `agency` field, and in labels |
| `EMAIL_n` | an email address |
| `AGENT_n` | TravelWits staff as comment author, reporter, assignee, or @mention; numbered like Intercom message authors |
| `[SECRET]` | password, passcode, access token, or credential share link |
| `[GDS_RECORD]` | a pasted block of raw Sabre GDS (Global Distribution System) output |
| `[PCC]` | a Sabre pseudo city code |
| `[BOOKING_ID]`, `[ID]`, `[INVOICE_ID]`, `[NUMBER]`, `[CARD_NUMBER]` | booking references and other identifiers |
| `[PHONE]`, `[URL]`, `[HANDLE]`, `[ADDRESS]` | removed, not distinguishable |
| `[IMAGE]`, `[VIDEO]`, `[FILE]` | where a screenshot, video, or attached file appeared; the content is not included |

Industry vocabulary (GDS and supplier names, airlines, cruise lines, hotel brands, TravelWits product names) is kept.
Bracketed words not listed above, such as `[ERROR]` or `[HOTEL_NAME]`, are part of the original text (log levels and
email-template merge fields), not redactions.

## Record structure

`product_issues.jsonl`, one issue per line:

- `key` (the real Jira key), `issue_type`, `status`, `status_category`, `priority`, `created_at`, `resolved_at` (UTC)
- `labels`: technical labels as-is, agency labels as `AGENCY_n`
- `agency`: `AGENCY_n`, "TravelWits" for internal issues, or null
- `intercom_conversation_id`, `reporter`, `assignee` (`AGENT_n`)
- `summary`, `description`, `comments[]` (`author`, `created_at`, `text`), `linked_issues[]` (Jira keys)
- `has_attachments`, `attachment_count`, `media` (`images`, `videos`, `files` embedded in the text)

`kb_pages.jsonl`, one page per line:

- `space` (`KB` or `IKB`), `page_id`, `title`, `parent_title`, `last_modified` (UTC)
- `scope_reason` (IKB only): `product-howto`, `product-troubleshooting`, or `support-handling`
- `text`, `has_attachments`, `attachment_count`, `media`

Text fields are plain text with light markdown: `#` headings, `-` and `1.` lists, `| a | b |` table rows, fenced code
blocks, and `--- warning panel ---` / `--- expand: <title> ---` boundaries around Confluence panels and expands.

## Scope

- Issues: only `Type` = "Product Issue". Feature, customization, data-migration, and Retool requests are excluded.
- KB: every current page except 13 that have no text once media is removed (9 of them are video-only tutorials).
- IKB: product how-to, product troubleshooting, and generic support handling, escalation, and communication pages.
  Company and business, engineering, credential, onboarding and setup, and client-specific pages are not included.

## Caveats

- Redaction was automated (credential and GDS detection, pattern rules, a name gazetteer shared with the Intercom
  dataset, and named-entity recognition in two passes). Expect occasional over-redaction and rare misses.
- One staff member can appear as `AGENT_n` (author, mention) and as `PERSON_n` (named in prose), as in the Intercom data.
- Some agencies are named after their owner and can appear as `AGENCY_n` in `agency` and as `PERSON_n` in text.
- An agency written in different forms (short name and full name) can carry two `AGENCY_n` values.
- Jira keys mentioned inside text may appear as `[ID]`.
