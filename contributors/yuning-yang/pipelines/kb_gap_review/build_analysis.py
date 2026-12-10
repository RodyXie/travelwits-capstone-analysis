import collections
import os
import hashlib
import json
import re
from pathlib import Path
from prepare_review import ROOT, ISSUES, PAGES, CONV, candidates, clean

PROJECT = Path(__file__).resolve().parents[2]
OUT = Path(os.environ.get('TRAVELWITS_OUTPUT_DIR', PROJECT / 'outputs')) / 'kb_gap_review'
OUT.mkdir(parents=True, exist_ok=True)
CASE = []

def case(key, group, kb, refs, finding, boundary, action, verification):
    CASE.append(dict(key=key, group=group, kb_ids=kb.split(), refs=refs,
                     finding=finding, boundary=boundary, action=action,
                     verification=verification))

H='Existing guidance documented'
G='First-line guidance opportunity'
M='Guidance plus technical work'
T='Technical or supplier work'
U='Customer evidence outstanding'
R='IKB reference not identifiable'

case('CRUIS-2742',H,'196280367','C1-C2',
     'A nightly-price display request was escalated. Engineering pointed to the existing hotelRateDisplayPreference article; Support acknowledged that configuration was sufficient and applied the change.',
     'The comments show that Support could use the existing instructions for this request. The user still needs the relevant Retool access and the correct tax display. Later questions in the same conversation concern other issues.',
     'A06','Confirm the intended 0/1/2 display mode and verify it on the customer-facing page.')
case('CRUIS-2662',H,'409272336 716865537','C1-C4',
     'Traveler search exposed the agency-wide traveler list through a shared visibility permission. The agency approved removal; a later comment explicitly says an IKB already exists.',
     'Configuration-based resolution, subject to authorized administrator access. Removing a role must preserve approved administrator access and be agreed with the agency.',
     'A03','Test both a standard advisor and an administrator after the approved role change.')
case('CRUIS-2713',H,'80445441','C1-C2',
     'The payment configuration lacked linked Stripe credentials despite a booking-fee setting. Engineering cited an existing IKB requirement; Support linked the correct credentials.',
     'The current article was modified after the incident. The ticket comment confirms that instructions already existed, but the earlier article wording is not preserved.',
     'A09','Verify agency/environment linkage and an approved payment test without exposing secrets.')
case('CRUIS-2717',R,'315031561 323223561 341671988','C3-C4',
     'One comment records adding AMAWaterways by following an IKB; another records Viking being added successfully by following it.',
     'The actual procedural URL is redacted. The supplied cruise lists identify products but do not establish the exact add-cruise procedure. Excluded from the mapped historical-reuse count.',
     'A15','Recover the original procedure link and document the approved add-cruise workflow.')
case('CRUIS-2885',G,'187498507','C1-C2',
     'The missing Turkish Airlines itinerary had a 23h40m connection. Enabling Show Long Connect Flights exposed it; Support verified the behavior.',
     'The older article says Turkish Airlines is unavailable through Sabre. This case shows that the statement is too broad. Availability still needs checking for the requested itinerary.',
     'A04','Repeat the same itinerary with the long-connection preference off and on; retain times and result evidence.')
case('CRUIS-2893',G,'966819843','C1-C3',
     'Saved-card retrieval failed because CCViewAccess was off in the relevant Sabre EPR. The agency administrator enabled it and the customer confirmed recovery.',
     'The current article covers the permission check and requires an agency/Sabre administrator. It was updated after this incident, so earlier Support access to these instructions is unconfirmed.',
     'A05','Use the correct agency/EPR and verify card retrieval after the authorized administrator change.')
case('CRUIS-2985',G,'1032454147 677543937','C1-C2',
     'A hidden commissionable-rates checkbox did not disable its separate default filter. The remedy changed the default-filter setting and checked cache behavior.',
     'Checkbox visibility and the active default filter are separate settings. The change needs agency approval. Article 1032454147 was modified after this episode.',
     'A06','Confirm the two flags independently and compare results with a fresh search after the approved change.')
case('CRUIS-2824',G,'621772805','C1-C2',
     'The headerLinks setting contained an incorrectly quoted JSON value. Engineering corrected it and explicitly updated the IKB; the issue no longer reproduced.',
     'The current article includes valid JSON requirements. Its present wording cannot establish what Support could see before the incident.',
     'A08','Validate JSON syntax, preview the links, and confirm the destination loads with the intended account type.')
case('CRUIS-2546',G,'28999683 58851331','C2,C4,C9-C10',
     'Posts were present in the payload but the custom-home-page flag was false. Enabling it and refreshing cache restored posts; the client confirmed the fix.',
     'Testing also used placeholder image/hotel links and the wrong account view. Guidance needs prerequisites and a customer-account test rather than only instructions for entering posts.',
     'A08','Verify the logged-in customer home page, real image URLs, and correct property links.')
case('CRUIS-2454',G,'427884552 666173441 677543937','C1-C2',
     'Engineering explained IsSelectedByDefault, DoDisallowSelection, visibility restrictions, and the relevant rate/agency cache updates for default rate selection.',
     'The supplied cache article concerns group-name/label metadata, not all operational rate data. The comments also mention a possible high-volume default-selection defect; closure is not proved by instructions alone.',
     'A06','Verify the actual selected rate codes, user visibility and correct cache operation; escalate a reproducible residual defect.')
case('CRUIS-2522',G,'427884552 677543937','C1-C4',
     'Support looked for rate-group names as if they were individual rate codes. Engineering explained the group filter and default selection; the client confirmed it worked.',
     'Existing setup pages are related, but the diagnostic distinction between a group label and a rate code needs an explicit worked example.',
     'A06','Inspect group membership in the correct agency context and verify the resulting filter and selected defaults.')
case('CRUIS-2780',G,'427884552 635633666 316112931','C1,C3-C7',
     'Initial investigation attributed rejected generic codes to Sabre. A matched host screenshot showed the correct negotiated code was PHD; adding it to the requested group restored production results.',
     'Correct comparison inputs changed the diagnosis. General preferred-rate setup alone does not establish the exact code sent, entitlement, or permission to inspect production logs.',
     'A06; A13','Match the host result and outbound rate code before assigning supplier fault; retest the same property and dates.')
case('CRUIS-2866',G,'130744330 353730567 353665057 1012891651','C1,C4,C6-C11',
     'The agency expected immediate ticketing placement, but its configuration primarily specified a 45-day future queue. After clarification, queueNumberCsv was set on the flight-related Sabre WS user for the target queue/PCC.',
     'This was configuration, not a demonstrated routing-code defect. The one-line Catch All page omits the operational distinction, correct record, PCC/PIC and validation steps.',
     'A07','Approve immediate versus future behavior and held versus booked behavior, then verify actual queue history in the correct PCC.')
case('CRUIS-2844',M,'783941634','C1-C4',
     'The postmaster sender question was answered by the existing sender/SPF/DKIM guidance. During investigation Engineering also found and fixed an inverted-ternary sender-username defect.',
     'The article could answer the original sender question. The sender-username defect still needed an engineering fix.',
     'A10','Confirm expected From and Reply-To behavior separately from the corrected sender-username implementation.')
case('CRUIS-2858',M,'935690246','C1-C3,C7-C18',
     'The Add Flight flag was unused. Existing itineraries and missing passenger details explained button eligibility, while a clearer modal and obsolete-setting removal required code/UI changes.',
     'The current article explains the restrictions. The modal and additional passenger support require engineering changes. The unused setting should be removed from the instructions.',
     'A11','Test no-flight/full-traveler and multi-guest scenarios; distinguish explanation from the released UI change.')
case('CRUIS-2850',M,'1017937923','C1-C4,C6-C9',
     'A hotel-image override did not refresh the hero image until the correct primary-image cache operation and a fresh search were used. A further image-category behavior was investigated separately.',
     'The propagation guide describes timing and engineering-assisted cache operations. It does not establish unrestricted Support permission or that every image issue is the same cache problem.',
     'A08','Check the image override and category, use the authorized cache operation, then change the search dates to bypass cached results.')
case('CRUIS-2899',M,'436994050 772898817','C1-C6',
     'Engineering traced the inaccurate hotel-benefit Highlights to the AI enhancement path and changed the prompt. The raw input/output still needs comparison to establish whether a qualifier was lost or conflicting supplier text was supplied.',
     'The discrepancy article says TravelWits never changes supplier text. That is unsafe for AI-enhanced content. Prompt and implementation work remain technical; notifying the client is not customer verification.',
     'A02','Capture exact input/output and test qualifiers such as subject to availability across representative rates.')
case('CRUIS-2485',M,'436994050 772898817','C2-C3',
     'Client-facing quotes exposed commission information. Engineering tightened the AI prompt for future bookings and fixed commission display in terms; Support notified the client.',
     'Two changes were required. A KB update can route and explain the incident but cannot substitute for the prompt/display fixes or establish that older documents were corrected.',
     'A02','Test new customer-facing quotes and terms for commission leakage; check existing affected artifacts separately.')
case('CRUIS-2550',M,'436994050 13828097','C1,C3-C7,C12,C15-C20',
     'The report lacked a property search link, slowing investigation. Raw-description settings and AI text were discussed; the client requested raw descriptions. A proposed rendering logic change was later explicitly left unmerged.',
     'The ticket is marked Done, but comment C20 says to leave the proposed rendering change unmerged. Its deployment is not confirmed.',
     'A02; A13','Use the exact property/rate example and verify deployed behavior; keep the unmerged change distinct from temporary handling.')
case('CRUIS-2855',M,'409272336 716865537 147947524','C1-C4',
     'For the first missing-trip example, a guest booking had no advisor owner and the own-trips list behaved as designed. Direct booking access allowed cancellation; broader trip visibility was a separate agency decision.',
     'Later comments add another ownership/attribution example. The first example does not resolve every subsequent case, and broad visibility should not be enabled as a generic workaround.',
     'A03','Verify agency, booking owner and authorization for each example; separate visibility policy from attribution defects.')
case('CRUIS-2950',T,'602800129','C2-C5',
     'The property never returned a vendor confirmation. An action-required notice was sent at booking; the documented 24-hour property follow-up did not occur. The client was later informed and was investigating.',
     'A submitted GDS segment is not proof of hotel confirmation. KB guidance can enforce follow-up and avoid false reassurance, but does not make the property acknowledge or rebook the room.',
     'A01; A14','Treat as unconfirmed until verified with the property; record rebooking or confirmation evidence separately from Jira closure.')
case('CRUIS-2990',T,'602800129','C1-C6',
     'Three rooms changed from HK to UC two days after booking. Engineering confirmed no post-booking status-change email existed and created a future roadmap item; a later comment says the hotel fixed the issue.',
     'Status polling and notifications require engineering work. The roadmap item does not confirm a release. The comments do not specify how the hotel restored the rooms.',
     'A01','Provide current-status checks and an interim owner; separately specify and test the engineering status-change alert.')
case('CRUIS-2932',T,'602800129','C1-C3',
     'The property directly cancelled a booking; TravelWits had not sent a cancellation request. Engineering identified the property cancellation record and highlighted the missing inbound status-notification capability.',
     'Knowledge can guide evidence collection and property contact. Determining who requested cancellation requires property records; notification capability requires technical work.',
     'A01','Preserve supplier status/timestamps and distinguish cancellation initiator, receipt of notice and customer recovery.')
case('CRUIS-2910',T,'44957736 525795329','D,C1; linked conversation',
     'A hotel cancellation error was escalated during a period with multiple similar reports.',
     'The browser-button and post-check-in articles do not establish a remedy for this error. Jira text is sparse; supplier-outage attribution and recovery timing require the linked thread, not inference from a Done status.',
     'A12','Preserve the cancellation deadline and supplier reference; verify cancellation acknowledgment and customer outcome.')
case('CRUIS-2911',T,'44957736 525795329','C1-C5',
     'The same hotel cancellation failure was reported across multiple bookings/agencies. A comment records resolution with a redacted Slack reference.',
     'It is a separate ticket in the export, potentially part of the same incident as CRUIS-2910. Do not count two independent outages or infer the fix from the unavailable Slack thread.',
     'A12','Group by incident, retain each affected booking, and confirm the actual cancellation result for each.')
case('CRUIS-2927',T,'525795329 602800129','C1-C2',
     'Sabre processed removal of the room segment but the connectivity provider/property did not acknowledge cancellation. Engineering instructed direct property contact because check-in was that day.',
     'A successful TravelWits/Sabre action is different from supplier acknowledgment. Property follow-through remains necessary; the record only shows that the client was informed.',
     'A12; A14','Obtain a property cancellation confirmation and clarify any penalty exposure before treating the customer outcome as complete.')
case('CRUIS-2902',T,'966819843','C4,C10-C13',
     'A saved-card selection could resolve to an expired duplicate because the backend reconstructed card identity. Manual entry bypassed the faulty path; code changes were later merged/released and tested.',
     'This is not the CCViewAccess case. A successful manual-entry workaround does not itself repair saved-card selection.',
     'A05; A14','Record workaround success separately, then verify saved-card selection on the deployed fix with expired duplicates.')
case('CRUIS-2543',T,'1053458438','D; comments',
     'The issue concerns an airline ticketing deadline changing after booking and the absence of the expected notification/handling.',
     'An explanation of ticketing deadlines cannot implement detection or alerts for a changed deadline. Engineering/supplier evidence remains needed.',
     'A11','Document old/new deadline and notification evidence; verify the actual alert implementation separately.')
case('CRUIS-2512',T,'409731082','D; comments',
     'Engineering identified incorrect PCC use when retrieving booked-trip data in a dual-PCC setup.',
     'Dual-PCC configuration documentation is contextual; it does not correct a backend retrieval path using the wrong PCC.',
     'A07','Reproduce under the correct booking and ticketing PCCs and verify the deployed retrieval change.')
case('CRUIS-2890',T,'978485249 980615172','C2-C7',
     'Engineering reproduced a UTC/date-validation defect that removed valid same-day hotel results after UTC midnight. The validation was removed; the customer confirmed evening same-day bookings worked again.',
     'Engineering reproduced an error in the UTC date check. Resolving it required a code change.',
     'A13','Test the affected hotel-local date versus UTC boundary in the deployed implementation.')
case('CRUIS-2931',U,'1034977282 978485249','C1-C4,C6-C9',
     'Engineering requested concrete booking references and original forwarded confirmation emails. No response arrived for about a month, and the ticket was closed with reopen instructions; a new hotel-search concern was identified as a separate issue.',
     'This is customer-evidence pending, not a verified unfixed defect or a proven follow-up failure. A screenshot/body alone cannot replace message headers for send-origin analysis.',
     'A13; A14','Request the minimum two evidence items, keep the reason for waiting visible, and track the unrelated hotel question separately.')
case('CRUIS-2938',U,'541982750 352878660','C1-C2',
     'The booking predates agency/advisor remark activation. Engineering requested comparison bookings to determine whether missing remarks explain the TripSuite migration issue.',
     'The available record does not show the requested customer comparison. No-response status does not establish service failure, and current settings cannot retroactively prove past PNR contents.',
     'A07; A14','Compare booking and configuration activation dates; obtain the requested control examples before assigning root cause.')

ACTIONS=[]
def action(id,priority,name,pages,keys,gap,change,owner,acceptance):
    ACTIONS.append(dict(id=id,priority=priority,name=name,kb_ids=pages.split(),keys=keys.split(),gap=gap,change=change,owner=owner,acceptance=acceptance))

action('A01','P0','Check current hotel confirmation status','602800129','CRUIS-2950 CRUIS-2990 CRUIS-2932',
       'Current article broadly equates a GDS-confirmed booking with hotel confirmation and omits missing-vendor-number and later HK-to-UC branches.',
       'Replace blanket reassurance with: check current segment status, vendor number, property acknowledgment and action-required notice; contact property after the documented 24-hour window or sooner for urgent travel; record the owner. Add a separate engineering requirement for post-booking status alerts.',
       'Support operations + hotel integrations','Test the three source scenarios. A UC or missing-confirmation case must never end in an unconditional confirmed assurance; alert capability has its own release evidence.')
action('A02','P0','Explain hotel text sources and commission handling','436994050 772898817 13828097','CRUIS-2899 CRUIS-2485 CRUIS-2550',
       'The discrepancy article says TravelWits never modifies supplier descriptions, but tickets document AI-enhanced text and prompt/display corrections. The reduce-room-description export is only a redacted link.',
       'Identify raw supplier text, AI output, agency custom content and display logic separately. Collect the exact raw input/output; preserve qualifiers; route commission exposure and misleading benefits to the responsible technical owner. Document raw-description fallback without promising that an unmerged change is deployed.',
       'Product/content owner + engineering','A worked subject-to-availability example preserves the qualifier; a commission example contains no client-visible internal commission in a new quote. Test existing artifacts separately.')
action('A03','P0','Check access to trip and traveler records','409272336 716865537 147947524','CRUIS-2662 CRUIS-2855',
       'Related role guidance exists, but traveler privacy and missing-trip troubleshooting can produce conflicting advice if broad permissions are enabled by default.',
       'Add agency approval, account role, booking owner and correct agency context as prerequisites. Offer direct authorized booking access first; change agency-wide visibility only with explicit approval and an administrator/standard-advisor retest.',
       'Authorized agency administrator + Support','Standard advisors see only the approved scope; approved administrators retain required access; both tests and approval are recorded.')
action('A04','P1','Update Turkish Airlines search guidance','187498507','CRUIS-2885',
       'The article categorically states Turkish Airlines is unavailable; the ticket demonstrates a long-connection filter case.',
       'Add an itinerary-level decision tree: dates, cabin, connection length, Show Long Connect Flights, direct sell versus normal search, matching Sabre comparison. Escalate only the reproducible residual mismatch.',
       'Air Support + KB owner','The 23h40m test itinerary appears with the appropriate preference. The article makes no universal supplier-availability guarantee.')
action('A05','P1','Separate card permissions from saved-card selection errors','966819843','CRUIS-2893 CRUIS-2902',
       'CCViewAccess guidance is useful but does not address selection of an expired duplicate saved card.',
       'Add branches for agency/EPR card-view permission, successful retrieval but wrong selected card, expired duplicates, and manual-entry bypass. Keep sensitive card data out of escalation evidence; track workaround and permanent fix separately.',
       'Payments/integrations + authorized Sabre administrator','One test verifies permission recovery; a second verifies correct saved-card identity with an expired duplicate. Manual-entry success does not close the permanent-fix check.')
action('A06','P1','Combine rate-code, group and filter instructions','427884552 666173441 677543937 1032454147 196280367','CRUIS-2454 CRUIS-2522 CRUIS-2780 CRUIS-2985 CRUIS-2742',
       'Guidance is fragmented across display mode, group membership, visibility, default filters and different cache operations. A group-label cache article is too narrow for all rate issues.',
       'Create a field-to-symptom table covering group versus code, actual outbound code, IsSelectedByDefault, DoDisallowSelection, client visibility, commissionable default versus checkbox visibility, and hotelRateDisplayPreference. Name the correct cache operation and required access for each.',
       'Hotel Support + configuration owner','Retest each selected scenario in the correct agency context. Match negotiated code, filters and display mode to the approved request and fresh supplier response.')
action('A07','P1','Explain queue and PCC configuration','130744330 353730567 353665057 1012891651 138280961','CRUIS-2866 CRUIS-2512 CRUIS-2938',
       'Catch All is a one-field note. Related articles omit a consolidated immediate/future/hold decision and tests across the correct Sabre WS user and PCC.',
       'Document immediate versus future queue, held versus booked reservation, flight/hotel record, target PCC/PIC, relevant fields, activation dates and queue-history verification. Add a stop condition for a correct configuration with a reproducible backend wrong-PCC defect.',
       'Air operations + Sabre integrations','The Queue 510 example routes held/booked records as agreed without erasing the future-queue requirement; wrong-PCC retrieval remains an engineering case.')
action('A08','P1','Add configuration and cache checks','621772805 28999683 58851331 1017937923','CRUIS-2824 CRUIS-2546 CRUIS-2850',
       'Instructions cover isolated settings but miss syntax, account type, dependencies and the distinction between cache layers.',
       'Add valid JSON examples, real link checks, authenticated-customer versus advisor testing, feature dependency flags, cache scope/wait times and an explicit authorized-engineering cache path when Support lacks access.',
       'Support operations + platform configuration','A clean account reproduces the before/after behavior; image overrides are checked with the correct cache refresh and a fresh search.')
action('A09','P1','Check Stripe setup before escalation','80445441','CRUIS-2713',
       'Existing setup guidance was not successfully used before escalation; a fee flag was present without linked credentials.',
       'Promote a short preflight for agency ID, environment, fee configuration and credential linkage. Use masked identifiers and an approved test; give clear ownership when Support cannot access the required settings.',
       'Payments operations','Approved test uses the intended agency/environment; no secret or full card data appears in the ticket or article.')
action('A10','P1','Explain sender policy and when to escalate','783941634','CRUIS-2844',
       'The article explains the expected sender, but the same investigation also revealed a sender-username code defect.',
       'Add examples of expected From/Reply-To and SPF/DKIM behavior, then a branch for a reproducible mismatch. Keep the original question and incidental technical defect as separate findings.',
       'Messaging owner + Support','Expected policy is explained from the article; an actual implementation mismatch retains its engineering reference and verification.')
action('A11','P1','Explain flight restrictions and deadline notifications','935690246 1053458438','CRUIS-2858 CRUIS-2543',
       'An obsolete flag and passenger/PNR constraints were confused with missing functionality. Airline deadline-change notifications are a separate technical issue.',
       'Document supported Add/Change Flight scenarios, complete traveler prerequisites, separate-booking alternatives and obsolete controls. Add an explicit escalation boundary for deadline-change notification defects.',
       'Air Product + Support','No procedure recommends changing an unused flag. UI constraints are explained while deadline-notification cases retain engineering actions.')
action('A12','P1','Add hotel cancellation troubleshooting steps','44957736 525795329 602800129','CRUIS-2910 CRUIS-2911 CRUIS-2927',
       'Browser-button and post-check-in pages do not distinguish supplier-wide errors from unacknowledged property cancellations.',
       'Check deadline, current segment, cancellation response/reference and property acknowledgment; group simultaneous failures under an incident while keeping booking-level outcomes; route urgent property contact and avoid duplicate cancellation requests without status checks.',
       'Hotel operations + supplier integrations','Track each affected booking and deadline; record property acknowledgment or an explicit pending owner before closure.')
action('A13','P1','List the evidence needed before escalation','978485249 980615172 635633666 316112931','CRUIS-2550 CRUIS-2780 CRUIS-2931 CRUIS-2890',
       'A missing search link delayed investigation; mismatched rate-code evidence led to an initial wrong attribution; email investigation lacked original headers.',
       'Require only applicable evidence: exact reference/search link, agency/account, timestamp/time zone, expected versus actual behavior, KB checked with outcome, matched comparison and checks performed. For email-origin disputes request a locator and the original forwarded email first; do not overwhelm the customer with redundant questions.',
       'Support operations','An engineer can reproduce the property/rate example without re-requesting the search link; email provenance remains available in original headers.')
action('A14','P1','Track workarounds, fixes and follow-up separately','1034977282','CRUIS-2902 CRUIS-2550 CRUIS-2931 CRUIS-2938 CRUIS-2950 CRUIS-2927',
       'Done, workaround provided, client informed and customer outcome verified are distinct states. Customer-evidence waits can be appropriate.',
       'Use separate fields for workaround proposed/executed/verified, permanent fix proposed/released/verified, customer result and pending owner/reason/date. Allow No response from client closure with reopen criteria; do not treat it as evidence of a product fix.',
       'Support operations + issue owner','The saved-card case shows both temporary bypass and released-fix evidence; the description case does not show an unmerged change as released; no-response cases retain evidence requests.')
action('A15','P2','Find and index the add-cruise instructions','315031561 323223561 341671988','CRUIS-2717',
       'The ticket explicitly references a successful IKB procedure, but the redacted URL cannot be mapped to the supplied product lists.',
       'Find the live procedure with the KB owner; index it under add cruise line and the relevant product names; add access prerequisites and a dropdown verification step.',
       'Cruise operations + KB owner','A Support reviewer can locate the actual procedure and repeat the approved addition without relying on a chat or a list-only page.')

bykey={i['key']:(n,i) for n,i in enumerate(ISSUES,1)}
bypage={p['page_id']:(n,p) for n,p in enumerate(PAGES,1)}
assert len({c['key'] for c in CASE})==len(CASE)
for c in CASE:
    n,i=bykey[c['key']]
    c.update(line=n,summary=i['summary'],status=i['status'],conversation_id=i.get('intercom_conversation_id') or '')
    c['kb_titles']='; '.join(bypage[k][1]['title'] for k in c['kb_ids'])
    c['source']=f'product_issues.jsonl L{n} {c["refs"]}; '+ '; '.join(f'kb_pages.jsonl L{bypage[k][0]} (page {k})' for k in c['kb_ids'])
    c['comment_evidence']='\n\n'.join(f'C{j} [{co["created_at"]}] {co["text"]}' for j,co in enumerate(i['comments'],1))
    c['description']=i['description'] or ''
for a in ACTIONS:
    a['case_count']=len(a['keys'])
    a['source']='; '.join(f'kb_pages.jsonl L{bypage[k][0]} (page {k})' for k in a['kb_ids'])
    a['current_titles']='; '.join(bypage[k][1]['title'] for k in a['kb_ids'])

manual={c['key']:c for c in CASE}
EXCLUDE={'CRUIS-2730':'Internal PII/log audit; not a customer-resolution opportunity','CRUIS-2838':'Internal token/access task; not a customer-resolution opportunity'}
RULES=[
    ('Technical-change signal',r'\b(?:merged|deployed|released|pull request|code change|frontend fix|backend bug|implemented|fix is in review)\b'),
    ('Configuration/guidance signal',r'\b(?:config(?:uration)?|setting|enabled|disabled|by design|working as (?:intended|designed)|IKB|knowledge base)\b'),
    ('Supplier/integration signal',r'\b(?:Sabre|property|supplier|GDS|Traveltek|TripSuite)\b'),
    ('Customer-evidence signal',r'\b(?:no response|waiting for|need examples|please provide|could you confirm)\b'),
]
register=[]
for n,i in enumerate(ISSUES,1):
    c=manual.get(i['key'])
    eligibility='Excluded - duplicate' if i['status']=='Duplicate' else ('Excluded - internal' if i['key'] in EXCLUDE else 'Eligible')
    reason='Duplicate snapshot status; preserved for traceability' if i['status']=='Duplicate' else EXCLUDE.get(i['key'],'Customer Product Issue in supplied export')
    hits=[]
    snippets=[]
    for label,pattern in RULES:
        for j,co in reversed(list(enumerate(i['comments'],1))):
            if re.search(pattern,co['text'],re.I):
                hits.append(label)
                snippets.append(f'C{j}: {clean(co["text"],420)}')
                break
    retrieved=candidates(i,3)
    register.append(dict(line=n,key=i['key'],summary=i['summary'],status=i['status'],priority=i['priority'],created=i['created_at'],eligibility=eligibility,exclusion_reason=reason,
                         review='Focused case analysis' if c else 'Automated full-text screening',
                         disposition=c['group'] if c else 'Coverage not established',
                         signal='; '.join(hits) or 'No rule signal',
                         kb_ids='; '.join(c['kb_ids']) if c else '',
                         finding=c['finding'] if c else 'Suggested articles awaiting review.',
                         candidates='; '.join(f'{x["page_id"]}: {x["title"]}' for x in retrieved),
                         evidence='\n'.join(snippets),
                         action=c['action'] if c else '',
                         source=f'product_issues.jsonl L{n}',
                         conversation=i.get('intercom_conversation_id') or '',
                         historical_mapped=1 if c and c['group']==H else 0))

eligible=[r for r in register if r['eligibility']=='Eligible']
assert len(eligible)==270
assert sum(r['historical_mapped'] for r in register)==3
assert all(bykey[k][1]['status']!='Duplicate' for a in ACTIONS for k in a['keys'])
assert all(c['key'] in {r['key'] for r in eligible} for c in CASE)
stats=dict(raw_tickets=len(ISSUES),eligible_tickets=len(eligible),excluded_duplicates=4,excluded_internal=2,comments=sum(len(i['comments']) for i in ISSUES),kb_pages=len(PAGES),kb_spaces=dict(collections.Counter(p['space'] for p in PAGES)),conversations=len(CONV),focused_cases=len(CASE),screen_only=len(ISSUES)-len(CASE),historical_mapped=3,historical_unmapped=1,case_groups=dict(collections.Counter(c['group'] for c in CASE)),actions_by_priority=dict(collections.Counter(a['priority'] for a in ACTIONS)),actions=len(ACTIONS),linked_jira=sum(bool(i.get('intercom_conversation_id')) for i in ISSUES),matched_jira=sum(i.get('intercom_conversation_id') in CONV for i in ISSUES),distinct_matched_threads=len({i['intercom_conversation_id'] for i in ISSUES if i.get('intercom_conversation_id') in CONV}),start=min(i['created_at'] for i in ISSUES),end=max(i['created_at'] for i in ISSUES))
sources=[]
for filename in ['product_issues.jsonl','kb_pages.jsonl','conversations.jsonl','README.md']:
    path=ROOT/filename
    if not path.exists():
        continue
    sources.append(dict(filename=filename,path=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),bytes=path.stat().st_size))
sourcepdf_value=os.environ.get('TRAVELWITS_MEETING_PDF')
if sourcepdf_value:
    sourcepdf=Path(sourcepdf_value)
    sources.append(dict(filename=sourcepdf.name,path=str(sourcepdf),sha256=hashlib.sha256(sourcepdf.read_bytes()).hexdigest(),bytes=sourcepdf.stat().st_size))
evidence=[]
for n,i in enumerate(ISSUES,1):
    evidence.append([i['key'],n,'Description',i['created_at'],i['description'] or ''])
    for j,c in enumerate(i['comments'],1):
        evidence.append([i['key'],n,f'C{j}',c['created_at'],c['text']])
kbindex=[[n,p['page_id'],p['space'],p['title'],p['parent_title'] or '',p['last_modified'],p['text']] for n,p in enumerate(PAGES,1)]
data=dict(stats=stats,cases=CASE,actions=ACTIONS,register=register,sources=sources,evidence=evidence,kbindex=kbindex,
          method=[
              'All 276 Jira descriptions and 1,769 comments are included in full-text screening; all 456 supplied KB/IKB pages are indexed and searched. The register distinguishes automated screening from focused case analysis.',
              f'{len(CASE)} evidence-led cases receive contextual ticket-to-article analysis. The remaining {len(ISSUES)-len(CASE)} tickets have retrieval candidates, not final article sufficiency or avoidability decisions.',
              '270 eligible customer tickets = 276 raw records minus 4 duplicate-status records and 2 internal tasks. This denominator is a Jira customer cohort, not all support demand.',
              '3/270 (1.1%) identifies mapped cases with contemporaneous existing-guidance references and configuration-based resolution. It is an observed evidence subset, not a complete avoidable-escalation rate. One additional IKB-reuse case has no identifiable procedural article in the supplied export.',
              'Current KB snapshot is 2026-09-23; actual Jira creation dates are 2026-03-09 through 2026-09-04. The November 19 meeting supplies client requirements, not new ticket outcomes. Last-modified dates do not reconstruct historical article versions.',
              'Intercom matching: 219 Jira rows contain IDs, 215 match supplied conversations, representing 212 distinct threads. Threads can contain several issues. Findings attach to the relevant subproblem, not every message in a thread.',
              'Priorities rank proposed KB/actions: P0 = privacy, misleading content or booking-assurance exposure; P1 = recurring diagnostic/operational handling; P2 = indexing/maintenance. They are not retrospective incident-severity assignments.',
              'A related article is not proof of adequate guidance, use, access rights or historical availability. Engineering, supplier and agency-administrator work is retained when required. Waiting for concrete customer evidence is separate from a verified unresolved defect.'
          ])
(OUT/'analysis_data.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(stats,indent=2))
print('OUTPUT',OUT)
