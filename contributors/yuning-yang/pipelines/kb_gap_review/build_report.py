import json
import os
import re
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.graphics.shapes import Drawing, Rect, String, Line
from reportlab.lib.enums import TA_LEFT

PROJECT = Path(__file__).resolve().parents[2]
OUT = Path(os.environ.get('TRAVELWITS_OUTPUT_DIR', PROJECT / 'outputs')) / 'kb_gap_review'
D=json.loads((OUT/'analysis_data.json').read_text(encoding='utf-8'))
C={x['key']:x for x in D['cases']}
A={x['id']:x for x in D['actions']}
NAVY=colors.HexColor('#203A51'); INK=colors.HexColor('#263746'); BLUE=colors.HexColor('#26778B')
MUTED=colors.HexColor('#586B79'); LIGHT=colors.HexColor('#EEF3F6'); GOLD=colors.HexColor('#B87518')
RED=colors.HexColor('#9A3E40'); WHITE=colors.white
styles={
 'title':ParagraphStyle('title',fontName='Helvetica-Bold',fontSize=25,leading=29,textColor=NAVY,spaceAfter=13),
 'h1':ParagraphStyle('h1',fontName='Helvetica-Bold',fontSize=19,leading=23,textColor=NAVY,spaceAfter=13),
 'h2':ParagraphStyle('h2',fontName='Helvetica-Bold',fontSize=12,leading=16,textColor=NAVY,spaceBefore=11,spaceAfter=6),
 'body':ParagraphStyle('body',fontName='Helvetica',fontSize=10,leading=14,textColor=INK,spaceAfter=8),
 'small':ParagraphStyle('small',fontName='Helvetica',fontSize=8.5,leading=11.5,textColor=MUTED,spaceAfter=6),
 'cell':ParagraphStyle('cell',fontName='Helvetica',fontSize=8.6,leading=11.5,textColor=INK),
 'head':ParagraphStyle('head',fontName='Helvetica-Bold',fontSize=8.6,leading=11.5,textColor=WHITE),
}
story=[]
def p(text,style='body'):
    return Paragraph(text,styles[style])
def add(text,style='body'):
    story.append(p(text,style))
def new(title,kicker):
    if story: story.append(PageBreak())
    add(kicker.upper(),'small');add(title,'h1')
def table(headers,rows,widths):
    content=[[p(escape(str(v)),'head') for v in headers]]+[[p(escape(str(v)),'cell') for v in row] for row in rows]
    t=Table(content,colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),NAVY),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7),('ROWBACKGROUNDS',(0,1),(-1,-1),[WHITE,LIGHT]),('LINEBELOW',(0,0),(-1,0),.7,NAVY)]))
    story.append(t);story.append(Spacer(1,7))
def source(key):
    c=C[key]
    add(f'<b>{key}.</b> Jira source line {c["line"]}, {escape(c["refs"])}. KB page IDs: {", ".join(c["kb_ids"])}.','small')
def note(text):
    t=Table([[p(text)]],colWidths=[504]);t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),LIGHT),('LEFTPADDING',(0,0),(-1,-1),11),('RIGHTPADDING',(0,0),(-1,-1),11),('TOPPADDING',(0,0),(-1,-1),10),('BOTTOMPADDING',(0,0),(-1,-1),4)]));story.append(t);story.append(Spacer(1,8))

add('TRAVELWITS / CMU CAPSTONE','small')
add('Knowledge Base Gaps<br/>and Product Issue Cases','title')
add('Analysis prepared 23 November 2026<br/>Requirements: client feedback meeting, 19 November 2026','small')
add('Three areas need priority updates','h2')
add('Some tickets had answers in existing articles. Others exposed missing steps or statements that contradicted the ticket records. The first updates should cover hotel confirmation status, the source of hotel descriptions and access to traveler information.')
table(['Priority','Finding','Specific action'],[
 ['P0 / A01','A booking can remain unconfirmed or change status after booking.','Check the current segment status, vendor confirmation number and property acknowledgment before reassuring an advisor. Status-change alerts also need engineering work.'],
 ['P0 / A02','The content article says TravelWits never changes supplier descriptions. Tickets document AI enhancement and display fixes.','Show how to compare supplier text, AI output and agency custom content. Preserve benefit conditions and check client-facing documents for commission details.'],
 ['P0 / A03','Broad visibility permissions can expose agency-wide traveler information.','Check the account role and booking owner. Obtain agency approval before expanding access, then test the agreed permissions.'],
 ],[64,213,227])
add('Example: the Turkish Airlines article','h2')
add('The article says Turkish Airlines availability was removed from Sabre. In CRUIS-2885, enabling Show Long Connect Flights made the itinerary appear. The article should explain this filter and how to check the requested itinerary.')
note('<b>Review progress:</b> 276 Jira records screened; 32 cases compared with KB articles; 238 additional eligible cases awaiting individual review.')
add('The workbook contains the 15 recommended changes, case analyses and source text.','small')

new('Cases with an existing knowledge base answer','Escalation review')
add('Three tickets link an existing article to a configuration change.','h2')
table(['Case','Evidence in the ticket','Matching article'],[
 ['CRUIS-2742','Support acknowledged that the existing hotel-price display instructions were sufficient and applied the change.','196280367\nHotel rate display preference'],
 ['CRUIS-2662','The agency approved a visibility change. A later comment explicitly says an IKB already existed.','409272336; 716865537\nTraveler visibility and roles'],
 ['CRUIS-2713','Engineering cited the existing Stripe-linkage requirement; Support linked the credentials.','80445441\nStripe setup'],
 ],[82,260,162])
add('These cases identify three configuration questions that existing articles could help Support handle: hotel-price display, traveler visibility and Stripe setup. Put the instructions and required permissions in the relevant troubleshooting guides.')
add('CRUIS-2717 also records successful cruise-line additions using an IKB. Locate the original procedure and index it under the cruise-line names (A15).')
add('Classification of the 32 selected cases','h2')
groups=[('Technical or supplier work',10),('First-line guidance opportunity',9),('Guidance plus technical work',7),('Existing guidance documented',3),('Customer evidence outstanding',2),('IKB reference not identifiable',1)]
draw=Drawing(504,166)
for j,(label,count) in enumerate(groups):
    y=143-j*24
    draw.add(String(0,y+2,label,fontName='Helvetica',fontSize=9.2,fillColor=INK))
    draw.add(Rect(207,y,246,12,fillColor=LIGHT,strokeColor=None))
    draw.add(Rect(207,y,count/10*246,12,fillColor=BLUE if j!=3 else GOLD,strokeColor=None))
    draw.add(String(466,y+2,str(count),fontName='Helvetica-Bold',fontSize=10,fillColor=NAVY))
story.append(draw)
add('Cases that still needed engineering','h2')
add('CRUIS-2844 included both a sender-policy question and a code defect. CRUIS-2512 used the wrong PCC when retrieving booking data. CRUIS-2890 filtered out valid same-day hotel results because of a UTC check. An article could help explain these cases, but code changes were still needed.')

new('P0: check the current hotel booking status','Hotel confirmation / A01')
add('The article needs to distinguish submitted, currently confirmed, unconfirmed and cancelled bookings.','h2')
add('Article 602800129 broadly reassures agents that a confirmed GDS booking is valid at the hotel. That advice needs explicit checks for a missing vendor confirmation and for supplier status changes after booking.')
table(['Case','What the record establishes','Required handling'],[
 ['CRUIS-2950','The property never supplied a vendor confirmation. An action-required notice was sent at booking; the documented 24-hour follow-up did not occur.','Check the live state and contact the property. Record the property confirmation or completed rebooking, then update the client.'],
 ['CRUIS-2990','Three rooms changed from HK to UC two days after booking. No status-change email capability existed. A future development item was created.','Treat UC as unconfirmed. Assign a recovery owner. Engineering must separately design, release and test the alert capability.'],
 ['CRUIS-2932','The property directly cancelled a booking. TravelWits did not submit the cancellation, and its status became current only after the confirmation page was opened.','Ask the property to identify who requested cancellation using its cancellation reference. Record the current status and timestamp.'],
 ],[82,216,206])
add('Proposed article procedure','h2')
for text in [
 '1. Identify the exact booking and property, travel date, agency and urgency. Read the current segment status and vendor confirmation number.',
 '2. Check for a missing-confirmation notice and any supplier status change since booking, including a move from HK to UC.',
 '3. If the vendor number remains missing after the documented 24-hour window, contact the property; act sooner when travel is imminent. Verify or rebook through the authorized owner.',
 '4. Record the follow-up owner, next check and property confirmation or rebooking result.'
]:add(text)
add('How to check the updated article','h2')
add('Use the missing vendor number and HK-to-UC cases to test the instructions. Both should lead Support to verify the current booking with the property and record the confirmation or rebooking result.')
for k in ['CRUIS-2950','CRUIS-2990','CRUIS-2932']:source(k)

new('P0: hotel descriptions and traveler privacy','Content and access / A02 / A03')
add('Identify the source of a hotel statement before assigning fault.','h2')
add('Article 436994050 says TravelWits never modifies supplier descriptions. CRUIS-2899 identifies the AI enhancement path for misleading benefit Highlights; CRUIS-2485 documents both a prompt change and a commission-display fix. These paths must be present in the article.')
table(['Case','Finding','Article change'],[
 ['CRUIS-2899','The AI path produced the disputed Highlights. Exact raw input/output comparison was still needed to determine whether a qualifier was lost or conflicting input was supplied.','Collect raw input and displayed output; preserve subject-to-availability qualifiers. Route prompt/implementation issues to their owner.'],
 ['CRUIS-2485','A client-facing quote exposed commission. Engineering adjusted the AI prompt for future bookings and corrected the terms display.','Add a commission-exposure branch and tests for each output surface. Check existing documents separately.'],
 ['CRUIS-2550','Raw-description settings, AI output and rendering were mixed together. A proposed rendering change was explicitly left unmerged.','Verify the raw description on the affected rate and record the rendering change as pending.'],
 ],[82,218,204])
add('Checks to add to the content article','h2')
add('Identify supplier text, AI enhancement, agency custom content and frontend formatting. Capture the exact property/rate and input/output pair. Compare guarantees, availability conditions, amenities and commission details. Reproduce the discrepancy before selecting the supplier, content or engineering owner.')
add('Check permissions before changing traveler visibility','h2')
add('CRUIS-2662 shows agency-wide traveler visibility being removed after approval. CRUIS-2855 shows that a guest booking may be absent from an advisor-only trip list. Broad visibility should not become the default remedy for a missing trip.')
add('Confirm the agency, account role and booking owner first. An authorized administrator should make any approved permission change, then test both a standard advisor and an administrator account. For an urgent booking, provide a direct link when the user is authorized to access it.')
for k in ['CRUIS-2899','CRUIS-2485','CRUIS-2662']:source(k)

new('Recommended knowledge base updates','Priorities')
add('Update priorities: P0 covers traveler privacy, misleading content and unconfirmed bookings; P1 covers troubleshooting and handling instructions; P2 covers indexing.','small')
short={
 'A01':'Current hotel status, vendor number and property acknowledgment',
 'A02':'Raw versus AI content, benefit qualifiers and commission exposure',
 'A03':'Role/owner checks and approved traveler visibility',
 'A04':'Check long connections when Turkish Airlines flights are missing',
 'A05':'Card-view permissions versus expired saved-card identity',
 'A06':'Rate code/group, default filter, display and cache field map',
 'A07':'Immediate/future/hold queues, correct WS user and PCC',
 'A08':'Valid configuration, account-view checks and cache verification',
 'A09':'Check Stripe credentials for the correct agency and environment',
 'A10':'Expected sender policy versus implementation defects',
 'A11':'Add Flight restrictions, unused settings and deadline notifications',
 'A12':'Cancellation errors and missing supplier acknowledgment',
 'A13':'Required booking references and evidence before escalation',
 'A14':'Verified workaround, released fix and waiting reason fields',
 'A15':'Recover and index the actual add-cruise procedure',
}
rows=[]
for a in D['actions']:
    rows.append([a['id']+' / '+a['priority'],short[a['id']],', '.join(a['keys'][:3]).replace('CRUIS-','')])
table(['Update priority','Required change','Example Jira numbers'],rows,[69,317,118])
add('The workbook Actions sheet lists the articles, proposed edits, suggested owners and checks for each update.','small')
add('Recommended implementation order','h2')
add('Start with the three P0 updates and check the examples with the relevant operations and engineering owners. Then combine the rate, queue, payment and search instructions into clearer troubleshooting guides. Add the escalation checklist and outcome fields to the ticket workflow, and locate the missing cruise procedure.')

new('Resolution outcomes and follow-up','Fixes and follow-up / A14')
add('Track the workaround, permanent fix and customer result separately','h2')
table(['Case','Workaround or response','Permanent fix / customer evidence'],[
 ['CRUIS-2902','Manual card entry bypassed the saved-card defect.','The card-selection fix was later merged, released and tested.'],
 ['CRUIS-2550','The client requested raw descriptions.','Comment C20 instructed the team to leave the proposed rendering change unmerged. Verify the deployed behavior before closing that action.'],
 ['CRUIS-2950','Findings were sent to the client, who was investigating.','Follow up for the property confirmation or rebooking result.'],
 ['CRUIS-2931','Concrete locators and original emails were requested. No response arrived for about a month.','Closed pending the requested examples, with instructions to reopen when they arrive.'],
 ],[82,204,218])
add('Proposed case review form','h2')
table(['Field','Allowed record / evidence'],[
 ['Workaround','None / proposed / executed / verified. Record the exact temporary action and observed result.'],
 ['Permanent correction','Not required / proposed / in review / released / verified. Keep release and test references.'],
 ['Customer outcome','Verified restored / verified still blocked / awaiting customer evidence / outcome not established.'],
 ['Follow-up','Result explained; remaining action; responsible owner; next review date; specific waiting reason; reopen condition.'],
 ['KB relationship','Article IDs checked; sufficient / partial / conflicting / not established; required article change; technical boundary.'],
 ],[112,392])
for k in ['CRUIS-2902','CRUIS-2550','CRUIS-2931']:source(k)

new('Data and review scope','Sources')
table(['Source','Included population / use'],[
 ['Jira export','276 records; 1,769 comments. Actual creation dates in this file: 9 March to 4 September 2026. All descriptions/comments screened.'],
 ['KB snapshot','456 pages as of 23 September 2026: 370 IKB and 86 client-facing KB. All page text indexed and searched.'],
 ['Intercom export','3,785 conversations. 219 Jira rows have conversation IDs; 215 match the export, representing 212 distinct threads. Provides customer-message context for linked Jira tickets.'],
 ['Client meeting','19 November 2026 transcript. Confirms the KB-gap and case-analysis focus, prioritization, and distinction between customer-evidence waits and unresolved defects.'],
 ],[105,399])
add('Ticket cohort','h2')
add('The export contains 270 eligible customer Jira tickets after excluding 4 Duplicate-status records and 2 internal tasks.')
add('Historical guidance','h2')
add('Ticket comments identify existing guidance for CRUIS-2742, CRUIS-2662 and CRUIS-2713. The CCViewAccess, commissionable-filter and headerLinks articles were updated after their related incidents; review those instructions for future handling and check article history when assessing earlier escalations.')
add('Source notation and traceability','h2')
add('Jira L is the source line in product_issues.jsonl; C is the comment number within that ticket. KB page IDs identify articles in kb_pages.jsonl. The workbook includes the ticket and article text for checking each finding.')

class NumberedCanvas(canvas.Canvas):
    def __init__(self,*a,**kw):super().__init__(*a,**kw);self.saved=[]
    def showPage(self):self.saved.append(dict(self.__dict__));self._startPage()
    def save(self):
        total=len(self.saved)
        for state in self.saved:
            self.__dict__.update(state)
            self.setStrokeColor(colors.HexColor('#CFDAE2'));self.line(45,40,549,40)
            self.setFont('Helvetica',8);self.setFillColor(MUTED)
            self.drawString(45,27,'TravelWits | Knowledge Base Gaps and Product Issue Cases | 23 Nov 2026')
            self.drawRightString(549,27,f'{self._pageNumber} / {total}')
            super().showPage()
        super().save()
path=OUT/'TravelWits_KB_Gaps_and_Case_Analysis_EN.pdf'
doc=SimpleDocTemplate(str(path),pagesize=(594,792),leftMargin=45,rightMargin=45,topMargin=43,bottomMargin=55,
                      title='TravelWits Knowledge Base Gaps and Product Issue Cases',author='CMU Capstone',allowSplitting=1)
doc.build(story,canvasmaker=NumberedCanvas)
print(path)
