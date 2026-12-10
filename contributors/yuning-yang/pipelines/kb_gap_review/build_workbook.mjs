import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {Workbook,SpreadsheetFile} from '@oai/artifact-tool';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const out=path.join(process.env.TRAVELWITS_OUTPUT_DIR || path.join(root,'outputs'),'kb_gap_review');
if(process.argv.includes('--runtime-check')){
  const smoke=Workbook.create();const s=smoke.worksheets.add('Check');s.getRange('A1:B2').values=[['Item','Count'],['Cases',32]];
  const f=await SpreadsheetFile.exportXlsx(smoke);await f.save(path.join(out,'runtime_check.xlsx'));
  console.log('Minimal export passed');process.exit(0);
}

const data=JSON.parse(await fs.readFile(out+'/analysis_data.json','utf8'));
if(process.argv.includes('--data-check')){
  const x=Workbook.create();
  const a=x.worksheets.add('Evidence');a.getRange('A1').write([['Jira','Line','Evidence','Created','Text'],...data.evidence]);
  const b=x.worksheets.add('Library');b.getRange('A1').write([['Line','Page ID','Space','Title','Parent','Modified','Text'],...data.kbindex]);
  const f=await SpreadsheetFile.exportXlsx(x);await f.save(out+'/data_check.xlsx');
  console.log('Full source data export passed');process.exit(0);
}
const wb=Workbook.create();
const names=['Summary','Actions','Case Analysis','Ticket Register','Jira Evidence','KB Library','Read Me'];
const sheets=Object.fromEntries(names.map(n=>[n,wb.worksheets.add(n)]));
const navy='#203A51',blue='#26778B',gray='#586B79',light='#EEF3F6';
function col(i){let r='';for(i++;i;i=Math.floor((i-1)/26))r=String.fromCharCode(65+(i-1)%26)+r;return r;}
function safe(v){
 if(typeof v!=='string')return v;
 // XML 1.0 cannot represent these original source control characters.
 const text=v.replace(/[\x00-\x08\x0b\x0c\x0e-\x1f]/g,c=>'\\u'+c.charCodeAt(0).toString(16).padStart(4,'0'));
 return /^[=+@]/.test(text)?"'"+text:text;
}
function styleSheet(sheet,rows,cols){
  sheet.showGridLines=false;
  let r=sheet.getRangeByIndexes(0,0,rows,cols);
  r.format.font={name:'Arial',size:10,color:'#263746'};
  r.format.verticalAlignment='center';r.format.rowHeight=23;
}
function header(range){range.format.fill=navy;range.format.font={name:'Arial',size:10,bold:true,color:'#FFFFFF'};range.format.wrapText=true;range.format.horizontalAlignment='center';range.format.rowHeight=34;}
function title(s,text){s.getRange('A2').values=[[text]];s.getRange('A2').format.font={name:'Arial',size:15,bold:true,color:navy};s.getRange('A2').format.rowHeight=29;}
function grid(name,heads,rows,widths,rowHeight=66){
 const s=sheets[name];const n=rows.length;
 styleSheet(s,n+4,heads.length);title(s,name==='Ticket Register'?'All 276 Jira records':name);
 s.getRangeByIndexes(3,0,1,heads.length).values=[heads];
 if(n)s.getRangeByIndexes(4,0,n,heads.length).values=rows.map(row=>row.map(safe));
 header(s.getRangeByIndexes(3,0,1,heads.length));
 let body=s.getRangeByIndexes(4,0,n,heads.length);body.format.rowHeight=rowHeight;body.format.wrapText=true;body.format.verticalAlignment='top';
 widths.forEach((w,i)=>s.getRangeByIndexes(0,i,n+4,1).format.columnWidth=w);
 const t=s.tables.add(`A4:${col(heads.length-1)}${n+4}`,true,name.replaceAll(' ','')+'Table');t.style='TableStyleLight9';
 s.freezePanes.freezeRows(4);s.freezePanes.freezeColumns(name==='Jira Evidence'?1:2);
 return s;
}

const regHeads=['Source line','Jira key','Summary','Snapshot status','Source priority','Created (UTC)','Eligibility','Exclusion / cohort reason','Review level','KB disposition','Full-text signals','Contextually matched KB IDs','Finding','Ranked search candidates (not verdicts)','Signal evidence excerpt','Actions','Source reference','Conversation ID','Mapped prior-guidance case'];
const regRows=data.register.map(r=>[r.line,r.key,r.summary,r.status,r.priority,new Date(r.created),r.eligibility,r.exclusion_reason,r.review,r.disposition,r.signal,r.kb_ids,r.finding,r.candidates,r.evidence,r.action,r.source,r.conversation,r.historical_mapped]);
const reg=grid('Ticket Register',regHeads,regRows,[10,16,58,25,18,23,25,48,33,36,48,30,90,95,100,20,30,28,18],58);
reg.getRange('A5:A280').setNumberFormat('0');reg.getRange('F5:F280').setNumberFormat('yyyy-mm-dd hh:mm');reg.getRange('S5:S280').setNumberFormat('0');
reg.getRange('I5:I280').conditionalFormats.add('containsText',{text:'Automated',format:{fill:'#FFF4D9',font:{color:'#8A611A'}}});
reg.getRange('G5:G280').conditionalFormats.add('containsText',{text:'Excluded',format:{fill:'#ECEFF1',font:{color:gray}}});

const act=grid('Actions',['Action ID','Proposed priority','KB change','Current page IDs','Current article titles','Supporting Jira cases','Distinct cases in this action','Observed gap','Required change','Suggested accountable role','Acceptance test','KB source references'],data.actions.map(a=>[a.id,a.priority,a.name,a.kb_ids.join('; '),a.current_titles,a.keys.join('; '),a.case_count,a.gap,a.change,a.owner,a.acceptance,a.source]),[13,18,56,44,82,67,15,100,110,42,100,90],84);
act.tabColor=blue;act.getRange('G5:G19').setNumberFormat('0');
act.getRange('B5:B19').conditionalFormats.add('containsText',{text:'P0',format:{fill:'#F5E4E4',font:{color:'#9A3E40',bold:true}}});
const cases=grid('Case Analysis',['Jira key','Primary classification','Finding','Remaining work or uncertainty','Matched KB page IDs','Action IDs','Verification required','Summary','Snapshot status','Matched article titles','Ticket references','Source references'],data.cases.map(c=>[c.key,c.group,c.finding,c.boundary,c.kb_ids.join('; '),c.action,c.verification,c.summary,c.status,c.kb_titles,c.refs,c.source]),[16,35,95,95,35,18,90,60,24,85,28,110],84);
cases.tabColor=blue;
grid('Jira Evidence',['Jira key','Source line','Evidence ID','Created (UTC)','Original source text'],data.evidence.map(x=>[x[0],x[1],x[2],new Date(x[3]),x[4]]),[16,13,18,24,180],58);
sheets['Jira Evidence'].getRange(`D5:D${data.evidence.length+4}`).setNumberFormat('yyyy-mm-dd hh:mm');
grid('KB Library',['Source line','Page ID','Space','Article title','Parent title','Last modified (UTC)','Full supplied article text'],data.kbindex.map(x=>[x[0],x[1],x[2],x[3],x[4],new Date(x[5]),x[6]]),[12,20,13,85,70,25,180],58);
sheets['KB Library'].getRange('F5:F460').setNumberFormat('yyyy-mm-dd hh:mm');

const read=sheets['Read Me'];styleSheet(read,60,4);title(read,'Scope, definitions and sources');
read.tabColor='#8A98A5';read.getRange('A1:A60').format.columnWidth=30;read.getRange('B1:B60').format.columnWidth=140;read.getRange('C1:C60').format.columnWidth=85;read.getRange('D1:D60').format.columnWidth=18;
read.getRange('A4:B4').values=[['Topic','Definition']];header(read.getRange('A4:B4'));
const methods=[
 ['Prepared','23 November 2026. Requirements from the 19 November client meeting. Data are the supplied historical exports, not a refreshed live November dataset.'],
 ...data.method.map((m,i)=>['Review rule '+(i+1),m]),
 ['Navigation','Summary shows counts and review coverage. Actions contains proposed article changes. Case Analysis contains 32 contextual cases. Ticket Register preserves all 276 raw records. Jira Evidence and KB Library contain the original supplied text.'],
 ['Review levels','Automated full-text screening means rules and ranked retrieval only. Focused case analysis means a contextual finding with exact article/ticket references. Ranked candidates must not be treated as adequate answers or historical-use evidence.'],
 ['KB classes','Existing guidance documented: mapped current article plus contemporaneous reuse evidence. First-line guidance opportunity: a future diagnostic/configuration improvement. Guidance plus technical work: both are needed. Technical or supplier work: knowledge cannot remove the remediation. Customer evidence outstanding: a specific requested input is absent. IKB reference not identifiable: the procedure URL is redacted.'],
 ['Counting','Each focused case has one primary class. A case can support several article actions. Do not sum action-level case counts as unique issues. The case set is selected, not a prevalence sample.'],
 ['Source text','Evidence cells retain the supplied text. XML-incompatible control characters are displayed as literal \\uXXXX escapes; the original JSONL is authoritative. Expand long rows or use the formula bar to read complete values. Original text is separate from assessment wording. Dates display UTC.'],
 ['Article history','Last modified is snapshot metadata, not article creation date or a preserved historical version. Current articles modified after an incident cannot by themselves prove historical availability.'],
 ['Case references','L = 1-based JSONL source line. C1 = first Jira comment; D = ticket description. Redacted URLs/attachments are not reconstructed. Cases with multiple issues are assessed by the specified evidence, not by blanket thread outcome.'],
 ['Evidence for 3/270','CRUIS-2742, CRUIS-2662 and CRUIS-2713 have explicit prior-IKB references and a mapped configuration remedy. The denominator excludes four Duplicate-status records and two internal tasks. CRUIS-2717 has an IKB reference but no identified procedural page.'],
 ['Pending review','244 raw records are screening-only, including the 6 exclusions. The remaining eligible tickets require contextual adjudication before a complete cohort-wide avoidability rate can be reported.'],
];
read.getRangeByIndexes(4,0,methods.length,2).values=methods;
read.getRangeByIndexes(4,0,methods.length,2).format.wrapText=true;read.getRangeByIndexes(4,0,methods.length,2).format.rowHeight=57;read.getRangeByIndexes(4,0,methods.length,2).format.verticalAlignment='top';
const sr=methods.length+7;
read.getRangeByIndexes(sr,0,1,4).values=[['Source file','SHA-256','Bytes','Use']];header(read.getRangeByIndexes(sr,0,1,4));
read.getRangeByIndexes(sr+1,0,data.sources.length,4).values=data.sources.map(x=>[x.filename,x.sha256,x.bytes,x.filename.endsWith('.pdf')?'Meeting requirements':'Source export']);
read.getRangeByIndexes(sr+1,0,data.sources.length,4).format.rowHeight=44;read.getRangeByIndexes(sr+1,0,data.sources.length,4).format.wrapText=true;
read.getRangeByIndexes(sr+1,2,data.sources.length,1).setNumberFormat('#,##0');

const sum=sheets['Summary'];styleSheet(sum,44,8);sum.tabColor=navy;
sum.getRange('A1:A44').format.columnWidth=48;sum.getRange('B1:B44').format.columnWidth=15;sum.getRange('C1:C44').format.columnWidth=4;sum.getRange('D1:D44').format.columnWidth=88;
sum.getRange('E1:H44').format.columnWidth=12;
title(sum,'Knowledge base gaps and product issue cases');
sum.getRange('A4:B4').values=[['Coverage measure','Count']];header(sum.getRange('A4:B4'));
const measures=[['Raw Jira records',"=COUNTA('Ticket Register'!$B$5:$B$280)"],['Eligible customer Jira tickets',"=COUNTIF('Ticket Register'!$G$5:$G$280,\"Eligible\")"],['Excluded duplicate records',"=COUNTIF('Ticket Register'!$G$5:$G$280,\"Excluded - duplicate\")"],['Excluded internal records',"=COUNTIF('Ticket Register'!$G$5:$G$280,\"Excluded - internal\")"],['Focused case analyses',"=COUNTA('Case Analysis'!$A$5:$A$36)"],['Screening-only raw records',"=COUNTIF('Ticket Register'!$I$5:$I$280,\"Automated full-text screening\")"],['Supplied KB/IKB pages',"=COUNTA('KB Library'!$B$5:$B$460)"],['Mapped prior-guidance cases',"=SUM('Ticket Register'!$S$5:$S$280)"],['Identified fraction of eligible cohort','=B12/B6'],['Proposed article/process actions',"=COUNTA(Actions!$A$5:$A$19)"]];
measures.forEach(([label,formula],i)=>{let row=i+5;sum.getRange(`A${row}`).values=[[label]];sum.getRange(`B${row}`).formulas=[[formula]];});
sum.getRange('B5:B14').setNumberFormat('#,##0');sum.getRange('B13').setNumberFormat('0.0%');
sum.getRange('D4').values=[['Scope and interpretation']];sum.getRange('D4').format.font={name:'Arial',bold:true,size:11,color:navy};
const notes=[
 ['D5','All 276 Jira descriptions/comments screened; all 456 supplied articles searched.'],
 ['D7','32 contextual case analyses. The other 244 raw records have screening results and candidates, not final KB sufficiency decisions.'],
 ['D9','3/270 identifies mapped prior-guidance/configuration cases. It is not the complete avoidable-escalation rate. One further IKB reference cannot be mapped to its procedure.'],
 ['D12','P0: hotel confirmation, AI content provenance and traveler privacy.'],
 ['D14','Data: March-September exports. Client requirements: 19 November meeting.'],
];notes.forEach(([cell,value])=>{sum.getRange(cell).values=[[value]];sum.getRange(cell).format.wrapText=true;sum.getRange(cell).format.rowHeight=40;});
sum.getRange('A18:B18').values=[['Selected case classification','Cases']];header(sum.getRange('A18:B18'));
const groups=['Technical or supplier work','First-line guidance opportunity','Guidance plus technical work','Existing guidance documented','Customer evidence outstanding','IKB reference not identifiable'];
groups.forEach((g,i)=>{let row=i+19;sum.getRange(`A${row}`).values=[[g]];sum.getRange(`B${row}`).formulas=[['=COUNTIF(\'Case Analysis\'!$B$5:$B$36,A'+row+')']];});
sum.getRange('A27:B27').values=[['Proposed action priority','Actions']];header(sum.getRange('A27:B27'));
['P0','P1','P2'].forEach((p,i)=>{let row=i+28;sum.getRange(`A${row}`).values=[[p]];sum.getRange(`B${row}`).formulas=[['=COUNTIF(Actions!$B$5:$B$19,A'+row+')']];});
if(!process.argv.includes('--no-chart')){
const chart=sum.charts.add('bar',sum.getRange('A27:B30'));chart.title='15 proposed actions by priority';chart.setPosition('D18','H34');
if(!process.argv.includes('--simple-chart')){
chart.titleTextStyle.typeface='Arial';chart.titleTextStyle.fontSize=13;chart.series.items[0].fill=blue;
chart.legend={position:'bottom',textStyle:{typeface:'Arial',fontSize:10}};
chart.xAxis={axisType:'textAxis',textStyle:{typeface:'Arial',fontSize:10}};chart.yAxis={numberFormatCode:'0',numberFormatSourceLinked:false,textStyle:{typeface:'Arial',fontSize:10}};
}}
sum.getRange('A33').values=[['Selected cases are not a prevalence sample.']];sum.getRange('A33').format.font={name:'Arial',size:10,italic:true,color:gray};
sum.getRange('A35').values=[['Open Actions for page-level edits and acceptance tests.']];sum.getRange('A36').values=[['Open Case Analysis for the classified evidence chains.']];
await wb.recalculate();
const inspection=await wb.inspect({kind:'region',sheetId:'Summary',range:'A4:B30',maxChars:5500,tableMaxRows:30,tableMaxCols:2});
await fs.writeFile(out+'/workbook_inspection.json',inspection.ndjson??JSON.stringify(inspection,null,2));
if(process.argv.includes('--preview-only')){
for(const [sheetName,range,tag] of [['Summary','A1:H36','summary'],['Actions','A2:D8','actions'],['Case Analysis','A2:E8','cases'],['Ticket Register','A2:I9','register'],['Jira Evidence','A2:E6','evidence'],['KB Library','A2:G6','kb_library'],['Read Me','A2:B8','readme']]){
 const preview=await wb.render({sheetName,range,scale:1,format:'png'});await fs.writeFile(out+'/preview_'+tag+'.png',new Uint8Array(await preview.arrayBuffer()));
}console.log('Previews rendered');process.exit(0);
}
console.log('Exporting workbook');
const file=await SpreadsheetFile.exportXlsx(wb);await file.save(out+'/TravelWits_KB_Gap_Review_EN.xlsx');
console.log('Exported workbook');
if(!process.argv.includes('--skip-previews')){
for(const [sheetName,range,tag] of [['Summary','A1:H36','summary'],['Actions','A2:D8','actions'],['Case Analysis','A2:E8','cases'],['Ticket Register','A2:I9','register'],['Jira Evidence','A2:E6','evidence'],['KB Library','A2:G6','kb_library'],['Read Me','A2:B8','readme']]){
 const preview=await wb.render({sheetName,range,scale:1.4,format:'png'});await fs.writeFile(out+'/preview_'+tag+'.png',new Uint8Array(await preview.arrayBuffer()));
}
}
console.log(JSON.stringify({output:out+'/TravelWits_KB_Gap_Review_EN.xlsx',sheets:names,summary:sum.getRange('A5:B14').values}));
