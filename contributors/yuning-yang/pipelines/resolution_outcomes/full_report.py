import json,math,os
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.platypus import Paragraph,Table,TableStyle
from reportlab.lib.styles import ParagraphStyle
PROJECT = Path(__file__).resolve().parents[2]
O=Path(os.environ.get('TRAVELWITS_OUTPUT_DIR', PROJECT / 'outputs')) / 'resolution_outcomes'
d=json.loads((O/'full_analysis.json').read_text(encoding='utf-8'));S=d['summary'];A=S['All included'];X=d['context']
S={**S,**d['type_summary']}
V=[g for g in d['groups']+['Mixed workflows'] if S[g]['conversation_n']>0]
COL=['#087F8C','#47799F','#D6A23B','#B84E51','#B7C3CC'];NAV='#203D54'
c=Canvas(str(O/'TravelWits_Client_Review_EN.pdf'),pagesize=(595.28,841.89))
c.setTitle('TravelWits Resolution Outcomes and Customer Follow-up')
c.setAuthor('Capstone Project Team')
sty=ParagraphStyle('body',fontName='Helvetica',fontSize=10,leading=14.3,textColor=HexColor(NAV))
sm=ParagraphStyle('small',parent=sty,fontSize=8.4,leading=11.5)
hd=ParagraphStyle('head',parent=sm,fontName='Helvetica-Bold')
page=0;y=0
short={'Hotel':'Hotel','Air':'Air','Booking management':'Booking management','Other / administration':'Other / admin','Mixed workflows':'Mixed workflows','All included':'All included'}
def pct(n,d):return f'{n/d:.1%}' if d else 'n.a.'
def rate(r):return f"{r['n']} / {r['d']} ({pct(r['n'],r['d'])})"
def p(t,style=sty):
 global y
 a=Paragraph(t,style);w,h=a.wrap(519,900)
 if y-h<52:raise ValueError(f'Page {page} overflow: {t[:45]}')
 a.drawOn(c,38,y-h);y-=h+9
def start(title,sub):
 global page,y
 if page:c.showPage()
 page+=1;c.setFillColor(HexColor(NAV));c.rect(0,801,596,41,fill=1,stroke=0)
 c.setFillColor(HexColor('#FFFFFF'));c.setFont('Helvetica',8.7);c.drawString(38,818,'TRAVELWITS  /  RESOLUTION OUTCOMES AND CUSTOMER FOLLOW-UP')
 c.setFillColor(HexColor(NAV));c.setFont('Helvetica-Bold',19);c.drawString(38,770,title)
 y=747;p(sub,sm)
 c.setFillColor(HexColor('#697E8D'));c.setFont('Helvetica',7.8);c.drawString(38,24,'2 November 2026  |  Review of provided records');c.drawRightString(557,24,str(page))
 c.setFont('Helvetica',7);c.drawString(38,13,'Source messages: Mar 8-Sep 8, 2026. Jira comments: Mar 9-Sep 22, 2026. Missing evidence remains unknown.')
def h(t):
 global y
 y-=4;c.setFillColor(HexColor(NAV));c.setFont('Helvetica-Bold',11.5);c.drawString(38,y,t);y-=19
def table(rows,widths):
 global y
 a=Table([[Paragraph(escape(str(v)),hd if i==0 else sm) for v in row] for i,row in enumerate(rows)],colWidths=widths)
 a.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),HexColor('#EAF0F4')),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7),('LINEBELOW',(0,0),(-1,-1),.3,HexColor('#DAE2E8'))]))
 w,hh=a.wrap(519,900)
 if y-hh<52:raise ValueError(f'Table page {page} overflow {y-hh}')
 a.drawOn(c,38,y-hh);y-=hh+11
def legend(items,colors):
 global y
 for i,t in enumerate(items):
  xx=38+(i%2)*266;yy=y-(i//2)*15
  c.setFillColor(HexColor(colors[i]));c.rect(xx,yy-6,8,8,fill=1,stroke=0)
  c.setFillColor(HexColor(NAV));c.setFont('Helvetica',8);c.drawString(xx+13,yy-5,t)
 y-=math.ceil(len(items)/2)*15+7
def stacked(rows,labels,colors,field,denom):
 global y
 legend(labels,colors)
 xx=180;ww=306
 for g in rows:
  row=S[g];den=row[denom] if isinstance(denom,str) else denom(row)
  c.setFillColor(HexColor(NAV));c.setFont('Helvetica',8.5);c.drawString(38,y-12,short.get(g,g))
  c.drawString(495,y-12,f'n={den}')
  left=xx
  if den:
   vals=list(row[field].values())
   for n,color in zip(vals,colors):
    wi=ww*n/den;c.setFillColor(HexColor(color));c.rect(left,y-21,wi,17,fill=1,stroke=0)
    if wi>20 and n:c.setFillColor(HexColor('#FFFFFF'));c.setFont('Helvetica-Bold',8);c.drawCentredString(left+wi/2,y-16,str(n))
    left+=wi
  else:
   c.setFillColor(HexColor('#EDF2F5'));c.rect(xx,y-21,ww,17,fill=1,stroke=0)
   c.setFillColor(HexColor(NAV));c.setFont('Helvetica',8);c.drawString(xx+7,y-16,'Not applicable: no eligible records')
  y-=39
 c.setFillColor(HexColor('#6B7E8D'));c.setFont('Helvetica',7.8)
 for k in [0,.25,.5,.75,1]:c.drawCentredString(xx+ww*k,y+2,f'{k:.0%}')
 y-=16
def bars(rows,field,maxval=1):
 global y
 xx=190;ww=240
 for g in rows:
  r=S[g][field];v=r['rate']
  c.setFillColor(HexColor(NAV));c.setFont('Helvetica',8.5);c.drawString(38,y-11,short[g])
  c.setFillColor(HexColor('#EDF2F5'));c.rect(xx,y-18,ww,12,fill=1,stroke=0)
  if v is not None:
   c.setFillColor(HexColor(COL[0]));c.rect(xx,y-18,ww*min(v/maxval,1),12,fill=1,stroke=0)
  c.setFillColor(HexColor(NAV));c.setFont('Helvetica',8.1);c.drawString(439,y-15,rate(r));y-=31
 c.setFillColor(HexColor('#6B7E8D'));c.setFont('Helvetica',7.8)
 c.drawString(xx,y+3,'0%');c.drawRightString(xx+ww,y+3,f'{maxval:.0%}');y-=15

start('Scope and principal findings','This review examines documented resolution outcomes and customer communication in the provided exports. Findings are descriptive and limited to the defined escalation cohort.')
table([['Layer','Coverage and treatment'],['Source exports','3,785 conversations / 23,591 messages; 276 Jira records / 1,769 comments; 456 KB pages.'],['Outcome analysis cohort',f"{X['included_parents']} eligible Jira records; {X['included_subproblems']} subproblems in the functional outcome analysis. Four duplicate records and two internal tasks are excluded. Two financial-remedy subproblems are recorded separately."],['Conversation analysis cohort',f"212 distinct conversations exactly link to the source Jira set; {X['linked_conversations']} remain eligible after record exclusions. Conversation metrics are deduplicated."],['Other support records',f"All 3,785 conversations have screening records in the supporting workbook. The {X['outside_eligible_conversation_cohort']} conversations outside the main cohort are not included in escalation-cohort rates."]],[150,369])
h('Principal findings')
table([['Indicator','Result','What it means'],['Verified correction',rate(A['fix']),'Observable verification among restoration-target subproblems.'],['Closed with insufficient outcome evidence',rate(A['closed_gap']),'A documentation gap, not proof that service failed.'],['Documented result communication',rate(A['communication']),'Qualifying evidence in closed eligible conversations.'],['Follow-up completeness','Not reported','Case eligibility requires further validation; qualitative evidence is presented on page 4.'],['Explicit customer success',rate(A['customer_success']),'Only communicated outcomes identified as requiring customer validation.']],[177,125,217])

start('Handling outcome distribution','Figure 1. 100% stacked bars by problem type. Each assessed subproblem has one primary type and one outcome. Counts are shown in segments where space allows. All bars total 100%.')
stacked(d['problem_types'],list(A['outcomes']),COL,'outcomes','subproblems')
table([['Outcome','Count','Share'],*[[k,n,pct(n,A['subproblems'])] for k,n in A['outcomes'].items()]],[300,90,129])
p('Problem type is derived from focal-subproblem text using an explicit first-match rule, separate from the business module. The workbook retains the assigned type and matched text. Definitions and exclusions appear on page 8.',sm)
p(f"The {A['outcomes']['Verified fix / correction']} verified corrections include one configuration addition outside the restoration-target population. Financial remedies are excluded from these five outcome classes. The restoration-target numerator is {A['fix']['n']}. A release or merge alone does not establish verified recovery.",sm)

start('Verification and closure evidence','Figures 2 and 3. Percentages use the applicable subproblem denominator within each workflow. Counts beside each bar show numerator / denominator.')
h('Figure 2  Verified correction and workaround')
legend(['Verified fix / correction','Verified workaround'],COL[:2])
xx=190;ww=235
for g in d['groups']:
 c.setFillColor(HexColor(NAV));c.setFont('Helvetica',8.5);c.drawString(38,y-10,short[g])
 for k,(key,color) in enumerate(zip(['fix','workaround'],COL[:2])):
  r=S[g][key];yy=y-k*17;c.setFillColor(HexColor('#EDF2F5'));c.rect(xx,yy-12,ww,9,fill=1,stroke=0)
  if r['rate'] is not None:c.setFillColor(HexColor(color));c.rect(xx,yy-12,ww*r['rate'],9,fill=1,stroke=0)
  c.setFillColor(HexColor(NAV));c.setFont('Helvetica',7.8);c.drawString(436,yy-12,rate(r))
 y-=49
p(f"Overall: correction {rate(A['fix'])}; successful workaround {rate(A['workaround'])}. Eligibility follows the original restoration goal; consultation, pure enhancement requests and non-functional remedies are excluded. A workaround must have execution evidence, not just a suggestion.",sm)
h('Figure 3  Subproblem evidence gaps in closed conversations')
bars(d['groups'],'closed_gap')
p(f"Overall: {rate(A['closed_gap'])}. The unit is a subproblem whose parent Intercom conversation is closed, not a Jira record marked Done. Open and unlinked conversations are outside this denominator. Export gaps can inflate this evidence-gap measure.",sm)

start('Result communication and follow-up','Figures 4 and 5. These indicators measure the observable customer-facing record. Internal Jira comments that say "client informed" are not sufficient by themselves.')
h('Figure 4  Documented result communication in closed conversations')
bars(V,'communication')
p(f"Overall: {rate(A['communication'])}. A qualifying message reports a handling result or a substantive explanation. Progress-only escalations, requests for examples and conditional promises do not qualify. A non-match means no qualifying evidence was identified, not that the customer was never informed.",sm)
h('Figure 5  Follow-up arrangement completeness')
table([['Case','Documented follow-up','Update timing'],['CRUIS-2387','M6: engineering log review pending; M7: customer requests an update.','No definite update time recorded.'],['CRUIS-2458','M4-M6: supplier-side investigation and escalation remain pending.','No definite update time recorded.'],['CRUIS-2540','M7-M9: request remains in progress; customer supplies requested details.','No definite update time recorded.'],['CRUIS-2655','M33: coordination continues with the Principal Engineer.','An update is expected next Monday.']],[100,275,144])
p('A quantitative completeness rate is not reported because the full population requiring follow-up has not been validated. These examples illustrate the documentation requirements: next action, responsible party and a definite next-update time. They are not a representative sample.',sm)

start('Customer confirmation','Figure 6. 100% stacked response distribution after a communicated result requiring validation. The denominator is limited to communicated outcomes requiring customer validation.')
resp=['Explicit success','Still experiencing an issue','No explicit confirmation']
stacked(V,resp,[COL[0],COL[3],COL[4]],'responses',lambda r:r['customer_success']['d'])
table([['Customer response','Count'],*[[k,v] for k,v in A['responses'].items()]],[390,129])
p(f"Explicit success: {rate(A['customer_success'])}. This denominator is a qualifying subset of {X['linked_conversations']} eligible linked conversations, not all customers or all closed cases. Long multi-issue threads need scoped evidence; unscoped positive replies remain unconfirmed.")
h('Interpretation of customer confirmation')
p('CRUIS-2455 has a scoped customer statement that the issue appears corrected. CRUIS-2910 has a successful cancellation confirmed by the customer. CRUIS-2557 contains many requests, so a positive reply about a logo cannot confirm car-search recovery. Customer gratitude alone is not success.',sm)
p('A success reported before a qualifying outbound result does not automatically enter the post-result-confirmation metric. Internally relayed customer success may support an outcome assessment, while still lacking the direct customer message required for this indicator.',sm)
p('The latest relevant result message starts the current validation episode. The full message is checked for a test request, including a request in a separate sentence. An earlier failed test is not a failure of a later corrective attempt. Compound threads require issue-specific interpretation.',sm)

start('Rating coverage and score distribution','Figures 7 and 8. Rating coverage uses all eligible linked conversations; the score distribution uses valid ratings only. All-support figures are shown separately for context.')
h('Figure 7  Rated and unrated conversations')
legend(['Rated','Unrated'],[COL[0],COL[4]])
for label,n,den in [('Linked assessment',A['rating_coverage']['n'],A['conversation_n']),('All support',X['all_rated'],X['conversations'])]:
 c.setFillColor(HexColor(NAV));c.setFont('Helvetica',8.5);c.drawString(38,y-10,label)
 c.setFillColor(HexColor(COL[4]));c.rect(180,y-18,306,15,fill=1,stroke=0)
 c.setFillColor(HexColor(COL[0]));c.rect(180,y-18,306*n/den,15,fill=1,stroke=0)
 y-=36
 p(f'{label}: rated {n} ({pct(n,den)}); unrated {den-n} ({pct(den-n,den)}); total {den}.',sm)
p('Both bars represent 100% of the named cohort. Unrated conversations remain missing ratings, not low ratings.',sm)
h('Figure 8  Scores in the eligible linked cohort')
for k in range(1,6):
 n=A['rating_distribution'][str(k)];den=A['rating_coverage']['n']
 c.setFillColor(HexColor(NAV));c.setFont('Helvetica',8.5);c.drawString(38,y-11,f'Rating {k}')
 c.setFillColor(HexColor('#EDF2F5'));c.rect(145,y-18,285,11,fill=1,stroke=0)
 c.setFillColor(HexColor(COL[0]));c.rect(145,y-18,285*n/den if den else 0,11,fill=1,stroke=0)
 c.setFillColor(HexColor(NAV));c.drawString(440,y-15,f'{n} rating'+('s' if n!=1 else ''));y-=28
y-=9
table([['Cohort','Coverage','High rating (4 or 5)'],['Eligible exact-linked cohort',rate(A['rating_coverage']),rate(A['high_rating'])],['All support, including non-product requests',f"{X['all_rated']} / {X['conversations']} ({pct(X['all_rated'],X['conversations'])})",f"{X['all_high']} / {X['all_rated']} ({pct(X['all_high'],X['all_rated'])})"]],[245,137,137])
p('The linked cohort has only eight ratings. High ratings among respondents cannot establish satisfaction among the unscored majority. No workflow ranking should be inferred from one, two or three ratings.',sm)

start('Representative evidence and actions','Cases were selected after full-cohort coding to illustrate different handling outcomes and evidence limits, rather than to estimate population rates.')
table([['Case','Observed evidence','Recommended action'],['CRUIS-2422','Intercom M7: duplicate segment deleted. Jira C1: prior backend release, without a prevention retest.','Record incident recovery and preventive-fix validation separately.'],['CRUIS-2455','Jira C3: Support retest. Intercom M9: customer confirms corrected behavior.','Retain both the test and customer confirmation; make result wording match the reported defect.'],['CRUIS-2950','Jira C2: root-cause findings. Intercom M7: explanation roughly 9.7 days later. Successful rebooking is not recorded.','Assign ownership for relaying findings and verify the booking outcome.'],['CRUIS-2904','Jira C1: tested, merged and released. Intercom M18-M19: result then a successful customer test.','Use as an example of a traceable result-to-validation loop.'],['CRUIS-2853','The technical cancellation issue remains open in the record, while M20 acknowledges a financial credit. The full penalty amount is not reconciled.','Keep technical status, credit received and full financial reconciliation as separate fields.'],['CRUIS-2655','Intercom M33 contains a definite next-Monday update commitment.','Use named action, owner and next-update time for pending handling.']],[85,240,194])
h('Implementation priorities supported by the evidence')
p('1. Add separate close-out fields for technical action, verification, customer result and residual work.<br/>2. Relay substantive engineering findings to customers with an accountable owner.<br/>3. Replace indefinite update promises with a definite next-update commitment.<br/>4. Improve rating coverage before using satisfaction scores to compare workflows.',sm)

start('Methodology and audit trail','The workbook includes every source Jira record, every conversation, all identified subproblems, evidence excerpts, source positions, metric formulas and editable assessment fields.')
table([['Rule','Operational definition'],['Units and joins','Jira key identifies a source ticket; conversation_id provides exact joins. Compound tickets are split into named focal subproblems. Conversation metrics are deduplicated.'],['Outcome coding','Corrective action plus observed test/result supports verification; an executed alternative supports a workaround. Constraints and supplier explanations are separate. Remaining work and missing verification stay unresolved or insufficient.'],['Correction scope','Observed configuration and data corrections are distinguished from product code fixes. Financial remedies are outside the five-class functional outcome analysis. Pure additions do not enter the restoration denominator. Test-environment evidence does not establish production verification.'],['Message coding','Conservative chronological text rules are combined with targeted manual adjudication. Generic progress, gratitude and unrelated multi-issue confirmations are excluded from positive evidence. Role anomalies are flagged.'],['Missing and excluded data','Source duplicates and internal tasks are retained with exclusion reasons. Missing links, absent attachments and uncertain results are not filled with success or failure.'],['Population limit','The product-linked conversation rates cover the exact-linked eligible escalation cohort. The 3,573 unlinked support conversations are not assumed to be non-product issues, and no rate is extrapolated to them.'],['Observation limit','Records span the provided March-September 2026 export. Unequal follow-up, redaction, absent attachments, missing internal notes and unavailable KB revision history limit verification.'],['Review status','Classification uses automated text screening and targeted source checks. Independent dual-review validation has not been completed. Classification-based findings are preliminary; no inter-rater reliability estimate is available.']],[115,404])
h('Reconciliation')
p(f"276 source Jira records = 270 eligible + 4 duplicate + 2 internal. The split register has 305 rows; 297 enter the functional outcome analysis. Two financial-remedy subproblems are retained separately. Seven quantitative charts and a qualitative follow-up table summarize the defined cohort. Source-file SHA-256 values are retained in the workbook methodology.",sm)

c.save()
print('Client report saved; pages:',page)
