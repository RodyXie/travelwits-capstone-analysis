"""Original November full-corpus automated screening and top-five retrieval.

Source: outputs/kb_full_corpus_20261122/analyze.py. The original one-ticket
scene override is externalized; the original weights and regexes are retained.
Classification and rubric signals are not manually confirmed coverage.
"""
import json, re, csv, math, hashlib, collections, datetime
from pathlib import Path
import numpy as np

def run(dataset: Path, output: Path, scene_overrides: dict | None = None) -> None:
    """Screen all source records and export traceable candidate/evidence tables."""
    ROOT = dataset.resolve()
    OUT = output.resolve()
    D = OUT / 'data'
    D.mkdir(parents=True, exist_ok=True)
    scene_overrides = scene_overrides or {}

    def read(n):
        return [json.loads(l) for l in (ROOT / n).open()]
    C, J, K = (read('conversations.jsonl'), read('product_issues.jsonl'), read('kb_pages.jsonl'))

    def save(n, rows):
        if not rows:
            return
        with (D / n).open('w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)

    def js(n, x):
        (D / n).write_text(json.dumps(x, ensure_ascii=False, indent=2))

    def norm(t):
        return re.sub('\\s+', ' ', str(t or '')).strip()

    def snip(t, n=240):
        t = norm(t)
        t = re.sub(
            '(?i)((?:password|passcode)(?:\\s+(?:as requested|to|is|should be|being shown|:|=))*\\s*[=:]?\\s*)[\\"“][^\\"”]+[\\"”]',
            '\\1[REDACTED]',
            t,
        )
        return t[:n]
    SPECS = [
        (
            'H01',
            'Hotel search',
            'Missing hotels and availability',
            'hotel|propert',
            'not (?:show|appear|available|return|found)|missing|availability|unavailable|no results|cannot find|can.t find|not load|don.t find',
        ),
        (
            'H02',
            'Hotel search',
            'Preferred rates and rate code visibility',
            'hotel|rate code|virtuoso|prive|preferred rate|consortia',
            'rate code|virtuoso|priv[eé]|preferred rate|consortia|member rate',
        ),
        (
            'H03',
            'Hotel search',
            'Hotel filters sorting and search geography',
            'hotel|propert|radius',
            'filter|sort|radius|location|autocomplete|city|cities|region|distance|search bar',
        ),
        (
            'H04',
            'Hotel content',
            'Room descriptions benefits and policy accuracy',
            'hotel|room|propert|amenit|perks|deposit',
            'description|title|amenit|perks|benefit|policy|deposit|shuttle|rollaway|breakfast|room type',
        ),
        (
            'H05',
            'Hotel content',
            'Hotel images names and property mapping',
            'hotel|propert|resort',
            'image|photo|name|mapping|duplicate hotel|hotel id|primary image',
        ),
        (
            'H06',
            'Hotel booking',
            'Hotel booking failures and validation',
            'hotel|room|propert',
            'fail|error|unable|cannot|can.t|invalid|not confirmed|code: ?3|code 3',
        ),
        ('H07', 'Hotel booking', 'IATA validation and agency identifiers', 'iata|arc number', 'iata|arc number'),
        (
            'H08',
            'Hotel servicing',
            'Hotel modifications extensions and room changes',
            'hotel|room|night',
            'modif|chang|extend|extension|add.*night',
        ),
        (
            'H09',
            'Hotel servicing',
            'Hotel cancellation and supplier notification',
            'hotel|room|propert',
            'cancel|refund|void',
        ),
        (
            'H10',
            'Hotel servicing',
            'Booking confirmation status and supplier receipt',
            'hotel|propert|reservation',
            'confirmation number|not receiv|cannot locate|can.t (?:find|locate)|pending|status|not find.*booking|not confirmed|duplicate.*book',
        ),
        (
            'H11',
            'Hotel booking',
            'Multiple rooms guests and hotel segments',
            'hotel|room',
            'multiple|multi.hotel|two rooms|2 rooms|guest count|occupan|different dates',
        ),
        (
            'A01',
            'Air search',
            'Flight availability airlines and search horizon',
            'flight|airfare|air search|airline|multi.city',
            'search|availab|result|not show|not return|336|direct sell',
        ),
        (
            'A02',
            'Air search',
            'Fare brands cabin seat and itinerary selection',
            'flight|airline|cabin|seat|fare',
            'brand|cabin|seat|non.?stop|connect|multi.city|downgrade',
        ),
        (
            'A03',
            'Air pricing',
            'Fare price currency and rule discrepancies',
            'flight|airfare|fare|airline',
            'pric|currency|refundab|changeab|fare rule|fare summary',
        ),
        (
            'A04',
            'Air booking',
            'Flight checkout and passenger validation',
            'flight|air booking|airline|air reservation',
            'fail|error|validation|unable|cannot|can.t|booking|checkout',
        ),
        (
            'A05',
            'Air ticketing',
            'Ticketing stored fares deadlines and automatic cancellation',
            'ticket|flight|air booking|pnr|taw|pq',
            'ticket|stored fare|\x08pq\x08|\x08taw\x08|time.?limit|deadline|auto.?cancel|halt.?on.?status',
        ),
        (
            'A06',
            'Air servicing',
            'Flight cancellation void and refund',
            'flight|airline|air booking|ticket',
            'cancel|void|refund',
        ),
        ('A07', 'Air booking', 'NDC eligibility payment and booking flow', '\x08ndc\x08', '\x08ndc\x08'),
        (
            'A08',
            'Air booking',
            'Passenger age names documents and loyalty',
            'flight|airline|passenger|traveler|traveller|passport',
            'child|infant|\\bage\\b|\\bname\\b|passport|dob|birth|nationality|foid|ktn|loyalty|frequent',
        ),
        (
            'P01',
            'Payments',
            'Saving retrieving and viewing payment methods',
            'card|payment method',
            'sav|stor|retriev|view|populat|profile|ccview|returning',
        ),
        (
            'P02',
            'Payments',
            'Payment authorization charges deposits and refunds',
            'payment|card|charge|deposit|refund',
            'authoriz|charg|deposit|refund|declin|fail|cvv|billing address|split',
        ),
        (
            'P03',
            'Payments',
            'Service planning and agency fees',
            'service fee|planning fee|agency fee|stripe',
            'service fee|planning fee|agency fee|stripe',
        ),
        (
            'C01',
            'Identity and access',
            'User creation login passwords and permissions',
            'user|login|log in|password|sign.?up|access|account|token|permission|terminat|mfa',
            'user|login|log in|password|sign.?up|access|account|token|permission|terminat|mfa',
        ),
        (
            'C02',
            'Profiles and integration',
            'Client profiles CRM synchronization and data quality',
            'profile|tripsuite|crm|client data|traveler|traveller|passenger',
            'profil|sync|mapping|name|dob|birth|passport|data|look.?up',
        ),
        (
            'C03',
            'Configuration',
            'PCC Sabre credentials and agency mapping',
            '\x08pcc\x08|sabre.*(?:credential|auth|account)|sabrewsuser',
            '\x08pcc\x08|credential|auth|sabrewsuser|mapping',
        ),
        (
            'C04',
            'Configuration',
            'PNR remarks advisor identifiers and queues',
            '\x08pnr\x08|queue|remark|advisor id|agent sine|\x08oa\x08|\x08sa\x08|\x08lan\x08',
            'queue|remark|advisor id|agent sine|\x08oa\x08|\x08sa\x08|\x08lan\x08|ticketing line',
        ),
        (
            'C05',
            'Configuration',
            'Configuration changes propagation and transport settings',
            'config|setting|self.service|baserow|retool|strapi',
            'config|setting|propagat|reflect|transport|enable|disable|cache',
        ),
        (
            'C06',
            'Portals',
            'Advisor attribution custom links and portal access',
            'advisor|custom url|portal|\x08cfp\x08',
            'assign|attribut|custom url|redirect|password|advisor.*(?:dropdown|drop.down)|access|bypass',
        ),
        (
            'Q01',
            'Quotes and brochures',
            'Quote creation editing persistence and sharing',
            'quote|brochure|proposal|comparison',
            'creat|edit|sav|disappear|send|shar|compar|modif|search|error|fail|not work',
        ),
        (
            'Q02',
            'Quotes and brochures',
            'Quote pricing booking rules and customer checkout',
            'quote|brochure|proposal',
            'pric|book|checkout|fee|confirm|valid|refresh|show pricing',
        ),
        (
            'E01',
            'Communications',
            'Confirmation copies recipients and delivery',
            'email|confirmation|notification|agent copy|client copy',
            'cop|recip|receiv|sent|send|deliver|miss|automat|duplicat|bcc|cc |checkbox',
        ),
        (
            'E02',
            'Communications',
            'Email sender templates wording and branding',
            'email|confirmation|brochure|quote',
            'sender|from field|postmaster|template|wording|subject|reply.to|logo|format|pdf|page break',
        ),
        (
            'W01',
            'Portal presentation',
            'Site layout logos fonts content and mobile display',
            'site|portal|logo|font|header|footer|homepage|home page|post|mobile|banner',
            'layout|logo|font|header|footer|post|image|mobile|banner|display|content|load|white|blank',
        ),
        (
            'W02',
            'Platform reliability',
            'Application errors sessions performance and search input',
            'application|session|page|site|search bar|dropdown|token|api',
            'error|invalid.request|not load|blank|white|refresh|slow|not respond|not accept|not work|unable|cannot|fail',
        ),
        (
            'R01',
            'Reporting and integrations',
            'Trip lookup exports reporting and back office',
            'trip|csv|export|report|finance|trams|axus|api|integration',
            'look|missing|not show|search|export|csv|report|finance|trams|axus|api|integration',
        ),
        (
            'V01',
            'Other travel products',
            'Rental car search booking rates and policies',
            'car rental|rental car|car booking|car search|car rate|hertz|cdp|teletype',
            'car|hertz|cdp|teletype',
        ),
        (
            'V02',
            'Other travel products',
            'Cruise lines availability and booking',
            'cruise|traveltek|viking|amawaterways',
            'cruise|traveltek|viking|amawaterways',
        ),
        (
            'V03',
            'Other travel products',
            'Insurance custom inventory and unsupported products',
            'insurance|custom inventory|voucher',
            'insurance|custom inventory|voucher',
        ),
        (
            'G01',
            'Product guidance',
            'General product usage and capabilities',
            'how (?:can|do|to)|is it possible|can (?:we|you|i)|feature|function|workflow|instruction',
            'how|possible|feature|function|workflow|instruction',
        ),
        (
            'G02',
            'Security and privacy',
            'Privacy data exposure security and indexing',
            'security|privacy|pii|indexing|other agent|other advisor|fraud|data exposure',
            'security|privacy|pii|indexing|other agent|other advisor|fraud|data exposure',
        ),
    ]
    SC = {a: dict(id=a, domain=b, name=c, anchor=d.replace('\x08', '\\b'), trigger=e.replace('\x08', '\\b')) for a, b, c, d, e in SPECS}
    SC['U00'] = dict(
        id='U00',
        domain='Unclassified',
        name='Product related or unresolved scope requiring review',
        anchor='',
        trigger='',
    )
    STOP = set('the a an and or to of in on at for from with this that is are was were be been it its as by you your we our they their i me my can could would should have has had not no do does did will please thank thanks hi hello team travelwits person agency email url image video handle booking_id number phone secret com www http https internal customer support agent advisor client regarding update issue reported request information let know best regards'.split())

    def tokens(s):
        return [x for x in re.findall('[a-z][a-z0-9_]{2,}', s.lower()) if x not in STOP and (not re.match('(person|agency|email)_\\d+', x))]

    def clean(s):
        s = str(s or '')
        s = re.split(
            '(?im)^\\s*(?:best regards|kind regards|warm regards|regards|sincerely|sent from my|get outlook|create your own email signature|member of|california seller|travel insurance is highly recommended|on .{5,100}wrote:|from:|_{5,}|-{5,})',
            s,
        )[0]
        s = re.sub(
            '(?im)^.*(?:seller of travel|independent affiliate|all rates and availability|passport.*valid for at least|flexible schedule|enquire if you|travel insurance is|luxury travel advisor|founder \\+|[\\[]PHONE[\\]].*EMAIL_).*$',
            '',
            s,
        )
        s = re.sub('(?im)^(?!.*(?:invalid|error|missing|incorrect|fail)).*IATA\\s*[#:]?.*$', '', s)
        s = re.split(
            '(?im)^\\s*(?:kindly,|thanks[,!]?\\s*$|thank you[,!]?\\s*$|recently featured|important: the content)',
            s,
        )[0]
        s = re.split('(?im)^PERSON_\\d+\\s*(?:\\||$)', s)[0]
        return s.strip()

    def extract(x, typ):
        if typ == 'Intercom':
            parts = [dict(
                id=m.get('part_id', ''),
                role=m.get('author_role', ''),
                date=m.get('created_at', ''),
                text=m.get('text') or '',
            ) for m in x.get('messages', []) if m.get('author_role') != 'bot']
            initial = '\n'.join(dict.fromkeys([x.get('subject') or x.get('title') or '', clean(x.get('description'))]))
            customer = '\n'.join(dict.fromkeys((clean(m['text']) for m in parts if m['role'] == 'customer')))
            query = initial + '\n' + customer
        else:
            parts = [dict(id='description', role='reporter', date=x['created_at'], text=x.get('description') or '')] + [dict(
                id='comment_' + str(i + 1),
                role=c.get('author', ''),
                date=c.get('created_at', ''),
                text=c.get('text') or '',
            ) for i, c in enumerate(x.get('comments', []))]
            initial = (x.get('summary') or '') + '\n' + (x.get('description') or '')
            query = initial
        return (initial, query, parts)
    records = []
    partmap = {}
    texts = {}
    evidence = []
    mention_re = re.compile('knowledge\\s*base|confluence|\\bIKB\\b|\\bKB\\b|help\\s*(?:center|centre)|\\barticle\\b', re.I)
    ki = {str(k['page_id']): k for k in K}
    page_id_re = re.compile('(?<!\\d)(?:' + '|'.join(map(re.escape, ki)) + ')(?!\\d)')
    for typ, arr, key in [('Intercom', C, 'conversation_id'), ('Jira', J, 'key')]:
        for line, x in enumerate(arr, 1):
            rid = str(x[key])
            uid = typ + ':' + rid
            initial, query, parts = extract(x, typ)
            whole = '\n'.join((p['text'] for p in parts))
            scores = []
            for sid, s in SC.items():
                if sid == 'U00':
                    continue
                if re.search(s['anchor'], query, re.I) and re.search(s['trigger'], query, re.I):
                    title = x.get('summary') or x.get('subject') or x.get('title') or ''
                    score = 2 + int(bool(re.search(s['anchor'], title, re.I))) + int(bool(re.search(s['trigger'], title, re.I)))
                    scores.append((sid, score))
            if len(scores) > 1:
                scores = [p for p in scores if p[0] != 'G01']
            if not scores:
                fallback = [
                    ('H02', 'preferred|commissionable|rate code|rate error|member rate'),
                    ('C06', 'unknown advisor|custom.*link'),
                    ('C04', 'agent sine|\\bOSI\\b|PNR remark'),
                    ('A08', 'TSA info|FF number|nationality|passenger details|set.*adult'),
                    ('R01', 'list of all bookings|past history'),
                    ('E01', 'fail booking emails|notification|email not passing'),
                    (
                        'W01',
                        'favicon|header|back to.*main site|main page|set.*stars|label.*applied|branding|custom.brand|quality check',
                    ),
                    (
                        'G01',
                        'booking|reservation|hotel|flight|portal|self.service|found a bug|travelwits error|loyalty|site map|go.live|\\bCRM\\b',
                    ),
                ]
                for fs, fp in fallback:
                    if re.search(fp, query, re.I):
                        scores = [(fs, 1)]
                        break
            if typ == 'Jira' and rid in scene_overrides:
                scores = [tuple(pair) for pair in scene_overrides[rid]]
            invoice = bool(re.search('invoice|invoicing|receipt|subscription|billing', initial, re.I))
            bulk_invoice = bool(re.search(
                'CFP Invoice|invoice for (?:the |your )?(?:month|period)|attached.*invoice|please find.*invoice',
                initial,
                re.I,
            ))
            product_error = bool(re.search(
                'not working|not sav|fail|error|incorrect|unable|cannot|can.t|not showing|not reflect|booking|hotel|flight|rate code',
                query,
                re.I,
            ))
            pure_admin = typ == 'Intercom' and (bulk_invoice and (not product_error) or (invoice and (not scores) and (not product_error)))
            if pure_admin:
                scope = 'Administrative screen'
                scores = []
                reason = 'Invoice or billing administration without matched product symptom; automated exclusion requires confirmation'
            elif scores:
                scope = 'Product candidate'
                reason = 'Observable task or symptom vocabulary; automated classification'
            else:
                scope = 'Unresolved scope'
                scores = [('U00', 0)]
                reason = 'Insufficient specific scene evidence; retained for review'
            if typ == 'Jira':
                scope = 'Product candidate'
                if not scores:
                    scores = [('U00', 0)]
            scores.sort(key=lambda z: (-z[1], z[0]))
            sids = [a for a, b in scores]
            record = dict(
                record_uid=uid,
                source=typ,
                source_line=line,
                record_id=rid,
                created_at=x.get('created_at', ''),
                title=x.get('summary') or x.get('subject') or x.get('title') or '',
                original_category=x.get('category') or '',
                scope=scope,
                scope_reason=reason,
                primary_scene=sids[0] if sids else '',
                all_scenes=';'.join(sids),
                scene_count=len(sids),
                split_status='Provisional record scene tags; not independently confirmed atomic issues',
                jira_status=x.get('status') or '',
                intercom_state=x.get('ticket_state') or '',
                attachments_missing=bool(x.get('attachments_dropped') or x.get('has_attachments')),
                explicit_kb_mentions=0,
                matched_page_ids='',
                jira_keys='',
                query_excerpt=snip(query, 550),
            )
            found_ids = set()
            jkeys = set()
            mention_count = 0
            for p in parts:
                t = p['text']
                jkeys.update(re.findall('\\bCRUIS-\\d+\\b', t))
                for m in page_id_re.finditer(t):
                    pid = m.group()
                    found_ids.add(pid)
                    evidence.append(dict(
                        record_uid=uid,
                        part_id=p['id'],
                        role=p['role'],
                        date=p['date'],
                        evidence_type='Exact page identifier',
                        page_id=pid,
                        excerpt=snip(t[max(0, m.start() - 110):m.end() + 220], 400),
                        review='Exact token match; context must establish citation',
                    ))
                for m in mention_re.finditer(t):
                    mention_count += 1
                    ctx = t[max(0, m.start() - 180):min(len(t), m.end() + 320)]
                    if re.search('(?:remove|hide|hidden|disable|move|header|footer|menu|link.*(?:top|page))', ctx, re.I) and re.search('knowledge\\s*base', m.group(), re.I):
                        kind = 'Navigation or interface mention'
                    elif re.search(
                        '(?:creat|writ|add|updat|edit|adjust|document|include).{0,90}(?:IKB|\\bKB\\b|article|knowledge base)|(?:IKB|\\bKB\\b|article).{0,55}(?:creat|updat|complet|add)',
                        ctx,
                        re.I,
                    ):
                        kind = 'Documentation maintenance'
                    elif re.search(
                        '(?:follow|review|read|check|look|refer|see|found|outlin|explain|shared|attached|provid|guide|step|troubleshoot)',
                        ctx,
                        re.I,
                    ):
                        kind = 'Guidance use or sharing signal'
                    else:
                        kind = 'Unspecified knowledge mention'
                    evidence.append(dict(
                        record_uid=uid,
                        part_id=p['id'],
                        role=p['role'],
                        date=p['date'],
                        evidence_type=kind,
                        page_id='',
                        excerpt=snip(ctx, 500),
                        review='Context signal; page identity and outcome not assumed',
                    ))
            record['explicit_kb_mentions'] = mention_count
            record['matched_page_ids'] = ';'.join(sorted(found_ids))
            record['jira_keys'] = ';'.join(sorted(jkeys))
            records.append(record)
            partmap[uid] = parts
            texts[uid] = dict(initial=initial, query=query, whole=whole)
    print('Source record screening completed', len(records), flush=True)

    def title_norm(s):
        return re.sub('[^a-z0-9]+', ' ', s.lower()).strip()
    for r in records:
        t = title_norm(texts[r['record_uid']]['whole'])
        pids = set(r['matched_page_ids'].split(';')) - {''}
        for k in K:
            title = title_norm(k['title'])
            if len(title) > 32 and len(title.split()) >= 5 and (title in t):
                pids.add(k['page_id'])
                evidence.append(dict(
                    record_uid=r['record_uid'],
                    part_id='record',
                    role='',
                    date='',
                    evidence_type='Exact article title',
                    page_id=k['page_id'],
                    excerpt=k['title'],
                    review='Title identity only; use and impact require contextual review',
                ))
        r['matched_page_ids'] = ';'.join(sorted(pids))
    cids = {r['record_id'] for r in records if r['source'] == 'Intercom'}
    jids = {x['key'] for x in J}
    links = []
    for j in J:
        cid = str(j.get('intercom_conversation_id') or '')
        if cid:
            links.append(dict(
                jira_id=j['key'],
                intercom_id=cid,
                method='Jira structured conversation ID',
                in_export=cid in cids,
            ))
    for c in C:
        jk = (c.get('escalation') or {}).get('jira_issue_key')
        if jk and jk in jids:
            links.append(dict(
                jira_id=jk,
                intercom_id=c['conversation_id'],
                method='Intercom structured Jira key',
                in_export=True,
            ))
    parent = {r['record_uid']: r['record_uid'] for r in records}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        a, b = (find(a), find(b))
        if a != b:
            parent[b] = a
    for l in links:
        if l['in_export']:
            union('Jira:' + l['jira_id'], 'Intercom:' + str(l['intercom_id']))
    for r in records:
        r['linked_record_group'] = find(r['record_uid'])
    print('Reference extraction completed', len(evidence), flush=True)
    kb_docs = [k['title'] + ' ' + k['title'] + ' ' + (k.get('text') or '') for k in K]
    df = collections.Counter()
    for doc in kb_docs:
        df.update(set(tokens(doc)))
    vocab = {w: i for i, (w, n) in enumerate(sorted(df.items()))}
    idf = np.array([math.log((len(K) + 1) / (df[w] + 1)) + 1 for w in vocab], dtype=np.float32)

    def vec(s):
        a = np.zeros(len(vocab), np.float32)
        for w, n in collections.Counter(tokens(s)).items():
            if w in vocab:
                a[vocab[w]] = (1 + math.log(n)) * idf[vocab[w]]
        no = np.linalg.norm(a)
        return a / no if no else a
    M = np.vstack([vec(x) for x in kb_docs])
    MT = M.T
    RUBRIC = [
        (
            'recognition',
            'Scope and symptom recognition',
            'when |if |issue|error|scenario|applies|symptom|not supported|only |purpose',
        ),
        (
            'collection',
            'Required information and evidence',
            'screenshot|record locator|pnr|log[s ]|collect|provide|request.*(?:id|detail)|agency.?id|hotel.?id|error message',
        ),
        (
            'diagnosis',
            'Diagnostic branches',
            'if .{0,160}(?:then|check|verify|otherwise|use|contact)|otherwise|root cause|diagnos|troubleshoot|first check',
        ),
        (
            'operation',
            'Executable steps',
            '\\b[1-9][.)] |step |navigate|go to |click |select |set |update |enable|disable|configure',
        ),
        (
            'permissions',
            'Permissions and prerequisites',
            'permission|access|authorized|authorised|admin|role|prerequisite|before you|requires? .*account',
        ),
        (
            'workaround',
            'Workarounds and limitations',
            'workaround|temporary|temporarily|alternative|limitation|not supported|cannot|can.t|only supports|instead',
        ),
        (
            'verification',
            'Outcome verification',
            'verify|confirm (?:that|the|it)|test |validate|expected result|ensure|re.?check|successful|successfully',
        ),
        (
            'escalation',
            'Escalation and handoff',
            'escalat|engineering|developer|contact.*support|sabre.*ticket|send.*(?:log|screenshot)|handoff|hand.off',
        ),
        (
            'currency',
            'Version and maintenance cues',
            'updated|last reviewed|version|deprecated|no longer|pending|released|as of|owner|maintain',
        ),
    ]
    page_audit = []
    ps = {}
    for k in K:
        row = dict(
            page_id=k['page_id'],
            space=k['space'],
            title=k['title'],
            last_modified=k['last_modified'],
            text_characters=len(k.get('text') or ''),
            has_attachments=k.get('has_attachments', False),
            attachment_count=k.get('attachment_count', 0),
        )
        ps[k['page_id']] = {}
        for key, label, pat in RUBRIC:
            m = re.search(pat, k.get('text') or '', re.I | re.S)
            quote = snip((k.get('text') or '')[max(0, m.start() - 55):m.end() + 160], 260) if m else ''
            row[key + '_signal'] = int(bool(m))
            row[key + '_excerpt'] = quote
            ps[k['page_id']][key] = bool(m)
        page_audit.append(row)
    retr = []
    rbest = {}
    scene_members = collections.defaultdict(list)
    scene_queries = collections.defaultdict(list)
    for r in records:
        uid = r['record_uid']
        q = clean(texts[uid]['initial'])
        sidlist = r['all_scenes'].split(';') if r['all_scenes'] else []
        for sid in sidlist:
            scene_members[sid].append(r)
            scene_queries[sid].append(q)
        if r['scope'] == 'Administrative screen':
            continue
        scores = M @ vec(q)
        idx = np.argsort(-scores)[:5]
        rbest[uid] = (float(scores[idx[0]]), K[int(idx[0])]['page_id'])
        for rank, i in enumerate(idx, 1):
            k = K[int(i)]
            overlap = sorted(set(tokens(q)) & set(tokens(k['title'])))
            retr.append(dict(
                record_uid=uid,
                rank=rank,
                page_id=k['page_id'],
                title=k['title'],
                cosine=round(float(scores[i]), 4),
                shared_title_terms=';'.join(overlap),
                association='Analyst retrieval candidate only',
                review_status='Not manually validated as record specific coverage',
            ))
    print('Record retrieval completed', len(retr), flush=True)
    scene_retr = []
    scene_rows = []
    scene_packet = []
    for sid, s in SC.items():
        members = scene_members[sid]
        if not members:
            continue
        counts = collections.Counter()
        for r in members:
            counts.update(set(tokens(texts[r['record_uid']]['initial'])))
        common = [w for w, n in counts.most_common(22)]
        symptom = s['name'] + ' ' + s['domain']
        tech = ' '.join((w for w, n in counts.most_common(60) if any((c.isupper() for c in w)) or len(w) > 10 or w in {
            'pnr',
            'pcc',
            'iata',
            'ndc',
            'taw',
            'sabre',
            'queue',
            'tripsuite',
            'baserow',
            'retool',
            'strapi',
            'dk',
            'cvv',
        }))
        qs = [
            ('Symptom and task query', symptom),
            ('Observed source vocabulary', ' '.join(common)),
            ('Technical vocabulary', tech or symptom),
        ]
        merged = {}
        for stage, q in qs:
            scores = M @ vec(q)
            for rank, i in enumerate(np.argsort(-scores)[:5], 1):
                k = K[int(i)]
                score = float(scores[i])
                scene_retr.append(dict(
                    scene_id=sid,
                    stage=stage,
                    query=q,
                    rank=rank,
                    page_id=k['page_id'],
                    title=k['title'],
                    cosine=round(score, 4),
                    status='Candidate; no search log or live ranking available',
                ))
        combined = 0.7 * (M @ vec(qs[0][1])) + 0.25 * (M @ vec(qs[1][1])) + 0.05 * (M @ vec(qs[2][1]))
        top = [K[int(i)]['page_id'] for i in np.argsort(-combined)[:5]]
        scene_rows.append(dict(
            scene_id=sid,
            domain=s['domain'],
            scenario=s['name'],
            record_scene_tags=len(members),
            intercom_records=sum((r['source'] == 'Intercom' for r in members)),
            jira_records=sum((r['source'] == 'Jira' for r in members)),
            unique_linked_record_groups=len({r['linked_record_group'] for r in members}),
            explicit_kb_mention_records=sum((bool(r['explicit_kb_mentions']) for r in members)),
            identifiable_page_records=sum((bool(r['matched_page_ids']) for r in members)),
            top_candidate_ids=';'.join(top),
            common_terms=';'.join(common),
            classification_status='Provisional rule based scene taxonomy',
        ))
        scene_packet.append({
            'scene_id': sid,
            'scenario': s['name'],
            'records': len(members),
            'jira_titles': [r['record_id'] + ' ' + r['title'] for r in members if r['source'] == 'Jira'],
            'intercom_titles': [r['record_id'] + ' ' + snip(r['title'], 130) for r in members if r['source'] == 'Intercom'][:12],
            'candidates': [{'page_id': pid, 'title': ki[pid]['title'], 'text': ki[pid]['text']} for pid in top[:3]],
        })
    kb_jira = []
    for k in K:
        for jk in sorted(set(re.findall('\\bCRUIS-\\d+\\b', k.get('text') or ''))):
            kb_jira.append(dict(
                page_id=k['page_id'],
                jira_id=jk,
                in_product_export=jk in jids,
                relationship='Article refers to Jira; authorship cause and historic availability unproven',
            ))
    manifest = {
        'run_date': '2026-11-22',
        'inputs': [dict(file=n, rows=len(a), sha256=hashlib.sha256((ROOT / n).read_bytes()).hexdigest()) for n, a in [('conversations.jsonl', C), ('product_issues.jsonl', J), ('kb_pages.jsonl', K)]],
        'counts': {
            'intercom': len(C),
            'jira': len(J),
            'kb': len(K),
            'kb_spaces': dict(collections.Counter((k['space'] for k in K))),
            'scope': dict(collections.Counter((r['scope'] for r in records))),
            'scenes': len(scene_rows),
            'record_scene_tags': sum((r['scene_count'] for r in records)),
            'kb_mention_records': sum((bool(r['explicit_kb_mentions']) for r in records)),
            'identifiable_page_records': sum((bool(r['matched_page_ids']) for r in records)),
            'structured_linked_pairs': len({(l['jira_id'], l['intercom_id']) for l in links if l['in_export']}),
            'kb_jira_reference_pairs': len(kb_jira),
        },
        'limitations': [
            'Automated full-corpus screen, not a claim of manual review of every transcript.',
            'Scene assignments are provisional record-scene tags, not confirmed atomic issues.',
            'Retrieval candidates and rubric signals are not validated coverage or causal effectiveness.',
            'Redacted URLs prevent identification of many cited pages.',
            'No historic page versions, live search logs, permission audit or article usage telemetry.',
            'Raw status and generic success language do not establish problem resolution.',
        ],
        'reproduction': 'Run the corpus command with numpy and the original private scene overrides; no network required.',
    }
    save(
        'classification_taxonomy.csv',
        [dict(
            scene_id=sid,
            domain=sc['domain'],
            scenario=sc['name'],
            anchor_regex=sc['anchor'],
            trigger_regex=sc['trigger'],
            reason='Business step locates knowledge ownership; symptom and task determine the required diagnostic route',
        ) for sid, sc in SC.items()],
    )
    save('record_inventory.csv', records)
    save('kb_reference_evidence.csv', evidence)
    save('structured_record_links.csv', links)
    save('record_kb_candidates.csv', retr)
    save('scene_kb_retrieval.csv', scene_retr)
    save('scene_inventory.csv', scene_rows)
    save('kb_page_rubric_signals.csv', page_audit)
    save('kb_jira_references.csv', kb_jira)
    js('manifest.json', manifest)
    js('scene_review_packets.json', scene_packet)
    print(json.dumps(manifest['counts'], indent=2))
    print('SCENES')
    for s in scene_rows:
        print(s['scene_id'], s['record_scene_tags'], s['scenario'], s['top_candidate_ids'])
