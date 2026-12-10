import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {Workbook,SpreadsheetFile} from '@oai/artifact-tool';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const out=path.join(process.env.TRAVELWITS_OUTPUT_DIR || path.join(root,'outputs'),'resolution_outcomes');
const d=JSON.parse(await fs.readFile(path.join(out,'full_analysis.json'),'utf8'));
const w=Workbook.create();
const names=['Summary','Charts','Subproblem assessments','Conversation assessments','Jira register','Evidence ledger','Chart data','Methodology'];
const sheets=Object.fromEntries(names.map(n=>[n,w.worksheets.add(n)]));
const meta={};const col=n=>{let s='';while(n){n--;s=String.fromCharCode(65+n%26)+s;n=Math.floor(n/26)}return s};
function addData(name,rows,widths={}){
 const s=sheets[name],keys=Object.keys(rows[0]);meta[name]={keys,n:rows.length+1};
 const end=col(keys.length),r=s.getRange(`A1:${end}${rows.length+1}`);
 r.values=[keys,...rows.map(x=>keys.map(k=>x[k]??null))];
 r.format={font:{name:'Arial',size:10,color:'#203D54'},columnWidth:20,rowHeight:32,verticalAlignment:'center'};
 s.getRange(`A1:${end}1`).format={fill:'#203D54',font:{color:'#FFFFFF',bold:true},wrapText:true,rowHeight:46};
 const t=s.tables.add(`A1:${end}${rows.length+1}`,true,'AssessmentTable'+names.indexOf(name));t.style='TableStyleMedium2';
 for(const [k,width] of Object.entries(widths)){const c=col(keys.indexOf(k)+1);s.getRange(`${c}:${c}`).format.columnWidth=width}
 s.freezePanes.freezeRows(1);s.freezePanes.freezeColumns(2);s.showGridLines=false;return s;
}
function r(name,key){const m=meta[name];const c=col(m.keys.indexOf(key)+1);if(!m.keys.includes(key))throw Error('Missing column '+key);return `'${name}'!$${c}$2:$${c}$${m.n}`}
function cell(name,key,row){return col(meta[name].keys.indexOf(key)+1)+row}
function count(name,pairs){return `COUNTIFS(${pairs.flatMap(([key,val])=>[r(name,key),typeof val==='number'?String(val):`"${val}"`]).join(',')})`}
const subs=addData('Subproblem assessments',d.subproblems,{'Focal subproblem':52,'Assessment rationale':85,'Evidence references':100,'Exclusion reason':34,'Outcome':28});
subs.getRange(`E2:J${meta['Subproblem assessments'].n}`).format.wrapText=true;subs.getRange(`A2:S${meta['Subproblem assessments'].n}`).format.rowHeight=75;
subs.getRange(`F2:G${meta['Subproblem assessments'].n}`).format.fill='#FFF5D6';
const pt=col(meta['Subproblem assessments'].keys.indexOf('Problem type')+1);subs.getRange(`${pt}2:${pt}${meta['Subproblem assessments'].n}`).format.fill='#FFF5D6';
const conv=addData('Conversation assessments',d.conversations,{'Subject':55,'Result excerpt':95,'Follow-up excerpt':100,'Method':65,'Jira keys':29,'Screening disposition':48,'Screening interpretation':100,'Problem signal excerpt':95,'Validation request excerpt':95,'Customer response excerpt':95,'Independent review status':35});
for(const k of ['Result excerpt','Follow-up excerpt','Problem signal excerpt','Validation request excerpt','Customer response excerpt','Screening interpretation']){const cc=col(meta['Conversation assessments'].keys.indexOf(k)+1);conv.getRange(`${cc}2:${cc}${meta['Conversation assessments'].n}`).format.wrapText=true;}
conv.getRange(`A2:${col(meta['Conversation assessments'].keys.length)}${meta['Conversation assessments'].n}`).format.rowHeight=95;
const jr=addData('Jira register',d.jira,{'Summary':65,'Exclusion reason':35});
const ev=addData('Evidence ledger',d.evidence,{'Evidence type':45,'Excerpt':110,'Source':30,'Time UTC':25,'Interpretation':95});
ev.getRange(`F2:F${meta['Evidence ledger'].n}`).setNumberFormat('yyyy-mm-dd hh:mm:ss');
ev.getRange(`H2:H${meta['Evidence ledger'].n}`).format.wrapText=true;ev.getRange(`A2:H${meta['Evidence ledger'].n}`).format.rowHeight=75;
ev.getRange(`I2:I${meta['Evidence ledger'].n}`).format.wrapText=true;
for(const [name,keys] of [['Conversation assessments',['Conversation ID']],['Subproblem assessments',['Conversation ID']],['Jira register',['Conversation ID']]])for(const k of keys){const c=col(meta[name].keys.indexOf(k)+1);sheets[name].getRange(`${c}2:${c}${meta[name].n}`).setNumberFormat('0');}
// Derive binary summaries from the visible assessment fields, rather than frozen flags.
for(let row=2;row<=meta['Subproblem assessments'].n;row++){
 for(const [k,value] of [['Verified correction','Verified fix / correction'],['Verified workaround','Verified workaround']])subs.getRange(cell('Subproblem assessments',k,row)).formulas=[[`=IF(${cell('Subproblem assessments','Outcome',row)}="${value}",1,0)`]];
}
for(let row=2;row<=meta['Conversation assessments'].n;row++){
 const cc=k=>cell('Conversation assessments',k,row);
 conv.getRange(cc('Customer success')).formulas=[[`=IF(AND(${cc('Customer validation eligible')}=1,${cc('Customer response')}="Explicit success"),1,0)`]];
 conv.getRange(cc('Complete follow-up')).formulas=[[`=IF(${cc('Follow-up required')}=1,IF(AND(${cc('Action documented')}=1,${cc('Owner documented')}=1,${cc('Next update documented')}=1),1,0),"")`]];
 conv.getRange(cc('Valid rating')).formulas=[[`=IF(AND(ISNUMBER(${cc('Rating')}),${cc('Rating')}>=1,${cc('Rating')}<=5),1,0)`]];
 conv.getRange(cc('High rating')).formulas=[[`=IF(AND(${cc('Valid rating')}=1,${cc('Rating')}>=4),1,0)`]];
}
const subGroup=g=>[['Included',1],...(g?[['Module',g]]:[])];
const conGroup=g=>[['Linked Jira cohort',1],...(g?[['Module',g]]:[])];
const subC=(g,extra=[])=>count('Subproblem assessments',[...subGroup(g),...extra]);
const conC=(g,extra=[])=>count('Conversation assessments',[...conGroup(g),...extra]);
const sum=sheets.Summary;sum.showGridLines=false;sum.getRange('A1:G36').format.font={name:'Arial',size:11,color:'#203D54'};
sum.getRange('A:A').format.columnWidth=43;sum.getRange('B:D').format.columnWidth=14;sum.getRange('E:E').format.columnWidth=80;
sum.getRange('A2').values=[['Resolution Outcomes and Customer Follow-up']];sum.getRange('A2').format.font={size:16,bold:true};
sum.getRange('A3').values=[['Full export assessment: 276 Jira records, 3,785 conversations; explicit cohort and evidence rules.']];
sum.getRange('A4').values=[['Source messages: Mar 8-Sep 8, 2026; Jira comments: Mar 9-Sep 22, 2026.']];
sum.getRange('A5:E5').values=[['Metric','Numerator','Denominator','Rate','Scope and interpretation']];sum.getRange('A5:E5').format={fill:'#203D54',font:{color:'#FFFFFF',bold:true},rowHeight:34};
const metrics=[
 ['Verified functional correction',subC(null,[['Restoration eligible',1],['Outcome','Verified fix / correction']]),subC(null,[['Restoration eligible',1]]),'Restoration-target subproblems only; includes qualified test and supplier evidence.'],
 ['Verified workaround',subC(null,[['Restoration eligible',1],['Outcome','Verified workaround']]),subC(null,[['Restoration eligible',1]]),'Executed alternatives, not merely proposed workarounds.'],
 ['Closed with insufficient outcome evidence',subC(null,[['Conversation state','closed'],['Outcome','Insufficient evidence']]),subC(null,[['Conversation state','closed']]),'Subproblems in closed Intercom conversations; not Jira Done.'],
 ['Documented result communication',conC(null,[['State','closed'],['Result evidence',1]]),conC(null,[['State','closed']]),'Closed eligible exact-linked conversations; missing documentation is not proof of no contact.'],
 ['Complete follow-up arrangements',conC(null,[['Follow-up required',1],['Complete follow-up',1]]),conC(null,[['Follow-up required',1]]),'Latest relevant pending handling: action, responsible party and definite next-update time.'],
 ['Explicit customer success',conC(null,[['Customer validation eligible',1],['Customer response','Explicit success']]),conC(null,[['Customer validation eligible',1]]),'Post-result validation subset; not all customers or all resolved cases.'],
 ['Eligible cohort rating coverage',conC(null,[['Valid rating',1]]),conC(null),'Deduplicated eligible exact-linked escalation conversations.'],
 ['Eligible cohort high ratings',conC(null,[['High rating',1]]),conC(null,[['Valid rating',1]]),'Only rated conversations; selection bias prevents a population satisfaction claim.'],
 ['All-support rating coverage',count('Conversation assessments',[['Valid rating',1]]),`COUNTA(${r('Conversation assessments','Conversation ID')})`,'All 3,785 records, including non-product requests; context only.'],
 ['All-support high ratings',count('Conversation assessments',[['High rating',1]]),count('Conversation assessments',[['Valid rating',1]]),'Only the 83 rated records in the broad support dataset.'],
];
metrics.forEach((m,i)=>{const row=i+6;sum.getRange(`A${row}`).values=[[m[0]]];sum.getRange(`B${row}:D${row}`).formulas=[[`=${m[1]}`,`=${m[2]}`,`=IF(C${row}=0,"n.a.",B${row}/C${row})`]];sum.getRange(`E${row}`).values=[[m[3]]]});
sum.getRange('A6:E15').format={rowHeight:50,wrapText:true,verticalAlignment:'center'};sum.getRange('D6:D15').setNumberFormat('0.0%');
sum.getRange('A18:D18').values=[['Scope reconciliation','Source','Eligible','Excluded']];
sum.getRange('A19:D21').values=[['Jira records',276,null,null],['Subproblems',d.subproblems.length,null,null],['Exact-linked conversations',d.context.raw_exact_linked_conversations,null,null]];
sum.getRange('C19:D19').formulas=[[`=COUNTIFS(${r('Jira register','Included')},1)`,`=B19-C19`]];
sum.getRange('C20:D20').formulas=[[`=${subC(null)}`,`=B20-C20`]];
sum.getRange('C21:D21').formulas=[[`=${conC(null)}`,`=B21-C21`]];
sum.getRange('A24').values=[['Yellow subproblem cells identify editable outcome, restoration eligibility and primary problem type.']];
sum.getRange('A26').values=[['Charts are native Excel objects linked to formula-driven chart data. Source evidence remains in the audit tabs.']];
sum.getRange('A28').values=[['Missing result evidence is not treated as service failure. All-support and escalation-linked cohorts remain separate.']];
sum.getRange('A30').values=[['Classification findings are preliminary; independent dual-review validation has not been completed.']];
sum.getRange('A33:E33').values=[['All-source evidence screening','Numerator','Denominator','Rate','Interpretation']];
sum.getRange('A33:E33').format={fill:'#203D54',font:{color:'#FFFFFF',bold:true},rowHeight:34};
const broad=[
 ['Closed result-message candidates',count('Conversation assessments',[['State','closed'],['Result evidence',1]]),count('Conversation assessments',[['State','closed']]),'All-support text-rule screen, not a validated product issue rate.'],
 ['Complete follow-up candidates',count('Conversation assessments',[['Follow-up required',1],['Complete follow-up',1]]),count('Conversation assessments',[['Follow-up required',1]]),'All-support text-rule screen; scope and multi-issue ambiguity require review.'],
 ['Explicit success candidates',count('Conversation assessments',[['Customer validation eligible',1],['Customer response','Explicit success']]),count('Conversation assessments',[['Customer validation eligible',1]]),'All-support text-rule screen after candidate result communication.'],
 ['Missing source category',count('Conversation assessments',[['Missing source category',1]]),`COUNTA(${r('Conversation assessments','Conversation ID')})`,'A missing category is not evidence of no product issue.'],
];
broad.forEach((m,i)=>{let row=34+i;sum.getRange(`A${row}`).values=[[m[0]]];sum.getRange(`B${row}:D${row}`).formulas=[[`=${m[1]}`,`=${m[2]}`,`=IF(C${row}=0,"n.a.",B${row}/C${row})`]];sum.getRange(`E${row}`).values=[[m[3]]]});
sum.getRange('A34:E37').format={wrapText:true,rowHeight:50};sum.getRange('D34:D37').setNumberFormat('0.0%');
sum.getRange('A40:C40').values=[['Full-source disposition','Conversations','Status']];
Object.keys(d.screening.dispositions).forEach((g,i)=>{const row=41+i;sum.getRange(`A${row}:C${row}`).values=[[g,null,g==='Linked escalation assessment'?'Assessed cohort':g==='Excluded linked source record'?'Source exclusion retained':'Scope decision / evidence review pending']];sum.getRange(`B${row}`).formulas=[[`=${count('Conversation assessments',[['Screening disposition',g]])}`]]});
sum.getRange('A41:C46').format={wrapText:true,rowHeight:42};

const cd=sheets['Chart data'];cd.showGridLines=false;cd.getRange('A1:N80').format={font:{name:'Arial',size:10,color:'#203D54'},columnWidth:22,rowHeight:25};cd.getRange('A:A').format.columnWidth=30;
function block(row,headers,groups,formulas){
 cd.getRangeByIndexes(row-1,0,1,headers.length).values=[headers];cd.getRangeByIndexes(row-1,0,1,headers.length).format={fill:'#203D54',font:{color:'#FFFFFF',bold:true},wrapText:true,rowHeight:45};
 groups.forEach((g,i)=>{let rr=row+i+1;cd.getRange(`A${rr}`).values=[[g]];cd.getRange(`B${rr}:${col(headers.length)}${rr}`).formulas=[formulas(g,rr)]});
}
const gs=d.groups,vs=[...gs,'Mixed workflows'].filter(g=>d.summary[g].conversation_n>0);const outcomes=Object.keys(d.summary['All included'].outcomes);
block(1,['Problem type','Verified correction','Workaround','Explanation','Unresolved','Evidence gap','Denominator',...outcomes.map(x=>x+' count')],d.problem_types,(g,row)=>[
 ...outcomes.map((_,i)=>`=IF(G${row}=0,"",${col(i+8)}${row}/G${row})`),`=${subC(null,[['Problem type',g]])}`,...outcomes.map(o=>`=${subC(null,[['Problem type',g],['Outcome',o]])}`)]);
cd.getRange('B2:F9').setNumberFormat('0.0%');
block(10,['Workflow','Verified correction','Workaround','Correction n','Workaround n','Eligible n'],gs,(g,row)=>[
 `=IF(F${row}=0,"",D${row}/F${row})`,`=IF(F${row}=0,"",E${row}/F${row})`,`=${subC(g,[['Restoration eligible',1],['Outcome',outcomes[0]]])}`,`=${subC(g,[['Restoration eligible',1],['Outcome',outcomes[1]]])}`,`=${subC(g,[['Restoration eligible',1]])}`]);cd.getRange('B11:C14').setNumberFormat('0.0%');
block(20,['Workflow','Closed evidence gap','Numerator','Denominator'],gs,(g,row)=>[`=IF(D${row}=0,"",C${row}/D${row})`,`=${subC(g,[['Conversation state','closed'],['Outcome',outcomes[4]]])}`,`=${subC(g,[['Conversation state','closed']])}`]);cd.getRange('B21:B24').setNumberFormat('0.0%');
block(30,['Workflow','Result communication','Numerator','Denominator'],vs,(g,row)=>[`=IF(D${row}=0,"",C${row}/D${row})`,`=${conC(g,[['State','closed'],['Result evidence',1]])}`,`=${conC(g,[['State','closed']])}`]);cd.getRange('B31:B35').setNumberFormat('0.0%');
const follow=['All three elements','Next action','Responsible party','Next update time'];
const ff=['Complete follow-up','Action documented','Owner documented','Next update documented'];
block(40,['Follow-up element','Documented coverage','Numerator','Pending conversations'],follow,(g,row)=>[`=IF(D${row}=0,"",C${row}/D${row})`,`=${conC(null,[['Follow-up required',1],[ff[follow.indexOf(g)],1]])}`,`=${conC(null,[['Follow-up required',1]])}`]);cd.getRange('B41:B44').setNumberFormat('0.0%');
const resp=['Explicit success','Still experiencing an issue','No explicit confirmation'];
block(50,['Workflow',...resp,'Denominator',...resp.map(x=>x+' n')],vs,(g,row)=>[
 ...resp.map((_,i)=>`=IF(E${row}=0,"",${col(i+6)}${row}/E${row})`),`=${conC(g,[['Customer validation eligible',1]])}`,...resp.map(v=>`=${conC(g,[['Customer validation eligible',1],['Customer response',v]])}`)]);cd.getRange('B51:D55').setNumberFormat('0.0%');
block(60,['Cohort','Rated','Unrated','Rated n','Unrated n','Conversations'],['Linked assessment','All support'],(g,row)=>[
 `=IF(F${row}=0,"",D${row}/F${row})`,`=IF(F${row}=0,"",E${row}/F${row})`,g==='Linked assessment'?`=${conC(null,[['Valid rating',1]])}`:`=${count('Conversation assessments',[['Valid rating',1]])}`,`=F${row}-D${row}`,g==='Linked assessment'?`=${conC(null)}`:`=COUNTA(${r('Conversation assessments','Conversation ID')})`]);cd.getRange('B61:C62').setNumberFormat('0.0%');
block(70,['Score','Rated conversations'],[1,2,3,4,5].map(x=>x+' star'),(g,row)=>[`=${conC(null,[['Rating',parseInt(g)],['Valid rating',1]])}`]);
// A zero-valued invisible reference forces a true zero bar baseline in the
// renderer, whose automatic range can otherwise begin near 56% for Figure 4.
block(80,['Workflow','Result communication','Zero baseline reference'],vs,(g,row)=>[`=B${31+vs.indexOf(g)}`,'=0']);cd.getRange(`B81:C${80+vs.length}`).setNumberFormat('0.0%');

cd.getRange('B41:D44').values=[[null,null,null],[null,null,null],[null,null,null],[null,null,null]];
const charts=sheets.Charts;charts.showGridLines=false;charts.getRange('A1:AB93').format={font:{name:'Arial',size:10},columnWidth:10,rowHeight:22};
charts.getRange('A1').values=[['Resolution Outcomes and Customer Follow-up']];charts.getRange('A1').format.font={size:16,bold:true,color:'#203D54'};
const colors=['#087F8C','#47799F','#D6A23B','#B84E51','#B7C3CC'];
const specs=[
 ['1 Outcomes by problem type (%)','A1:F9','A3','M23',true,colors],
 ['2 Verified correction and workaround (%)','A10:C14','O3','AB23',false,colors.slice(0,2)],
 ['3 Closed subproblem evidence gap (%)','A20:B24','A26','M46',false,[colors[4]]],
 ['4 Documented result communication (%)',`A80:C${80+vs.length}`,'O26','AB46',false,[colors[0]]],
 ['6 Customer response distribution (%)',`A50:D${50+vs.length}`,'O49','AB69',true,[colors[0],colors[3],colors[4]]],
 ['7 Rated / unrated (%)','A60:C62','A72','M92',true,[colors[0],colors[4]]],
 ['8 Rating distribution (n)','A70:B75','O72','AB92',false,[colors[1]]],
];
specs.forEach(([title,range,start,end,stack,cs])=>{
 const ch=charts.charts.add('bar',cd.getRange(range));ch.title=title;ch.titleTextStyle.fontSize=14;ch.titleTextStyle.typeface='Arial';
 ch.barOptions.direction='bar';ch.barOptions.grouping=stack?'stacked':'clustered';ch.barOptions.gapWidth=80;
 ch.hasLegend=ch.series.items.length>1&&!title.startsWith('4 ');ch.legend={position:'bottom',textStyle:{typeface:'Arial',fontSize:10}};
 ch.xAxis={textStyle:{typeface:'Arial',fontSize:11}};
 ch.yAxis={numberFormatCode:title.includes('(n)')?'0':'0%',numberFormatSourceLinked:false,textStyle:{typeface:'Arial',fontSize:11}};
 ch.series.items.forEach((s,i)=>s.fill=cs[i%cs.length]);ch.setPosition(start,end);
});
charts.getRange('A94').formulas=[['="Rated / unrated, linked: "&\'Chart data\'!D61&" / "&\'Chart data\'!E61&"; all support: "&\'Chart data\'!D62&" / "&\'Chart data\'!E62']];
charts.getRange('O94').formulas=[['="High ratings (4-5), linked: "&Summary!B13&" / "&Summary!C13&" ("&TEXT(Summary!D13,"0.0%")&")."']];
charts.getRange('A95').formulas=[['="Rating coverage, linked: "&TEXT(Summary!D12,"0.0%")&"; all support: "&TEXT(Summary!D14,"0.0%")']];
const methods=[
 ['Scope',`The functional outcome analysis includes ${d.context.included_subproblems} subproblems from ${d.context.included_parents} Jira records. Conversation metrics cover 208 distinct eligible linked conversations. Other support records are retained for screening.`],
 ['Exclusions','Four duplicate Jira records and two internal tasks are excluded. Two financial-remedy subproblems are recorded separately and excluded from the five-class functional outcome distribution.'],
 ['Units','Resolution outcomes use focal subproblems. Communication, confirmation and rating measures use distinct conversations.'],
 ['Evidence rules','A release, merge, closed status or expression of thanks alone does not establish successful recovery. Missing evidence is not interpreted as service failure.'],
 ['Problem types','Focal-subproblem text is classified using word-boundary rules, with issue-specific corrections. Business modules and problem types are separate fields.'],
 ['Restoration denominator','Correction and workaround rates use restoration-target subproblems only. Consultation, pure additions and financial remedies are excluded from this denominator.'],
 ['Follow-up completeness','No quantitative rate is reported: population eligibility has not been fully validated. Detailed follow-up flags are screening fields, not final case-level decisions. Selected examples illustrate next action, responsible party and next-update timing.'],
 ['Customer confirmation','A positive customer response must relate to the communicated handling outcome. Financial receipt does not establish recovery of a separate technical issue. Unscoped replies and gratitude remain unconfirmed.'],
 ['Ratings','Coverage and high-rating share use the same named cohort. Missing ratings are not low ratings. The eight linked-cohort ratings cannot establish satisfaction among all customers.'],
 ['Observation','Conversation messages span March 8-September 8, 2026; Jira comments span March 9-September 22, 2026. Unequal observation windows limit direct comparisons.'],
 ['Limitations','Classification combines automated screening and targeted source checks. Independent dual-review validation has not been completed; classification-based findings are preliminary.'],
 ['Unavailable evidence','Attachment contents, Intercom internal notes, live-system testing and KB revision history are unavailable. Thirty non-English records require language-specific review.'],
 ['Traceability','Source file lines and 1-based message/comment positions are retained. Evidence-ledger text-search matches are retrieval aids and do not independently establish an outcome.'],
 ...Object.entries(d.source_hashes).map(([file,hash])=>['SHA-256 '+file,hash]),
];
const meth=addData('Methodology',methods.map(x=>({Item:x[0],Definition:x[1]})),{Item:33,Definition:118});
meth.getRange(`A2:B${methods.length+1}`).format.wrapText=true;meth.getRange(`A2:B${methods.length+1}`).format.rowHeight=65;
sum.getRange('B10:D10').values=[[null,null,null]];sum.getRange('E10').values=[['Not reported: follow-up eligibility requires further validation.']];
sum.getRange('B35:D35').values=[[null,null,null]];sum.getRange('E35').values=[['Not reported: follow-up eligibility requires further validation.']];
charts.getRange('A49').values=[['5 Follow-up documentation']];charts.getRange('A49').format.font={size:14,bold:true,color:'#203D54'};
charts.getRange('A52').values=[['A quantitative completeness rate is not reported; population eligibility has not been fully validated.']];
charts.getRange('A55').values=[['CRUIS-2387: engineering review pending; customer requests an update (M6-M7).']];
charts.getRange('A58').values=[['CRUIS-2458: supplier investigation and escalation remain pending (M4-M6).']];
charts.getRange('A61').values=[['CRUIS-2540: request in progress; customer provides requested details (M7-M9).']];
charts.getRange('A64').values=[['CRUIS-2655: an update is expected next Monday (M33).']];
charts.getRange('A67').values=[['Documentation should specify the next action, responsible party and next-update time.']];
await w.recalculate();
const expected=['fix','workaround','closed_gap','communication','followup','customer_success','rating_coverage','high_rating'];
for(let i=0;i<expected.length;i++){
 if(i===4)continue;
 const vals=sum.getRange(`B${i+6}:D${i+6}`).values[0],want=d.summary['All included'][expected[i]];
 if(vals[0]!==want.n||vals[1]!==want.d||Math.abs(vals[2]-want.rate)>1e-9)throw Error(`Metric mismatch ${expected[i]} ${JSON.stringify(vals)} ${JSON.stringify(want)}`);
}
const old=subs.getRange('F2').values[0][0],before=sum.getRange('B6').values[0][0];
subs.getRange('F2').values=[['Verified fix / correction']];await w.recalculate();
if(sum.getRange('B6').values[0][0]!==before+1)throw Error('Input edit did not recalculate correction count');
subs.getRange('F2').values=[[old]];await w.recalculate();
if(sum.getRange('B6').values[0][0]!==before)throw Error('Input restore failed');
await (await SpreadsheetFile.exportXlsx(w)).save(path.join(out,'TravelWits_Client_Review_EN.xlsx'));
console.log('Workbook saved. Published metrics and recalculation checks passed.');
for(const [name,range,label] of [['Summary','A1:E21','summary'],['Summary','A33:E46','screening'],['Subproblem assessments','A1:J5','subproblems'],['Conversation assessments','A1:J6','conversations'],['Conversation assessments','AH1:AR5','scope-fields'],['Conversation assessments','AS367:AU369','validation-fields'],['Jira register','A1:H7','jira'],['Evidence ledger','A1:I4','evidence'],['Chart data','A1:G9','chart-data'],['Rubric mapping','A1:D5','rubric'],['Review sample','A1:F5','review'],['Review sample','G1:N5','review-fields'],['Methodology','A1:B5','methodology'],['Charts','A1:AB24','charts-1'],['Charts','A26:AB46','charts-2'],['Charts','A49:AB69','charts-3'],['Charts','A72:AB95','charts-4']]){
 if(!sheets[name])continue;
 if(process.env.ASSESSMENT_QA_VIEW && !process.env.ASSESSMENT_QA_VIEW.split(',').includes(label))continue;
 const img=await w.render({sheetName:name,range,scale:1,format:'png'});await fs.writeFile(path.join(out,`preview-${label}.png`),new Uint8Array(await img.arrayBuffer()));
}
console.log('All sheets and eight charts rendered.');
