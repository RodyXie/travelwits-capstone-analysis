"""Phase 1: original export cleaning, descriptive analysis and ID linkage.

Derived from build_phase1.py; the redundant Chinese report section is omitted.
"""
import csv, json, re, statistics, textwrap
from pathlib import Path
from collections import Counter, defaultdict
from datetime import datetime, timezone


def run(dataset: Path, output: Path) -> None:
    """Generate Phase 1 tables and the English findings report."""
    BASE = dataset.resolve()
    OUT = output.resolve()
    OUT.mkdir(parents=True, exist_ok=True)

    def load_jsonl(name):
        with open(BASE/name, encoding='utf-8') as f:
            return [json.loads(x) for x in f if x.strip()]

    conv, issues, kb = load_jsonl('conversations.jsonl'), load_jsonl('product_issues.jsonl'), load_jsonl('kb_pages.jsonl')

    def norm(v):
        if v is None: return None
        if isinstance(v, str):
            v=re.sub(r'\s+', ' ', v).strip()
            return v.lower() if v else None
        return v
    def iso(v):
        if not v: return None
        try: return datetime.fromisoformat(v.replace('Z','+00:00')).astimezone(timezone.utc)
        except: return None
    def flat(row, dataset):
        if dataset=='intercom':
            st=row.get('stats',{}); es=row.get('escalation',{})
            return {
                'conversation_id':row['conversation_id'],
                'created_at_original':row.get('created_at'),
                'created_at_utc':iso(row.get('created_at')).isoformat() if iso(row.get('created_at')) else None,
                'updated_at_original':row.get('updated_at'),
                'state_original':row.get('state'),
                'state_clean':norm(row.get('state')) or 'unknown',
                'ticket_state_original':row.get('ticket_state'),
                'ticket_state_clean':norm(row.get('ticket_state')) or 'unknown',
                'category_original':row.get('category'),
                'category_clean':norm(row.get('category')) or 'unknown',
                'query_type_original':row.get('query_type'),
                'query_type_clean':norm(row.get('query_type')) or 'unknown',
                'language_original':row.get('language'),
                'language_clean':norm(row.get('language')) or 'unknown',
                'team_assignee_id':row.get('team_assignee_id') or 'unknown',
                'admin_assignee_id':row.get('admin_assignee_id') or 'unknown',
                'tags_original':json.dumps(row.get('tags',[]),ensure_ascii=False),
                'tags_clean':'|'.join(sorted(set(norm(x) for x in row.get('tags',[]) if norm(x)))) or 'unknown',
                'subject_original':row.get('subject'),
                'subject_clean':norm(row.get('subject')) or 'unknown',
                'description_original':row.get('description'),
                'description_clean':norm(row.get('description')) or 'unknown',
                'ai_issue_summary_original':row.get('ai_issue_summary'),
                'ai_issue_summary_clean':norm(row.get('ai_issue_summary')) or 'unknown',
                'resolution_original':row.get('resolution'),
                'resolution_clean':norm(row.get('resolution')) or 'unknown',
                'rating':row.get('rating'),
                'rating_remark_original':row.get('rating_remark'),
                'time_to_assignment_s':st.get('time_to_assignment_s'),
                'time_to_first_close_s':st.get('time_to_first_close_s'),
                'time_to_last_close_s':st.get('time_to_last_close_s'),
                'median_time_to_reply_s':st.get('median_time_to_reply_s'),
                'count_reopens':st.get('count_reopens',es.get('reopen_count')),
                'count_assignments':st.get('count_assignments'),
                'message_count':st.get('count_conversation_parts'),
                'escalated_signal':es.get('escalated'),
                'jira_issue_key_signal':es.get('jira_issue_key'),
                'message_count_customer':row.get('message_counts',{}).get('customer'),
                'message_count_agent':row.get('message_counts',{}).get('agent'),
                'message_count_bot':row.get('message_counts',{}).get('bot'),
            }
        if dataset=='jira':
            return {
                'jira_key':row['key'],
                'issue_type_original':row.get('issue_type'),
                'issue_type_clean':norm(row.get('issue_type')) or 'unknown',
                'status_original':row.get('status'),
                'status_clean':norm(row.get('status')) or 'unknown',
                'status_category_original':row.get('status_category'),
                'status_category_clean':norm(row.get('status_category')) or 'unknown',
                'priority_original':row.get('priority'),
                'priority_clean':norm(row.get('priority')) or 'unknown',
                'created_at_original':row.get('created_at'),
                'created_at_utc':iso(row.get('created_at')).isoformat() if iso(row.get('created_at')) else None,
                'resolved_at_original':row.get('resolved_at'),
                'resolved_at_utc':iso(row.get('resolved_at')).isoformat() if iso(row.get('resolved_at')) else None,
                'labels_original':json.dumps(row.get('labels',[]),ensure_ascii=False),
                'labels_clean':'|'.join(sorted(set(norm(x) for x in row.get('labels',[]) if norm(x)))) or 'unknown',
                'agency':row.get('agency') or 'unknown',
                'intercom_conversation_id':row.get('intercom_conversation_id'),
                'summary_original':row.get('summary'),
                'summary_clean':norm(row.get('summary')) or 'unknown',
                'description_original':row.get('description'),
                'description_clean':norm(row.get('description')) or 'unknown',
                'comment_count':len(row.get('comments',[])),
                'linked_issue_count':len(row.get('linked_issues',[])),
                'has_attachments':row.get('has_attachments'),
                'attachment_count':row.get('attachment_count'),
            }
        return {
            'page_id':row['page_id'],
            'space_original':row.get('space'),
            'space_clean':norm(row.get('space')) or 'unknown',
            'title_original':row.get('title'),
            'title_clean':norm(row.get('title')) or 'unknown',
            'parent_title_original':row.get('parent_title'),
            'parent_title_clean':norm(row.get('parent_title')) or 'unknown',
            'last_modified_original':row.get('last_modified'),
            'last_modified_utc':iso(row.get('last_modified')).isoformat() if iso(row.get('last_modified')) else None,
            'scope_reason_original':row.get('scope_reason'),
            'scope_reason_clean':norm(row.get('scope_reason')) or 'unknown',
            'text_original':row.get('text'),
            'text_clean':norm(row.get('text')) or 'unknown',
            'text_characters':len(row.get('text') or ''),
            'has_attachments':row.get('has_attachments'),
            'attachment_count':row.get('attachment_count'),
        }

    clean = {
        'intercom':[flat(x,'intercom') for x in conv],
        'jira_product_issues':[flat(x,'jira') for x in issues],
        'confluence':[flat(x,'kb') for x in kb],
    }
    def write_csv(name, rows):
        keys=list(dict.fromkeys(k for r in rows for k in r))
        with open(OUT/name,'w',newline='',encoding='utf-8') as f:
            w=csv.DictWriter(f,keys); w.writeheader(); w.writerows(rows)
    for n,r in clean.items(): write_csv(f'cleaned_{n}.csv',r)

    def missing(rows):
        keys=list(dict.fromkeys(k for r in rows for k in r)); n=len(rows)
        return [{
            'dataset':None,
            'field':k,
            'missing_count':sum(1 for r in rows if r.get(k) in (None,'',[],{})),
            'missing_pct':round(100*sum(1 for r in rows if r.get(k) in (None,'',[],{}))/n,1),
        } for k in keys]
    quality=[]
    for name,rows in clean.items():
        for x in missing(rows): x['dataset']=name; quality.append(x)
    write_csv('data_quality_missingness.csv',quality)

    def dupe_count(rows, keys):
        c=Counter(tuple(norm(r.get(k)) for k in keys) for r in rows); return sum(n-1 for n in c.values() if n>1)
    duplicates=[
        {'dataset':'Intercom','test':'exact source record','duplicate_excess_records':dupe_count(conv,['conversation_id'])},
        {'dataset':'Jira Product Issue','test':'exact source record','duplicate_excess_records':dupe_count(issues,['key'])},
        {'dataset':'Confluence','test':'exact source record','duplicate_excess_records':dupe_count(kb,['page_id'])},
        {
            'dataset':'Intercom',
            'test':'same created_at + normalized subject + normalized description',
            'duplicate_excess_records':dupe_count(conv,['created_at','subject','description']),
        },
        {'dataset':'Confluence','test':'same normalized title','duplicate_excess_records':dupe_count(kb,['title'])},
    ]
    write_csv('duplicate_checks.csv',duplicates)

    def top(rows,key, n=15):
        c=Counter((r.get(key) if r.get(key) not in (None,'') else 'unknown') for r in rows)
        return [{'dimension':key,'value':str(k),'count':v,'pct':round(v*100/len(rows),1)} for k,v in c.most_common(n)]
    summary=[]
    for key in ['category_clean','query_type_clean','language_clean','state_clean','team_assignee_id','tags_clean']:
        summary+=top(clean['intercom'],key)
    for key in ['status_clean','status_category_clean','priority_clean']:
        summary+=top(clean['jira_product_issues'],key)
    for key in ['space_clean','scope_reason_clean']:
        summary+=top(clean['confluence'],key)
    write_csv('descriptive_distributions.csv',summary)

    def theme(text):
        t=(text or '').lower()
        rules=[
            ('Hotel search/rates',r'hotel|rate code|rate code|room rate|availability'),
            ('Air booking/ticketing',r'flight|air booking|ticket|pnr|sabre'),
            ('Car rental',r'\bcar\b|rental|vehicle'),
            ('Booking management',r'booking|reservation|cancel|modify'),
            ('Payment/invoicing',r'payment|invoice|credit card|stripe|form of payment'),
            ('Configuration/access',r'config|setting|permission|access|login|pcc|queue'),
            ('Itinerary/client portal',r'itinerary|client facing|portal|traveler'),
            ('Integration/data sync',r'integration|sync|import|api|webhook'),
            ('Cruise',r'cruise'),
        ]
        hits=[x for x,p in rules if re.search(p,t)]
        return hits[0] if hits else 'Other/unclear'
    for r in clean['intercom']: r['theme']=theme(' '.join(str(r.get(k) or '') for k in ['subject_original','description_original','ai_issue_summary_original','resolution_original']))
    for r in clean['jira_product_issues']: r['theme']=theme((r.get('summary_original') or '')+' '+(r.get('description_original') or ''))
    write_csv('cleaned_intercom.csv',clean['intercom']); write_csv('cleaned_jira_product_issues.csv',clean['jira_product_issues'])
    themes=top(clean['intercom'],'theme')+top(clean['jira_product_issues'],'theme')
    for x in themes: x['source']='Intercom' if x['dimension']=='theme' and x in top(clean['intercom'],'theme') else 'Jira'
    # rebuild reliable sources
    themes=[]
    for src,rows in [('Intercom',clean['intercom']),('Jira Product Issue',clean['jira_product_issues'])]:
        for x in top(rows,'theme'): x['source']=src; themes.append(x)
    write_csv('issue_theme_counts.csv',themes)

    # Time and handling
    months=Counter(iso(r.get('created_at_original')).strftime('%Y-%m') for r in clean['intercom'] if iso(r.get('created_at_original')))
    monthly=[{'month':k,'intercom_conversations':v} for k,v in sorted(months.items())]
    write_csv('monthly_conversation_trend.csv',monthly)
    def med(field):
        vals=[r[field] for r in clean['intercom'] if isinstance(r.get(field),(int,float))]
        return round(statistics.median(vals)/3600,2) if vals else None
    handling=[
        {'metric':'Intercom conversations','value':len(conv)},
        {'metric':'Intercom created minimum UTC','value':min(r['created_at_original'] for r in clean['intercom'])},
        {'metric':'Intercom created maximum UTC','value':max(r['created_at_original'] for r in clean['intercom'])},
        {'metric':'Median first-close hours (non-missing)','value':med('time_to_first_close_s')},
        {'metric':'Median last-close hours (non-missing)','value':med('time_to_last_close_s')},
        {'metric':'Median first reply hours (non-missing)','value':med('median_time_to_reply_s')},
        {'metric':'Total reopen count','value':sum((r.get('count_reopens') or 0) for r in clean['intercom'])},
        {
            'metric':'Conversations reopened at least once',
            'value':sum((r.get('count_reopens') or 0)>0 for r in clean['intercom']),
        },
        {'metric':'Rated conversations','value':sum(r.get('rating') not in (None,'') for r in clean['intercom'])},
    ]
    write_csv('handling_metrics.csv',handling)

    # Deterministic identifier linkage.
    ids=Counter(r['conversation_id'] for r in clean['intercom'])
    jgroups=defaultdict(list)
    for r in clean['jira_product_issues']:
        if r.get('intercom_conversation_id'): jgroups[r['intercom_conversation_id']].append(r['jira_key'])
    matches=[]
    for r in clean['jira_product_issues']:
        cid=r.get('intercom_conversation_id'); status='matched' if cid in ids else ('missing_link_id' if not cid else 'unmatched_link_id')
        matches.append({
            'jira_key':r['jira_key'],
            'intercom_conversation_id':cid or 'unknown',
            'match_status':status,
            'jira_issues_for_intercom_id':len(jgroups.get(cid,[])) if cid else 0,
            'intercom_rows_for_id':ids.get(cid,0),
            'ambiguity':'one-to-many Jira-to-Intercom ID' if cid and len(jgroups[cid])>1 else ('none' if status=='matched' else 'not assessable'),
        })
    write_csv('jira_intercom_match_audit.csv',matches)
    matchsummary=[
        {'metric':'Jira Product Issues','count':len(issues)},
        {
            'metric':'Jira rows with Intercom ID',
            'count':sum(bool(r.get('intercom_conversation_id')) for r in clean['jira_product_issues']),
        },
        {'metric':'Jira rows matched to Intercom ID','count':sum(r['match_status']=='matched' for r in matches)},
        {'metric':'Jira rows with missing Intercom ID','count':sum(r['match_status']=='missing_link_id' for r in matches)},
        {
            'metric':'Jira rows with unmatched Intercom ID',
            'count':sum(r['match_status']=='unmatched_link_id' for r in matches),
        },
        {'metric':'Intercom IDs with >1 Jira issue','count':sum(len(x)>1 for x in jgroups.values())},
    ]
    for r in matchsummary: r['pct_of_jira']=round(100*r['count']/len(issues),1)
    write_csv('match_summary.csv',matchsummary)

    # KB / issue mapping: transparent title/text token matching and manual evidence categories.
    mvp=[r for r in kb if 'mvp process for product feedback' in (r.get('title') or '').lower()]
    def kbfind(terms, limit=3):
        scored=[]
        for r in kb:
            text=((r.get('title') or '')+' '+(r.get('text') or '')).lower()
            score=sum(1 for t in terms if t in text)
            if score: scored.append((score,r))
        return [f"{r['space']}:{r['page_id']} {r['title']}" for _,r in sorted(scored,key=lambda x:(-x[0],x[1]['title']))[:limit]]
    pi_theme=Counter(r['theme'] for r in clean['jira_product_issues'])
    theme_terms={
        'Hotel search/rates':['hotel','rate code','rate'],
        'Air booking/ticketing':['flight','ticket','sabre'],
        'Car rental':['car','rental'],
        'Booking management':['booking','reservation','cancel'],
        'Payment/invoicing':['payment','invoice','credit card'],
        'Configuration/access':['configuration','access','pcc','queue'],
        'Itinerary/client portal':['itinerary','portal'],
        'Integration/data sync':['integration','sync'],
        'Cruise':['cruise'],
        'Other/unclear':['error'],
    }
    mapping=[]
    for th,n in pi_theme.most_common():
        rows=[r for r in clean['jira_product_issues'] if r['theme']==th]
        evidence=' | '.join(r['summary_original'] or '' for r in rows[:3])
        has_eng=any(re.search(
            r'bug|error|not working|incorrect|fail|exception|backend|frontend',
            ((r['summary_original'] or '')+' '+(r['description_original'] or '')).lower(),
        ) for r in rows)
        articles=kbfind(theme_terms.get(th,[]))
        classification='Engineering-required' if has_eng else 'Unclear'
        basis='Issue text contains defect/error language; documentation cannot itself repair product behavior.' if classification=='Engineering-required' else 'The supplied extract classifies these as Product Issues, but this thematic screen does not establish whether a given case is a defect, configuration case, or guidance gap.'
        mapping.append({
            'product_issue_theme':th,
            'jira_escalation_count':n,
            'intercom_theme_count':sum(r['theme']==th for r in clean['intercom']),
            'sample_jira_summaries':evidence,
            'confluence_candidates':' || '.join(articles) if articles else 'none found by transparent keyword screen',
            'classification':classification,
            'judgment_basis':basis,
            'evidence_limitations':'Automated topical grouping; attachment contents absent; keyword candidates are not proof of content adequacy; Jira extract contains Product Issues only.',
        })
    write_csv('recurring_product_issue_confluence_map.csv',mapping)

    # Field dictionary.
    dictrows=[]
    for dataset,rows in clean.items():
        raw=rows[0]
        for f in raw:
            meaning={
                'conversation_id':'Stable Intercom conversation identifier; join key to Jira intercom_conversation_id.',
                'jira_key':'Jira issue key; unique identifier in provided Jira extract.',
                'page_id':'Confluence page identifier; unique within supplied KB.',
                'created_at_original':'Original UTC timestamp as supplied.',
                'created_at_utc':'Parsed ISO UTC timestamp.',
                '*_clean':'Normalized value: trimmed/collapsed whitespace and lowercased; missing categorical/text values become unknown.',
                '*_original':'Supplied value retained without alteration.',
            }.get(
                f,
                'Flattened supplied field; see raw JSONL and cleaning rules for provenance.',
            )
            if f.endswith('_clean'): meaning={'conversation_id':'','jira_key':''}.get(
                f,
                'Normalized value: trimmed/collapsed whitespace and lowercased; no raw values overwritten.',
            )
            dictrows.append({'dataset':dataset,'field':f,'definition':meaning})
    write_csv('data_dictionary.csv',dictrows)

    def pct(x,d): return f'{100*x/d:.1f}%'
    matchn=sum(r['match_status']=='matched' for r in matches)
    first=handling[3]['value']; last=handling[4]['value']; rated=handling[-1]['value']; reopened=handling[-2]['value']
    top_inter=Counter(r['theme'] for r in clean['intercom']).most_common(8)
    top_pi=pi_theme.most_common(8)
    dist_issue=Counter(r['issue_type_clean'] for r in clean['jira_product_issues'])
    mvp_title=mvp[0]['title'] if mvp else 'not found'
    report=f'''# TravelWits Capstone Phase 1 - Initial Findings

    ## English client briefing

    ### Executive summary

    1. The supplied Intercom export contains **{len(conv):,} conversations** from {min(r['created_at_original'] for r in clean['intercom'])[:10]} to {max(r['created_at_original'] for r in clean['intercom'])[:10]}. It is the principal source for support-volume and handling analysis.
    2. The supplied Jira extract contains **{len(issues):,} Support Escalation / Product Issue records**. It does **not** contain Feature Request or Customization Request records. Their counts and shares are therefore unavailable, rather than zero.
    3. Deterministic joining on `jira.intercom_conversation_id = intercom.conversation_id` matches **{matchn:,}/{len(issues):,} ({pct(matchn,len(issues))})** Jira records. **{sum(r['match_status']=='missing_link_id' for r in matches):,}** have no link ID and **{sum(r['match_status']=='unmatched_link_id' for r in matches):,}** point to an ID absent from the supplied Intercom export.
    4. The Jira extract has **{sum(len(x)>1 for x in jgroups.values()):,} Intercom IDs linked to more than one Jira issue**. These one-to-many cases should remain issue-level in any rate analysis.
    5. The top deterministic issue themes in Intercom are {', '.join(f'{k} ({v:,})' for k,v in top_inter[:3])}; the theme labels are transparent keyword groupings, not a client-validated taxonomy.
    6. Across Jira Product Issues, the leading themes are {', '.join(f'{k} ({v:,})' for k,v in top_pi[:3])}. Many issue descriptions use defect/error language, so the initial classification is intentionally conservative: documentation may support triage but cannot be assumed to fix a product defect.
    7. Confluence contains **{len(kb):,} pages**: **{sum(r['space_clean']=='ikb' for r in clean['confluence']):,} internal** and **{sum(r['space_clean']=='kb' for r in clean['confluence']):,} external**. The supplied content covers hotels and cars; cruises are explicitly out of scope.
    8. The required article **“{mvp_title}”** was {'found' if mvp else 'not found'}. Its process definitions are the reference for treating Product Issues separately from Feature Requests and Customization Requests.

    ### Data quality summary

    - Exact-key duplicates: Intercom {duplicates[0]['duplicate_excess_records']}; Jira {duplicates[1]['duplicate_excess_records']}; Confluence {duplicates[2]['duplicate_excess_records']}. A same-title Confluence check reports {duplicates[4]['duplicate_excess_records']} duplicate-excess pages; title duplication is a review signal, not a deletion rule.
    - All raw values are retained in `*_original` columns. Normalized values are in `*_clean` columns. Unknown/missing categories are labelled `unknown`; no ambiguous records were removed.
    - Full field-level missingness appears in `data_quality_missingness.csv`. High missingness in available response/rating fields must be treated as availability limits, not as zero duration or zero ratings.
    - Attachment contents, screenshots/video, and internal agent notes are unavailable. Automated redaction can over-redact or rarely miss unusual forms. No identity reconstruction was attempted.
    - Formal escalation matching uses identifiers only. Text similarity was not used to assert any escalation link.

    ### Descriptive statistics

    | Metric | Result |
    |---|---:|
    | Intercom conversations | {len(conv):,} |
    | Intercom date range | {min(r['created_at_original'] for r in clean['intercom'])[:10]} to {max(r['created_at_original'] for r in clean['intercom'])[:10]} |
    | Jira Product Issues supplied | {len(issues):,} |
    | Confluence pages | {len(kb):,} |
    | Median first-close time, available values | {first} hours |
    | Median last-close time, available values | {last} hours |
    | Conversations reopened at least once | {reopened:,} |
    | Conversations with a rating | {rated:,} |

    Monthly Intercom volume and full distributions by category, query type, language, state, team, tag, Jira priority/status, and KB location are in the accompanying CSVs and workbook.

    ### Escalation category summary

    | Escalation category | Count | Share of supplied Jira extract | Interpretation |
    |---|---:|---:|---|
    | Product Issue / Support Escalation | {len(issues):,} | 100.0% | Available and analyzed |
    | Feature Request | Not supplied | n.a. | Do not infer as a knowledge gap |
    | Customization Request | Not supplied | n.a. | Do not infer as a knowledge gap |
    | Unknown | 0 in supplied extract | 0.0% | Dataset scope excludes other types |

    ### Initial conclusions

    - **Fact:** The identifier linkage supports an analysis of {pct(matchn,len(issues))} of supplied Product Issues at the Intercom-ticket level.
    - **Preliminary judgment:** Repeated Product Issue themes with relevant Confluence candidates merit a support-workflow review. Candidate content is not proof that a document is sufficient, current, or customer-appropriate.
    - **Fact:** The supplied Jira extract is scoped to Product Issues. Feature and customization demand cannot be benchmarked from it.
    - **Evidence insufficient:** An individual repeat issue should not be called documentation-addressable without client validation of the product behavior, actual support resolution path, and article applicability.

    ### Open questions for TravelWits

    1. Please confirm whether the Jira handoff is intentionally limited to Product Issues and, if not, supply Feature Request and Customization Request records or an approved aggregate.
    2. Please validate the semantics of Intercom category, query type, tags, ticket state, and escalation signals.
    3. Please confirm whether multiple Jira issues linked to one Intercom conversation represent distinct defects, duplicate reports, or follow-up work.
    4. Please identify whether the matched and unmatched Jira links reflect export coverage or a known workflow gap.
    5. Please review the theme taxonomy and the candidate Confluence matches before any prioritization.
    6. Please confirm the intended audience and freshness/ownership of internal versus external Confluence articles.

    ### Next analysis steps within Phase 1

    1. Client-validate taxonomy and a focused sample of candidate mappings.
    2. Reconcile unmatched Jira IDs and one-to-many relationships with the escalation workflow owner.
    3. Review the highest-frequency Product Issue themes with Product/Engineering to separate current defect, configuration, and guidance cases.
    4. Turn validated candidates into a question-to-content reference table with owner and content action.


    ## Cleaning rules and provenance

    1. Preserve original raw values as `*_original`; do not overwrite source JSONL.
    2. Parse ISO timestamps to UTC only where parseable; retain original timestamp text.
    3. For categorical/text fields, trim outer whitespace, collapse internal whitespace, and lowercase only in `*_clean` columns.
    4. Use `unknown` for missing categorical/text values after standardization; numeric missing values remain blank/null.
    5. Preserve tag/label arrays as JSON plus a deduplicated, sorted, pipe-delimited clean representation.
    6. Do not delete duplicates automatically. Report exact-key and selected near-duplicate checks separately.
    7. Formal Intercom-Jira linkage uses only supplied IDs; no text-match escalation assertions.
    8. Theme classification is a deterministic keyword screen documented in the analytical output; it is provisional and reviewable.

    ## Delivered files

    - The original workbook is a separate deliverable; this script generates the underlying tables.
    - `cleaned_intercom.csv`, `cleaned_jira_product_issues.csv`, `cleaned_confluence.csv`: cleaned extracts with originals preserved.
    - `data_dictionary.csv`, `data_quality_missingness.csv`, `duplicate_checks.csv`, `jira_intercom_match_audit.csv`, `recurring_product_issue_confluence_map.csv`: audit/support files.
    '''
    (OUT/'TravelWits_Phase1_Findings.md').write_text(report.replace("\n    ", "\n"),encoding='utf-8')

    manifest={
        'source_files':[
            'conversations.jsonl',
            'product_issues.jsonl',
            'kb_pages.jsonl',
            'README (2).md',
            'TravelWits_Capstone_Scope_Document_v0.7_Client_Review.pdf',
        ],
        'counts':{
            'intercom':len(conv),
            'jira_product_issues':len(issues),
            'confluence':len(kb),
            'jira_matched_to_intercom':matchn,
        },
        'scope_note':'Provided Jira data is Product Issue scoped; Feature Request and Customization Request records were not supplied.',
    }
    (OUT/'analysis_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print(json.dumps(manifest,indent=2))
