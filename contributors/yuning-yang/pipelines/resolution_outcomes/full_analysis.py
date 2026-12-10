"""Complete export-based assessment. No network calls or source mutations."""
import json,re,collections,hashlib,os
from pathlib import Path
from datetime import datetime
PROJECT = Path(__file__).resolve().parents[2]
ROOT = Path(os.environ.get('TRAVELWITS_DATA_DIR', PROJECT / 'data'))
OUT = Path(os.environ.get('TRAVELWITS_OUTPUT_DIR', PROJECT / 'outputs')) / 'resolution_outcomes'
OUT.mkdir(parents=True, exist_ok=True)
def load(n):return [json.loads(x) for x in (ROOT/n).open(encoding='utf-8') if x.strip()]
JS=load('product_issues.jsonl');CS=load('conversations.jsonl');KS=load('kb_pages.jsonl')
CM={c['conversation_id']:(i,c) for i,c in enumerate(CS,1)}
codes={1:'Verified fix / correction',2:'Verified workaround',3:'Explanation / limitation',4:'Explicitly unresolved',5:'Insufficient evidence'}
# Adjudication uses the exported handling and verification evidence, not Jira Done.
VF={14,26,37,39,41,50,51,55,68,70,75,82,86,88,90,101,106,131,140,149,152,158,168,176,180,181,192,208,212,223,224,226,227,230,235,236,241,242,244,255}
VW={85,99,165,187,190,191,206,252}
EX={1,7,10,15,18,22,23,28,33,45,47,57,58,64,65,69,72,74,76,77,79,83,84,87,89,92,95,97,98,104,110,118,120,125,127,128,129,130,134,150,151,153,155,156,161,162,163,164,169,172,174,175,182,189,200,205,211,214,218,222,237,239,245,248,257,258,264,269,270,271,276}
UN={32,42,44,59,67,71,93,96,105,111,115,117,119,135,139,143,146,154,159,166,171,185,186,188,195,198,199,201,216,219,221,225,233,234,240,243,246,251,253,254,262,267,272,273}
assert not(VF&VW or VF&EX or VF&UN or VW&EX or VW&UN or EX&UN)
AIR={2,11,14,24,25,28,32,42,44,55,56,63,71,75,78,80,94,99,104,106,120,127,129,135,136,139,140,143,144,151,155,160,161,166,168,170,171,179,182,183,185,188,192,195,196,197,199,213,215,216,217,222,223,225,234,236,238,239,240,243,244,249,251,253,258,261,263,264,266,267,268,271}
HOTEL={1,8,9,10,12,15,19,22,23,27,33,36,37,38,40,43,46,57,58,59,60,67,68,73,74,76,81,85,87,91,93,95,97,100,103,105,110,111,112,113,119,122,123,130,142,146,148,149,153,162,163,169,173,175,176,178,186,191,207,228,232,260,270,272,276}
assert not(AIR&HOTEL)
BOOK={4,5,6,7,16,20,21,29,30,34,35,39,48,49,50,51,52,53,54,61,62,64,65,66,69,72,84,88,92,96,98,102,107,109,114,115,118,121,124,132,134,137,138,141,145,152,157,158,164,165,167,172,174,177,181,184,187,189,193,194,198,202,203,204,205,208,209,210,211,212,214,218,219,220,221,224,226,227,229,230,233,235,237,241,242,245,247,248,250,252,255,256,257,259,262,265,269,274,275}
# Cross-workflow administrative/UI cases remain Other; classifications are workflow-based.
AIR-={42,94,139,225}
AIR.add(177)
HOTEL-={130,142,153,175}
HOTEL|={42,139,224,225,141,265}
BOOK|={94,130,142,153,175}
BOOK.discard(114)
BOOK-=AIR|HOTEL
nonrestore={7,17,20,24,45,48,65,79,83,84,87,98,108,110,118,125,126,127,128,129,134,136,137,147,150,151,154,156,174,193,200,202,205,211,214,218,228,243,249,251,254,257,258,264,269,270,271,276}
def tidy(t,n=700):
 t=re.sub(r'(?i)(password|passcode|access code|token|secret)\s*[:=]\s*\S+',r'\1: [REDACTED]',t)
 t=re.sub(r'(?i)\b(password|passcode|access code|token|secret)\s+(?:(?:is|of)\s+)?[A-Za-z0-9_-]{6,}\b',r'\1 [REDACTED]',t)
 t=re.sub(r'\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b','[EMAIL]',t,flags=re.I)
 return re.sub(r'\s+',' ',t).strip()[:n]
def sentences(t):return [tidy(s,1800) for s in re.split(r'\n+|(?<=[.!?])\s+',t) if s.strip()]
def ev(items,pattern,prefix):
 found=[]
 for i,m in enumerate(items,1):
  for s in sentences(m.get('text','')):
   z=re.search(pattern,s,re.I)
   if z:
    if re.search(r'\b(?:password|passcode|token|secret)\b',s,re.I):continue
    found.append((i,m.get('created_at',''),tidy(s[max(0,z.start()-150):z.end()+450],650)))
 return found
FIXPAT=r'\b(?:fixed|released|deployed|merged|updated|changed|enabled|disabled|removed|corrected|refunded)\b'
TESTPAT=r'\b(?:tested|retested|re-tested|works? (?:fine|correctly|as expected|good)|working (?:fine|correctly|perfectly|now|as expected)|able to (?:book|cancel|ticket)|booking (?:went through|was successfully)|confirmed.{0,80}(?:resolved|working|fixed)|now.{0,30}(?:correct|display|return)|successfully completed)\b'
PENDPAT=r'\b(?:not fixed|not resolved|still.{0,35}(?:issue|error|fail|not working)|not supported|need to (?:implement|fix|make|investigate)|waiting (?:for|on)|in review|next sprint|no.{0,12}solution|blocked|stalled)\b'
EXPPAT=r'\b(?:by design|working as (?:designed|configured|intended)|expected behavior|not a (?:bug|TravelWits)|no.{0,20}(?:bug|platform issue)|limitation|not supported|supplier|hotel.{0,30}(?:side|policy)|Sabre.{0,30}(?:return|side)|because|root cause)\b'
def basecode(n):return 1 if n in VF else 2 if n in VW else 3 if n in EX else 4 if n in UN else 5
def module(n):return 'Air' if n in AIR else 'Hotel' if n in HOTEL else 'Booking management' if n in BOOK else 'Other / administration'
def get_sources(j,c):
 return [('C',j.get('comments',[])),('M',c.get('messages',[]) if c else [])]
split={
 16:[('Duplicate segment cancellation',2,1,'M7 confirms deletion of the duplicate; this remedies the incident, not the underlying retry defect.'),('Permanent duplicate-prevention validation',5,1,'C1 reports an earlier backend release; a prevention retest is not recorded.')],
 24:[('NDC quote booking failure',5,1,'A booking error is reported; closure does not establish successful retest.'),('NDC immediate ticketing despite disabled option',5,1,'The thread questions ticketing behavior; no verified corrective result is recorded.'),('NDC label absent on quote',4,0,'A separate future-sprint display ticket is referenced.'),('Default service fee on self-booking',5,0,'Reported alongside other NDC issues; no separately verified result is recorded.')],
 43:[('Booking-page rate unavailable',4,1,'C7 moves the defect to a new development ticket.'),('Default proposal price refresh',5,0,'C6 says completed; no execution or retest evidence establishes the new default.'),('Periodic automatic refresh of all rates',3,0,'C5 explains supplier-call costs; C6 removes this request from the current ticket scope.')],
 82:[('Posts hidden from customer home page',1,1,'C9 toggles the home-page flag and refreshes cache; C10 confirms the fix.'),('Placeholder hotel links in posts',3,0,'C10 explains that the repeated links were intentional test content.')],
 88:[('PNR created under incorrect branch PCC',1,1,'C21 records successful bookings under the correct PCC.'),('Canadian back-office invoice synchronization',5,1,'The customer reports a failed invoice push; correct PCC test alone does not verify the downstream invoice.')],
 98:[('Hertz booking eligibility dispute',3,0,'C7 records supplier helpdesk resolution and clarifies the CDP requirement.'),('Pre-commit display of supplier warnings',4,0,'C5-C6 propose implementation; no verified delivery is recorded.')],
 126:[('Termina font setup',5,0,'C3 tests one field, C4 says the headline is still wrong, and later implementation has no final scoped retest.'),('Follow-on header and navigation layout',4,0,'The latest comment requests additional alignment and layout changes.')],
 140:[('DOB lost during document processing',5,1,'The code change addresses an additional bug; the exported test result does not verify all original DOB-sync paths.'),('Visa expiration validation',5,0,'C3 records implementation and validation logic, without a separate successful user-path verification.')],
 147:[('AMAWaterways metadata auto-population',5,0,'The original API auto-population request has no verified completion.'),('Viking added to cruise dropdown',1,0,'C4 records the configuration change and confirms correct display.')],
 160:[('Public branded fares and itinerary count',1,1,'C7 records configuration changes and returned results; C8 confirms the first blocker fixed.'),('Negotiated fares across passenger types',4,1,'C8-C10 separate the remaining search-capability question; no verified delivery is recorded.')],
 193:[('Public access and search indexing',5,1,'C1 suspects an authenticated session; the export does not verify a public-access test.'),('Terms for automated price scraping',4,0,'C1 says policy text needs updating.'),('Other security and policy questions',5,0,'The bundled review does not establish a separately verified final result for all remaining questions.')],
 203:[('Car Book button does not respond',5,1,'A release is reported; successful booking after the fix is not confirmed.'),('Request to honor original car price',3,0,'Engineering explains the pricing constraint separately from the button fix.')],
 205:[('Brochure sender identity',3,0,'C2 identifies the reported sender behavior as intended and documented.'),('Incidental sender-selection ternary bug',5,1,'The final comment says fixed, without a successful retest in the export.')],
 210:[('Cancellation / no-show discrepancy',4,1,'Engineering identifies an issue and continuing work; the technical prevention result is not verified.'),('Financial credit received',1,0,'Intercom M20 acknowledges receipt of a deposit or credit. The record does not reconcile it against the full penalty amount; this is a financial remedy, not a product fix.')],
 215:[('Conditions controlling Add Flight visibility',3,0,'Engineering explains itinerary and passenger-detail constraints.'),('Misleading configuration and explanatory modal',5,1,'The unused setting was removed and the modal change merged, without an exported post-change test.')],
 228:[('Cancellation-policy discrepancy',3,0,'The supplier-policy dispute is distinguished from a platform correction.'),('Refund of policy-related charge',1,0,'The final Jira comment explicitly records that the customer was refunded; confirmation is internal, not a customer message.')],
 237:[('Rate requires a membership number',3,0,'C9 explains the rate-specific condition.'),('Misleading loyalty error wording',5,1,'C9 records revised wording, but no scoped post-change test is recorded.')],
 249:[('Airport code transition from PBI to DJT',3,0,'The client confirms the source-system code transition.'),('Autocomplete / reference-data update',4,1,'The latest message still references remaining update work.')],
 252:[('Hotel change fails on stale segment ID',2,1,'C1 records that the same change succeeded after retry, while the underlying fix remains in review.'),('Actionable error and synchronization fix',4,1,'A PR and separate related ticket are open; final verification is not recorded.')],
 260:[('Currency filter location',3,0,'C1 verifies that the filter appears in the configured search-results location.'),('Property Currency default initialization',1,1,'C3 implements the fix, C5 deploys it, C6 confirms it works.')],
 267:[('Ticket-name concatenation',4,1,'The PR covers scope item 1 and is still awaiting review.'),('Separate passport-name fields',4,0,'The scoped PR explicitly leaves SFPD and DOCS unchanged; delivery of separate names is not established.')],
 272:[('Hotel checkout availability failure',3,0,'The logs identify a supplier minimum-stay rejection, not an availability-sync delay.'),('Expose the supplier rejection reason',4,1,'The last comments agree to changes, with no completed validation.')],
 273:[('Common AI prompts return no results',4,1,'The requested capability is still under investigation.'),('Dynamic GPT branding in responses',4,1,'The latest comment distinguishes this source from the earlier static branding cleanup.')],
 275:[('HK to UC booking-state explanation',3,0,'C1 establishes the supplier status change and explains the platform display.'),('Post-booking status-change notification',4,0,'C3-C6 describe future development rather than a delivered alert.'),('Recovery of the three room reservations',5,1,'A hotel-side fix is reported internally; successful room recovery or rebooking is not verified by the customer.')],
}
manual_notes={3:'Search and customer confirmation show recovery, but the record explicitly says no changes were needed; a permanent correction is not established.',8:'Customer success is reported; the exported corrective mechanism is not explicit enough to verify a permanent fix.',85:'The customer explicitly calls the raw-description alternative a fix for now; the permanent enhancement was not merged.',165:'The customer booked after retrying a few hours later; no permanent correction is established.',187:'The advisor completed the booking on the customer behalf; the client-link defect is still reported. This is verified alternate handling.',190:'The customer was reported to recover after logging out and using another browser; root-cause correction remains unverified.',191:'The customer booked another hotel; this is an executed alternative, not correction of the original room-content issue.',226:'A hard-coded CVV test succeeded and the change merged. Real-rate production validation is unknown.',230:'Jira C8 relays customer confirmation; the local thread does not independently contain that final confirmation.',235:'The final engineering comment confirms the corrected saved-card behavior after release; customer-side confirmation is not established.',241:'Supplier restoration was checked by Support and confirmed by the customer; this is not a TravelWits code fix.',242:'The customer sees cancellation on their side after supplier recovery, but requests reassurance.'}
evidence=[];sub=[];jira=[]
JCON=collections.defaultdict(list)
for n,j in enumerate(JS,1):
 pair=CM.get(j.get('intercom_conversation_id'));c=pair[1] if pair else None
 if c:JCON[c['conversation_id']].append((n,j))
 status=j['status'];excluded='Duplicate source record' if status=='Duplicate' else 'Internal operational task' if n in {154,201} else ''
 cat=basecode(n);mod=module(n)
 chunks=[]
 for prefix,items in get_sources(j,c):
  for tag,pat in [('Correction',FIXPAT),('Verification',TESTPAT),('Pending',PENDPAT),('Explanation',EXPPAT)]:
   # All matches are retained as an audit aid; classification also uses chronology and manual adjudication.
   matches=ev(items,pat,prefix)
   for k,time,quote in matches:
    item={'Jira':j['key'],'Evidence type':tag,'Source':('product_issues.jsonl' if prefix=='C' else 'conversations.jsonl'),'Line':n if prefix=='C' else pair[0],'Position':prefix+str(k),'Time UTC':time,'Role':items[k-1].get('author_role',items[k-1].get('author','')),'Excerpt':quote}
    evidence.append(item)
    if tag in ['Verification','Pending']:chunks.append(prefix+str(k)+': '+quote)
 default_reason={1:'A corrective action and successful test or observed result are recorded; evidence strength is qualified in the audit trail.',2:'An alternative action was successfully executed; permanent correction of the original mechanism is not established.',3:'The record explains existing behavior, a constraint or an external source. Explanation is not proof that a downstream booking or refund completed.',4:'The exported record explicitly documents a remaining defect, blocked dependency or undelivered change; system closure does not override it.',5:'The exported record does not establish a final result against the focal goal. A release, merge, thanks or closure alone is insufficient.'}[cat]
 parts=split.get(n,[(j['summary'],cat,int(n not in nonrestore),manual_notes.get(n,default_reason))])
 for k,(focus,code,restore,reason) in enumerate(parts,1):
  sub.append({'Subproblem ID':j['key']+'-S'+str(k),'Jira':j['key'],'Jira source line':n,'Module':mod,'Focal subproblem':focus,'Outcome':codes[code],'Restoration eligible':restore,'Verified correction':int(code==1),'Verified workaround':int(code==2),'Assessment rationale':reason,'Conversation ID':j.get('intercom_conversation_id') or '', 'Conversation source line':pair[0] if pair else None,'Conversation state':c['state'] if c else 'Not linked','Included':int(not excluded),'Exclusion reason':excluded,'Original Jira status':status,'Source issue type':j['issue_type'],'Evidence references':' || '.join(chunks[-4:]) or ('Jira description and '+str(len(j['comments']))+' comments; no qualifying verification signal'),'Assessment method':'Export-based conservative coding; no independent second reviewer'})
 jira.append({'Jira':j['key'],'Source line':n,'Summary':j['summary'],'Module':mod,'Issue type':j['issue_type'],'Status':status,'Priority':j['priority'],'Subproblems':len(parts),'Included':int(not excluded),'Exclusion reason':excluded,'Conversation ID':j.get('intercom_conversation_id') or '', 'Join status':'Exact ID join' if c else 'ID absent from local file' if j.get('intercom_conversation_id') else 'No ID','Comments':len(j['comments']),'Source':'product_issues.jsonl'})

def hit(pat,s):return bool(re.search(pat,s,re.I))
# Section IV text coding uses customer-facing messages only and preserves evidence positions.
NOTICE=r'(?:\b(?:we|i|our team|engineering|the team)\b.{0,65}(?:have |has |had |ve |m |d )?(?:updated|enabled|disabled|removed|added|changed|corrected|fixed|resolved|confirmed|found|investigated|completed|applied|released|implemented|restored|cancelled|canceled)|\b(?:issue|problem|feature|change|setting|booking|reservation|configuration|fix|update)\b.{0,55}(?:has been|is now|was|have been).{0,35}(?:resolved|fixed|completed|enabled|updated|released|implemented|restored)|\b(?:the reason|root cause|this (?:happened|happens)|working as (?:designed|intended|configured)|expected behavior)\b)'
SPECIFIC=r'flight|hotel|booking|reservation|rate|search|filter|fare|ticket|pnr|confirm|email|card|payment|currency|profile|user|account|portal|site|logo|brochure|proposal|setting|config|cancel|refund|error|issue|feature|function|fix|passenger|traveler|document|invoice|integration|access|password|commission|supplier|Sabre|TripSuite|Traveltek|font|name'
SUCCESS=r'\b(?:it worked|(?:it|this|everything|all|the .{0,35}) (?:is |are |seems |appears |looks )?(?:now )?(?:working|corrected|resolved|fixed)|(?:i|we|she|he|they) (?:am |are |was |were |is |have |has |can |could )?(?:now )?(?:able to (?:book|cancel|ticket)|receiving the emails again)|got it to go through|successfully (?:booked|completed|cancelled)|deleted the duplicat|details now show|all .{0,30}now populating|it has been fixed|see the deposit|seeing cancelled|no further issues|we are all good with this issue)\b'
FAIL=r'\b(?:still (?:not|can.t|cannot|unable|having|getting|experiencing|listed|showing|seeing|displaying|incorrect|wrong|missing)|not (?:working|resolved|fixed|processed)|same (?:issue|error|problem)|no luck|main issue remains unresolved)\b'
VALIDATE=r'(?:please|kindly|could you|can you).{0,60}(?:try|retry|retest|test|check|verify|review|confirm|have a look|take a look)|let (?:us|me) know (?:if|whether).{0,40}(?:work|issue|correct|error|problem|looks good)|ask.{0,25}(?:test|try|confirm)'
PENDING=r'\b(?:investigat(?:e|ing)|look(?:ing)? into|escalat(?:ed|ing)|wait(?:ing)? (?:for|on)|await(?:ing)?|working (?:on|with)|follow(?:ing)? up|will.{0,50}(?:update|review|check|investigate)|keep you (?:updated|posted)|once (?:we|i).{0,30}(?:hear|receive|get))\b'
ACTION=r'\b(?:investigat\w*|check\w*|review\w*|test\w*|retest\w*|try|retry|provide|send|contact|confirm|rebook|cancel|follow.?up|updat\w*|await\w*|wait\w*|escalat\w*|monitor\w*)\b'
TIME=r'\b(?:today|tomorrow|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|next week|end of (?:the )?(?:day|week)|within \d+ (?:business |working )?(?:hours?|days?)|(?:in|by|on) \d+ (?:business |working )?(?:hours?|days?)|\d{1,2}[:.]\d{2}\s*(?:am|pm)|(?:next|this) (?:Monday|Tuesday|Wednesday|Thursday|Friday))\b'
def validation_request(text):
 for sent in sentences(text):
  if not hit(VALIDATE,sent):continue
  if hit(r'confirm.{0,40}(?:would like|prefer|credentials|password|which|what details)|take a look at this|\[HANDLE\].{0,50}take a look',sent):continue
  if hit(r'anything else|any other|any further assistance',sent) and not hit(r'try|retest|\btest\b|issue persists|working|correctly|looks (?:good|correct)',sent):continue
  return sent
 return ''
conv=[]
manual_comms={'215475206994503':None} # unused placeholder intentionally not a positive override
for line,c in enumerate(CS,1):
 msgs=c.get('messages',[]);joins=JCON.get(c['conversation_id'],[])
 mmods=sorted({module(n) for n,j in joins});mod=mmods[0] if len(mmods)==1 else 'Mixed workflows' if len(mmods)>1 else 'Unlinked support context'
 agents=[(i,m) for i,m in enumerate(msgs,1) if m.get('author_role')=='agent']
 # Known personal-address staff response, exported as customer, grounded in the full thread.
 if any(n==275 for n,j in joins):agents+= [(6,msgs[5])]
 if any(n==124 for n,j in joins):agents+= [(33,msgs[32])]
 if any(n==53 for n,j in joins):agents+= [(18,msgs[17])]
 agents.sort(key=lambda z:z[0])
 ambiguous=len(msgs)>25 or len(joins)>1
 title=' '.join(j['summary'] for n,j in joins).lower()
 topic=re.findall(r'\b(?:logo|search|rate|rates|filter|filters|card|cards|flight|flights|cancell?ation|cancel|invoice|invoic|pnr|booking|bookings|confirmation|email|emails|brochure|proposal|passport|loyalty|commission|currency|airport|airports|name|names|remark|remarks|ticketing|seat|seats)\b',title)
 notice=[]
 for i,m in agents:
  for sent in sentences(m['text']):
   if (hit(NOTICE,sent) or hit(r'has (?:now |already )?been (?:resolved|fixed|corrected)|have (?:now |already )?(?:identified|found|determined)|(?:we|I) identified (?:the )?cause|the cause of the issue|we had (?:deselected|updated)|I have now (?:updated|ungrouped|enabled|changed)|(?:we|I).{0,12}made.{0,30}(?:adjustments|changes)',sent)) and hit(SPECIFIC,sent):
    if hit(r'glad to hear|happy to hear|thank you for confirming|thanks for confirming',sent):continue
    if hit(r'^(?:Thank you|Thanks).{0,80}(?:investigat|review|looked)',sent):continue
    if sent.endswith('?'):continue
    if hit(r'could please provide|please (?:send|provide)|like to request|request that you',sent):continue
    if hit(r'(?:added|create|created).{0,35}(?:case|ticket|Jira)',sent) and not hit(r'fixed|resolved|restored|working|corrected',sent):continue
    if hit(r'as soon as|so (?:it|this) can be resolved|once .{0,45}(?:resolved|fixed|update)|initial review|need.{0,40}examples',sent):continue
    if hit(r'escalat|to investigate|to resolve',sent) and not hit(r'has (?:now )?been (?:fixed|resolved)|have (?:now )?(?:fixed|resolved)|is now (?:fixed|resolved)',sent):continue
    if hit(r'\b(?:will|would|could|should|can)\b.{0,25}(?:fix|resolve|update|confirm|implement)',sent) and not hit(r'have|has|already|is now|was|ve |reviewed.{0,50}confirmed',sent):continue
    if hit(r'\b(?:once|when|if) (?:the |this |your )?(?:issue|fix|problem|change).{0,35}(?:resolved|fixed|released)',sent) and not hit(r'we (?:have|found|confirmed)|has (?:now )?been resolved',sent):continue
    if ambiguous and topic and not any(hit(r'\b'+re.escape(t)+r'\b',m['text']) for t in topic):continue
    if hit(r'password|passcode|access code',sent):sent='Account access settings were updated; credential-bearing text omitted.'
    notice.append((i,m,sent))
 # The latest result message starts the current validation episode. Older failed
 # tests do not become failures of a subsequent corrective attempt.
 ni=notice[-1][0] if notice else None
 # Last definitive recovery message takes precedence over earlier optimistic test responses.
 successes=[];failures=[]
 for i,m in enumerate(msgs,1):
  if m.get('author_role')!='customer' or not ni or i<=ni:continue
  t=m['text']
  if hit(r'please close|close ticket|thanks for confirming|let (?:me|us) know if|our engineering|my engineering|we (?:have|ve) (?:fixed|updated|resolved)',t):continue
  if hit(SUCCESS,t):successes.append((i,m))
  if hit(FAIL,t):failures.append((i,m))
 state='Explicit success' if successes and (not failures or successes[-1][0]>failures[-1][0]) else 'Still experiencing an issue' if failures and (not successes or failures[-1][0]>successes[-1][0]) else 'No explicit confirmation'
 # Long or multi-Jira threads cannot safely map a positive reply without issue-specific adjudication.
 ambiguous=len(msgs)>25 or len(joins)>1
 if ambiguous and state=='Explicit success':state='No explicit confirmation';successes=[]
 final=agents[-1] if agents else None
 finaltext=final[1]['text'] if final else ''
 pending=bool(state!='Explicit success' and (hit(PENDING,finaltext) or hit(VALIDATE,finaltext)))
 action=int(bool(pending and hit(ACTION,finaltext)))
 owner=int(bool(action and hit(r'\b(?:I|we|our (?:team|engineer|support)|engineering|support|Sabre|hotel|supplier|you|your team)\b',finaltext)))
 timeline=0
 for sent in sentences(finaltext):
  if hit(TIME,sent) and hit(r'update|follow.?up|reply|get back|hear back',sent):timeline=1
 if not pending:action=owner=timeline=None
 # The validation request may be a separate sentence in the SAME result message.
 needs=bool(notice and (validation_request(msgs[ni-1]['text']) or state in ['Explicit success','Still experiencing an issue']))
 # Exact, scoped corrections for the previously traced examples.
 jk={j['key'] for n,j in joins}
 overrides={
 'CRUIS-2422':(6,'Explicit success',7), 'CRUIS-2455':(6,'Explicit success',9), 'CRUIS-2557':(26,'No explicit confirmation',None),
 'CRUIS-2543':(8,'No explicit confirmation',None),'CRUIS-2950':(7,'No explicit confirmation',None),'CRUIS-2910':(6,'Explicit success',7),
 'CRUIS-2990':(6,'No explicit confirmation',None),'CRUIS-2890':(18,'Explicit success',19),
 'CRUIS-2453':(5,'Explicit success',6),'CRUIS-2522':(11,'Explicit success',12),
 'CRUIS-2893':(9,'Explicit success',12),'CRUIS-2904':(18,'Explicit success',19),
 'CRUIS-2855':(32,'Explicit success',33),
 'CRUIS-2911':(5,'Explicit success',6),
 'CRUIS-2853':(11,'No explicit confirmation',None),
 'CRUIS-2484':(18,'Still experiencing an issue',19),
 'CRUIS-2904':(18,'Explicit success',19),
 }
 chosen=next((overrides[k] for k in overrides if k in jk),None)
 if chosen:
  mi,state,ci=chosen
  if mi:ni=mi;notice=[(mi,msgs[mi-1],tidy(msgs[mi-1]['text']))]
  needs=True
  successes=[(ci,msgs[ci-1])] if ci and state=='Explicit success' else []
  if state=='Still experiencing an issue' and ci:failures=[(ci,msgs[ci-1])]
 # These are preference, credential or investigation requests, not validation
 # of a delivered result. Retain their substantive explanation separately.
 if jk & {'CRUIS-2774','CRUIS-2801','CRUIS-2947','CRUIS-2938'}:needs=False;successes=[]
 if state=='Explicit success':pending=False;action=owner=timeline=None
 linked=int(any(j['status']!='Duplicate' and n not in {154,201} for n,j in joins));closed=int(c['state']=='closed')
 conv.append({'Conversation ID':c['conversation_id'],'Source line':line,'Jira keys':', '.join(j['key'] for n,j in joins),'Module':mod,'Source category':c.get('category') or 'Unspecified','Subject':tidy(c.get('subject') or c.get('title') or '',240),'State':c['state'],'Linked Jira cohort':linked,'Any exact Jira link':int(bool(joins)),'Closed linked denominator':int(linked and closed),'Result evidence':int(bool(notice)),'Closed communicated numerator':int(linked and closed and bool(notice)),'Result reference':'M'+str(ni) if ni else '', 'Result excerpt':next((s for i,m,s in reversed(notice) if i==ni),'') if notice else '', 'Customer validation eligible':int(needs),'Customer response':state if needs else 'Not applicable / not assessable','Customer success':int(needs and state=='Explicit success'),'Customer still has issue':int(needs and state=='Still experiencing an issue'),'Confirmation reference':'M'+str(successes[-1][0]) if successes else 'M'+str(failures[-1][0]) if failures and state=='Still experiencing an issue' else '', 'Follow-up required':int(pending),'Action documented':action,'Owner documented':owner,'Next update documented':timeline,'Complete follow-up':int(bool(action and owner and timeline)) if pending else None,'Follow-up reference':'M'+str(final[0]) if final and pending else '', 'Follow-up excerpt':tidy(finaltext,900) if pending else '', 'Rating':c.get('rating'),'Valid rating':int(c.get('rating') in [1,2,3,4,5]),'High rating':int(c.get('rating') in [4,5]),'Ambiguous multi-issue thread':int(ambiguous),'Method':'Conservative full-thread evidence coding; uncertain or unscoped confirmation is not success','Source':'conversations.jsonl'})

for s in sub:
 if s['Subproblem ID'] in {'CRUIS-2853-S2','CRUIS-2895-S2'}:
  s['Included']=0;s['Exclusion reason']='Financial remedy: outside functional outcome taxonomy'
  s['Outcome']='Financial remedy recorded separately';s['Verified correction']=0
for row in conv:
 if row['Jira keys'] in {'CRUIS-2387','CRUIS-2458','CRUIS-2540','CRUIS-2853'}:
  row['Follow-up required']=1
  row['Complete follow-up']=None
 row['Follow-up validation status']='Screening only; denominator verification incomplete. Not used for a published completeness rate.'
incs=[s for s in sub if s['Included']];lc=[c for c in conv if c['Linked Jira cohort']]
groups=['Hotel','Air','Booking management','Other / administration']
def ratio(n,d):return {'n':n,'d':d,'rate':n/d if d else None}
summary={}
for g in ['All included']+groups+['Mixed workflows']:
 ss=[s for s in incs if g=='All included' or s['Module']==g];cc=[c for c in lc if g=='All included' or c['Module']==g]
 closed=[c for c in cc if c['State']=='closed'];pend=[c for c in cc if c['Follow-up required']];valid=[c for c in cc if c['Customer validation eligible']];rated=[c for c in cc if c['Valid rating']]
 eligible=[s for s in ss if s['Restoration eligible']]
 closedss=[s for s in ss if s['Conversation state']=='closed']
 summary[g]={'subproblems':len(ss),'parents':len({s['Jira'] for s in ss}),'outcomes':{codes[k]:sum(s['Outcome']==codes[k] for s in ss) for k in codes},'fix':ratio(sum(s['Verified correction'] for s in eligible),len(eligible)),'workaround':ratio(sum(s['Verified workaround'] for s in eligible),len(eligible)),'closed_gap':ratio(sum(s['Outcome']==codes[5] for s in closedss),len(closedss)),'communication':ratio(sum(c['Result evidence'] for c in closed),len(closed)),'followup':ratio(sum(c['Complete follow-up']==1 for c in pend),len(pend)),'follow_components':{k:sum(c[k]==1 for c in pend) for k in ['Action documented','Owner documented','Next update documented']},'customer_success':ratio(sum(c['Customer success'] for c in valid),len(valid)),'responses':{'Explicit success':sum(c['Customer response']=='Explicit success' for c in valid),'Still experiencing an issue':sum(c['Customer response']=='Still experiencing an issue' for c in valid),'No explicit confirmation':sum(c['Customer response']=='No explicit confirmation' for c in valid)},'rating_coverage':ratio(len(rated),len(cc)),'high_rating':ratio(sum(c['High rating'] for c in rated),len(rated)),'rating_distribution':{str(k):sum(c['Rating']==k for c in rated) for k in range(1,6)},'conversation_n':len(cc)}
context={'conversations':len(CS),'jira_records':len(JS),'subproblems_total':len(sub),'included_subproblems':len(incs),'included_parents':len({s['Jira'] for s in incs}),'duplicate_records':sum(j['Exclusion reason']=='Duplicate source record' for j in jira),'internal_records':2,'linked_jira':sum(j['Join status']=='Exact ID join' for j in jira),'linked_conversations':len(lc),'raw_exact_linked_conversations':len(JCON),'kb_pages':len(KS),'all_closed':sum(c['State']=='closed' for c in conv),'all_rated':sum(c['Valid rating'] for c in conv),'all_high':sum(c['High rating'] for c in conv),'mixed_workflow_conversations':sum(c['Module']=='Mixed workflows' for c in lc),'unlinked_conversations':len(CS)-len(JCON),'outside_eligible_conversation_cohort':len(CS)-len(lc)}
data={'summary':summary,'context':context,'subproblems':sub,'jira':jira,'conversations':conv,'evidence':evidence,'groups':groups,'source_hashes':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ['conversations.jsonl','product_issues.jsonl','kb_pages.jsonl']}}
# A problem type is distinct from a business workflow and from Jira's source issue_type.
# Assign one primary type to each focal subproblem. First matching rule wins.
type_rules=[
 ('Cancellation / refund',r'cancel|refund|no.show|penalt|financial credit'),
 ('Payment / invoicing',r'payment|credit.card|card|cvv|invoic|billing|commission|service.fee|deposit'),
 ('Search / rates',r'search|availab|rate|fare|pricing|price|filter|room.type|room.content'),
 ('Traveler / profile data',r'passport|travell?er|passenger|profile|\bdob\b|birth|name|sfpd|docs|loyalty'),
 ('Access / configuration',r'login|log.in|password|access|permission|user|account|config|setting|pcc|branch'),
 ('Content / communication',r'email|notif|logo|brand|font|content|brochure|proposal|display|wording|label|sender|header|dropdown|\bpost\b|\bposts\b'),
 ('Booking / ticketing',r'book|reserv|ticket|pnr|segment|itinerar|flight|seat'),
 ('Integration / other',r'.*'),
]
for s in sub:
 typ,pat=next((t,p) for t,p in type_rules if re.search(r'\b(?:'+p+r')',s['Focal subproblem'],re.I))
 match=re.search(r'\b(?:'+pat+r')',s['Focal subproblem'],re.I)
 s['Problem type']=typ
 s['Problem type basis']='Primary focal-subproblem text; first matching rule: '+(match.group(0)[:45] if typ!='Integration / other' else 'other / unmatched')
 overrides_type={'CRUIS-2455-S1':'Booking / ticketing','CRUIS-2898-S1':'Access / configuration','CRUIS-2974-S2':'Traveler / profile data'}
 if s['Subproblem ID'] in overrides_type:
  s['Problem type']=overrides_type[s['Subproblem ID']];s['Problem type basis']='Issue-specific classification based on focal problem'
for e in evidence:
 e['Evidence type']=e['Evidence type']+' wording - unvalidated search hit'
 e['Interpretation']='Text-search aid only. May refer to future work, negation or another sense. The subproblem rationale, chronology and verification establish the assessed outcome.'
data['problem_types']=[t for t,p in type_rules]
data['type_summary']={t:{'subproblems':sum(s['Included'] and s['Problem type']==t for s in sub),'outcomes':{v:sum(s['Included'] and s['Problem type']==t and s['Outcome']==v for s in sub) for v in codes.values()}} for t,p in type_rules}

technical_categories={'Hotel Rate Codes and Pricing Issues','Hotel Booking and Confirmation Failures','Hotel Search and Availability Issues','Post-Booking Hotel Issues','Air Search Issues','Client Profiles Issues','Technical Bug','Integration / API','Payment Processing','Post-Air and Ticketing Issues','Email / Notification Issue','Performance / Availability','Login / Password Issue'}
problem_signal=r'\b(?:error|bug|fail(?:ed|ure|ing)?|broken|unable|cannot|can.t|not working|incorrect|wrong|missing|discrepancy|mismatch|doesn.t work)\b'
for row,c in zip(conv,CS):
 msgs=c['messages'];customers=[(i,m) for i,m in enumerate(msgs,1) if m.get('author_role')=='customer']
 agents=[(i,m) for i,m in enumerate(msgs,1) if m.get('author_role')=='agent']
 signal=next(((i,sent) for i,m in customers for sent in sentences(m['text']) if hit(problem_signal,sent)),None)
 cat=c.get('category');linked=row['Linked Jira cohort']
 if linked:disposition='Linked escalation assessment'
 elif row['Any exact Jira link']:disposition='Excluded linked source record'
 elif cat in technical_categories or signal:disposition='Potential issue - scope review'
 elif cat:disposition='Categorized service request - scope review'
 elif not agents:disposition='No human reply exported - scope review'
 else:disposition='Unclassified support - scope review'
 row.update({'Screening disposition':disposition,'Source query type':c.get('query_type') or 'Unspecified','Source initiation':c.get('delivered_as') or 'Unspecified','Source language':c.get('language') or 'Unspecified','Human reply count':len(agents),'Customer message count':len(customers),'Problem signal reference':'M'+str(signal[0]) if signal else '', 'Problem signal excerpt':signal[1][:600] if signal else '', 'Attachment content absent':int(bool(c.get('attachment_count'))),'Missing source category':int(not cat),'Screening interpretation':'Assessment cohort; see retained message evidence' if linked else 'Rule-based full-thread screening only; no validated subproblem split or product-scope decision','Independent review status':'Not independently reviewed'})
 result_i=int(row['Result reference'][1:]) if row['Result reference'] else None
 validation=validation_request(msgs[result_i-1]['text']) if result_i else ''
 confirmation_i=int(row['Confirmation reference'][1:]) if row['Confirmation reference'] else None
 row['Validation request reference']=row['Result reference'] if validation else ''
 row['Validation request excerpt']=validation[:700]
 row['Customer response excerpt']=tidy(msgs[confirmation_i-1]['text'],700) if confirmation_i else ''
data['screening']={
 'dispositions':dict(collections.Counter(c['Screening disposition'] for c in conv)),
 'missing_category':sum(c['Missing source category'] for c in conv),
 'without_agent':sum(c['Human reply count']==0 for c in conv),
 'absent_attachments':sum(c['Attachment content absent'] for c in conv),
 'all_messages':sum(len(c['messages']) for c in CS),
 'all_closed':sum(c['State']=='closed' for c in conv),
 'all_notice_candidates':sum(c['State']=='closed' and c['Result evidence'] for c in conv),
 'all_pending_candidates':sum(c['Follow-up required'] for c in conv),
 'all_complete_candidates':sum(c['Complete follow-up']==1 for c in conv),
 'all_validation_candidates':sum(c['Customer validation eligible'] for c in conv),
 'all_success_candidates':sum(c['Customer success'] for c in conv),
 'non_english':sum(c['Source language'] not in {'English','Unspecified'} for c in conv),
}
data['rubric_mapping']=[
 {'Requirement':'III.1 Outcome distribution','Unit':'Focal subproblem','Numerator':'Each of five mutually exclusive outcome classes','Denominator':'All 299 eligible assessed subproblems','Evidence rule':'Observed verification, executed alternative, explanation, explicit pending issue, or insufficient final evidence','Required display':'100% stacked bars by problem type','Delivered location':'Figure 1; Subproblem assessments; Chart data rows 1-9','Status':'Implemented; type mapping is rule-based and editable'},
 {'Requirement':'III.2 Verified correction','Unit':'Focal subproblem','Numerator':'Verified correction within restoration-target subproblems','Denominator':'235 restoration-target subproblems','Evidence rule':'Corrective action plus observed result; Done / release alone does not qualify','Required display':'Grouped bars by business module','Delivered location':'Figure 2; Chart data rows 10-14','Status':'Implemented; independent sample review pending'},
 {'Requirement':'III.3 Verified workaround','Unit':'Focal subproblem','Numerator':'Executed, verified alternative; permanent correction not established','Denominator':'235 restoration-target subproblems','Evidence rule':'A proposed alternative without execution evidence is excluded','Required display':'Grouped beside correction by business module','Delivered location':'Figure 2; Chart data rows 10-14','Status':'Implemented; independent sample review pending'},
 {'Requirement':'III.4 Closed evidence gap','Unit':'Focal subproblem','Numerator':'Insufficient-evidence subproblems in closed Intercom conversations','Denominator':'93 assessed subproblems in closed Intercom conversations','Evidence rule':'Intercom closed state; outcome evidence insufficient. Not Jira Done','Required display':'Bars by business module or problem type','Delivered location':'Figure 3; Chart data rows 20-24','Status':'Implemented; independent sample review pending'},
 {'Requirement':'IV.1 Result communication','Unit':'Distinct conversation','Numerator':'Closed eligible conversations with explicit handling result sent to customer','Denominator':'83 closed eligible linked conversations','Evidence rule':'Customer-facing human message says what was done and the result; internal notes and closure notice alone excluded','Required display':'Bars by business module or problem type','Delivered location':'Figure 4; Conversation assessments; Chart data rows 30-35','Status':'Implemented for exact-linked cohort; all-source screening reported separately'},
 {'Requirement':'IV.2 Follow-up completeness','Unit':'Distinct conversation','Numerator':'All three: next action, responsible party, next update time','Denominator':str(summary['All included']['followup']['d'])+' eligible linked conversations requiring follow-up','Evidence rule':'Code three elements separately; all required for completeness','Required display':'Overall completeness and three element coverages','Delivered location':'Figure 5; Chart data rows 40-44','Status':'Implemented; latest-handling interpretation disclosed'},
 {'Requirement':'IV.3 Customer success confirmation','Unit':'Distinct conversation','Numerator':'Explicit successful customer validation after result communication','Denominator':str(summary['All included']['customer_success']['d'])+' eligible conversations with communicated results requiring validation','Evidence rule':'Success / still issue / no explicit confirmation. Silence and thanks do not mean success','Required display':'100% stacked bars for three customer responses','Delivered location':'Figure 6; Chart data rows 50-55','Status':'Implemented; scoped multi-issue replies required'},
 {'Requirement':'IV.4 Rating coverage','Unit':'Distinct conversation','Numerator':'Valid ratings 1 through 5','Denominator':'208 eligible linked conversations; all 3785 separately for context','Evidence rule':'Missing rating is not a negative score','Required display':'Rated / unrated counts and proportions','Delivered location':'Figure 7; Chart data rows 60-62','Status':'Implemented for both cohorts'},
 {'Requirement':'IV.5 High-rating share','Unit':'Rated conversation','Numerator':'Ratings 4 or 5','Denominator':'Valid rated conversations in the same cohort','Evidence rule':'Show sample size and coverage; do not infer population satisfaction','Required display':'Complete 1-5 distribution and annotated high-rating share','Delivered location':'Figure 8; Chart data rows 70-75','Status':'Implemented'},
 {'Requirement':'VI Statistical and review rules','Unit':'Appropriate unit for each metric','Numerator':'Not applicable','Denominator':'Not applicable','Evidence rule':'Keep unknowns separate; source positions; observation scope; no composite score or causal claim','Required display':'Date range, unit, denominator, valid n and missing data; independent partial double review','Delivered location':'Methodology; Review sample; all figure notes','Status':'Statistical rules documented; independent second review NOT completed'},
]
data['review_sample']=[]
sample_keys=['CRUIS-2422','CRUIS-2455','CRUIS-2950','CRUIS-2904','CRUIS-2853','CRUIS-2655','CRUIS-2990','CRUIS-2910','CRUIS-2557','CRUIS-2892']
for key in sample_keys:
 for s in sub:
  if s['Jira']!=key:continue
  data['review_sample'].append({'Record':s['Subproblem ID'],'Conversation ID':s['Conversation ID'],'Review purpose':'Purposive boundary-case sample; not representative and no agreement statistic','Current assessment':s['Outcome'],'Evidence to inspect':s['Assessment rationale'],'Source location':'product_issues.jsonl L'+str(s['Jira source line'])+'; conversations.jsonl L'+str(s['Conversation source line']),'Independent reviewer':'','Reviewer decision':'','Reviewer evidence / correction':'','Review status':'Pending independent review'})
unlinked_checked={
 1326:('Verified alternate booking; original platform recovery unconfirmed','M6 reports booking directly on the hotel website; M7 attributes restrictions to Marriott. This is executed alternate handling, not proof the original TravelWits path was fixed.'),
 367:('Claimed resolution; customer verification absent','M5 reviews incorrect dates; M6 corrects the dates. M8 communicates engineering resolution and explicitly asks for a retry. No subsequent customer test appears.'),
 2140:('Site recovery tested by Support; customer verification absent','M5 says the platform-wide incident was resolved and Support tested the site; asks the customer to retry. Source Air Search category does not describe the site outage or separate font-license request.'),
 70:('Administrative user removal; category mismatch','M1 requests a user removal and M3 confirms removal. The source Cancellation & Refunds label is not a reliable description of this request.'),
 324:('Latest correction unverified; earlier customer test failed','M4 claims profile configuration, M5 reports failure, M7 reports another adjustment and asks for testing. M8 only says thank you; there is no explicit success for the latest attempt.'),
 132:('Branding update reported; customer review absent','M6 reports logo and theme changes and asks the customer to have a look. The supplied screenshot attachment itself is absent, so display correctness cannot be independently checked.'),
 4:('Invoice service completed; separate from product restoration','M7 updates invoice routing, M8 says the invoice has just been paid, and M9 acknowledges payment. This routine service example must not be counted as verified recovery of a product defect.'),
 35:('Logo update reported; thanks is not success','M3 reports the logo update and requests review. M4 contains gratitude only. No explicit confirmation that the logo looks correct appears.'),
}
for line,(assessment,note) in unlinked_checked.items():
 c=CS[line-1]
 assert not JCON.get(c['conversation_id'])
 data['review_sample'].append({'Record':'CONV-L'+str(line),'Conversation ID':c['conversation_id'],'Review purpose':'Targeted check of unlinked scope, metadata and confirmation boundaries','Current assessment':assessment,'Evidence to inspect':note,'Source location':'conversations.jsonl L'+str(line),'Independent reviewer':'','Reviewer decision':'','Reviewer evidence / correction':'','Review status':'Pending independent review; targeted same-assistant source check completed'})
data['review_sample']=[{**{k:r[k] for k in ['Record','Conversation ID','Review purpose','Current assessment','Evidence to inspect','Source location']},'Reviewer 1':'','Reviewer 1 decision':'','Reviewer 1 evidence':'','Reviewer 2':'','Reviewer 2 decision':'','Reviewer 2 evidence':'','Agreed assessment':'','Review status':'Pending two-person review'} for r in data['review_sample']]
(OUT/'full_analysis.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'context':context,'screening':data['screening'],'types':data['type_summary']},ensure_ascii=False,indent=2))
