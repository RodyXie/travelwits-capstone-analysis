"""Preserve full source text when the bundled artifact XLSX export traps in WASM.

The artifact builder authored and recalculated the workbook; both full export
and an unformatted full-source export failed with a WASM signature mismatch.
This fallback supplies the unavailable full-corpus XLSX serialization.
"""
import collections
import os
import re
import datetime as dt
import json
from pathlib import Path
from copy import copy
from zipfile import ZipFile, ZIP_DEFLATED
from xml.etree import ElementTree as ET
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.utils import get_column_letter
from openpyxl.workbook.properties import CalcProperties

PROJECT = Path(__file__).resolve().parents[2]
OUT = Path(os.environ.get('TRAVELWITS_OUTPUT_DIR', PROJECT / 'outputs')) / 'kb_gap_review'
d=json.loads((OUT/'analysis_data.json').read_text(encoding='utf-8'))
wb=Workbook();wb.remove(wb.active)
names=['Summary','Actions','Case Analysis','Ticket Register','Jira Evidence','KB Library','Read Me']
sheets={n:wb.create_sheet(n) for n in names}
NAVY='203A51';BLUE='26778B';INK='263746';GRAY='586B79';LIGHT='EEF3F6'
def xml_safe(value):
    if isinstance(value, str):
        return re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', lambda m: '\\u' + format(ord(m[0]), '04x'), value)
    return value

def source_value(cell,value):
    value = xml_safe(value)
    cell.value=value
    if isinstance(value,str):cell.data_type='s'
def stamp(s,maxr,maxc):
    s.sheet_view.showGridLines=False
    for row in s.iter_rows(min_row=1,max_row=maxr,max_col=maxc):
        for c in row:c.font=Font(name='Arial',size=10,color=INK);c.alignment=Alignment(vertical='center')
    for i in range(1,maxr+1):s.row_dimensions[i].height=23
def title(s,text):s['A2']=text;s['A2'].font=Font(name='Arial',size=15,bold=True,color=NAVY);s.row_dimensions[2].height=29
def header(s,row,cols):
    for c in s[row][:cols]:c.fill=PatternFill('solid',fgColor=NAVY);c.font=Font(name='Arial',size=10,bold=True,color='FFFFFF');c.alignment=Alignment(horizontal='center',vertical='center',wrap_text=True)
    s.row_dimensions[row].height=34
def grid(name,headers,rows,widths,height):
    s=sheets[name];stamp(s,len(rows)+4,len(headers));title(s,'All 276 Jira records' if name=='Ticket Register' else name)
    for j,h in enumerate(headers,1):s.cell(4,j,h)
    header(s,4,len(headers))
    for r,vals in enumerate(rows,5):
        for col,val in enumerate(vals,1):
            cell=s.cell(r,col);source_value(cell,val);cell.alignment=Alignment(vertical='top',wrap_text=True)
        s.row_dimensions[r].height=height
    for j,w in enumerate(widths,1):s.column_dimensions[get_column_letter(j)].width=w
    t=Table(displayName=name.replace(' ', '')+'Table',ref=f'A4:{get_column_letter(len(headers))}{len(rows)+4}')
    t.tableStyleInfo=TableStyleInfo(name='TableStyleMedium2',showRowStripes=True,showColumnStripes=False)
    s.add_table(t);s.freeze_panes='C5' if name!='Jira Evidence' else 'B5'
    return s
def date(t):return dt.datetime.fromisoformat(t.replace('Z','+00:00')).replace(tzinfo=None)
reg=grid('Ticket Register',['Source line','Jira key','Summary','Snapshot status','Source priority','Created (UTC)','Eligibility','Exclusion / cohort reason','Review level','KB disposition','Full-text signals','Contextually matched KB IDs','Finding','Ranked search candidates (not verdicts)','Signal evidence excerpt','Actions','Source reference','Conversation ID','Mapped prior-guidance case'],[[r['line'],r['key'],r['summary'],r['status'],r['priority'],date(r['created']),r['eligibility'],r['exclusion_reason'],r['review'],r['disposition'],r['signal'],r['kb_ids'],r['finding'],r['candidates'],r['evidence'],r['action'],r['source'],r['conversation'],r['historical_mapped']] for r in d['register']],[10,16,58,25,18,23,25,48,33,36,48,30,90,95,100,20,30,28,18],72)
for c in reg['F'][4:]:c.number_format='yyyy-mm-dd hh:mm'
reg.conditional_formatting.add('I5:I280',FormulaRule(formula=['ISNUMBER(SEARCH("Automated",I5))'],fill=PatternFill('solid',fgColor='FFF4D9'),font=Font(color='8A611A')))
reg.conditional_formatting.add('G5:G280',FormulaRule(formula=['ISNUMBER(SEARCH("Excluded",G5))'],fill=PatternFill('solid',fgColor='ECEFF1'),font=Font(color=GRAY)))
act=grid('Actions',['Action ID','Proposed priority','KB change','Current page IDs','Current article titles','Supporting Jira cases','Distinct cases in this action','Observed gap','Required change','Suggested accountable role','Acceptance test','KB source references'],[[a['id'],a['priority'],a['name'],'; '.join(a['kb_ids']),a['current_titles'],'; '.join(a['keys']),a['case_count'],a['gap'],a['change'],a['owner'],a['acceptance'],a['source']] for a in d['actions']],[13,18,56,44,82,67,15,100,110,42,100,90],128)
act.sheet_properties.tabColor=BLUE
act.conditional_formatting.add('B5:B19',FormulaRule(formula=['B5="P0"'],fill=PatternFill('solid',fgColor='F5E4E4'),font=Font(color='9A3E40',bold=True)))
cs=grid('Case Analysis',['Jira key','Primary classification','Summary','Snapshot status','Matched KB page IDs','Matched article titles','Ticket references','Finding','What KB cannot establish / replace','Action IDs','Verification required','Source references'],[[c['key'],c['group'],c['summary'],c['status'],'; '.join(c['kb_ids']),c['kb_titles'],c['refs'],c['finding'],c['boundary'],c['action'],c['verification'],c['source']] for c in d['cases']],[16,39,60,24,38,85,28,110,110,20,100,110],115)
cs.sheet_properties.tabColor=BLUE
ev=grid('Jira Evidence',['Jira key','Source line','Evidence ID','Created (UTC)','Original source text'],[[x[0],x[1],x[2],date(x[3]),x[4]] for x in d['evidence']],[16,13,18,24,180],72)
for c in ev['D'][4:]:c.number_format='yyyy-mm-dd hh:mm'
kb=grid('KB Library',['Source line','Page ID','Space','Article title','Parent title','Last modified (UTC)','Full supplied article text'],[[x[0],x[1],x[2],x[3],x[4],date(x[5]),x[6]] for x in d['kbindex']],[12,20,13,85,70,25,180],72)
for c in kb['F'][4:]:c.number_format='yyyy-mm-dd hh:mm'

rd=sheets['Read Me'];stamp(rd,55,4);title(rd,'Scope, definitions and sources');rd.sheet_properties.tabColor='8A98A5'
for col,w in zip('ABCD',[30,140,85,24]):rd.column_dimensions[col].width=w
rd['A4']='Topic';rd['B4']='Definition';header(rd,4,2)
methods=[['Prepared','23 November 2026. Client requirements from the 19 November meeting. These are historical exports, not refreshed live November tickets.'],*[[f'Review rule {i}',x] for i,x in enumerate(d['method'],1)],
 ['Navigation','Summary: counts and review coverage. Actions: page-level changes and acceptance tests. Case Analysis: 32 contextual cases. Ticket Register: all 276 records. Jira Evidence: all original descriptions and comments. KB Library: all supplied article text.'],
 ['Review levels','Automated full-text screening means rules and ranked retrieval, not a sufficiency verdict. Focused case analysis means a contextual finding with article and ticket references.'],
 ['Classification','Existing guidance documented: mapped current article plus contemporaneous reuse evidence. First-line guidance opportunity: future diagnostic/configuration improvement. Guidance plus technical work: both are needed. Technical or supplier work: remediation remains necessary. Customer evidence outstanding: a specific requested input is missing. IKB reference not identifiable: the procedure cannot be mapped.'],
 ['Counting','One primary class per case. A case can support several actions, so action-level case counts must not be summed as unique tickets. Selected cases are not a prevalence sample.'],
 ['Source text','Source cells retain complete text. Long cells show only an excerpt at the chosen row height. Expand the row or use the formula bar to read the entire value. Dates display UTC.'],
 ['References','L is the 1-based JSONL source line; C1 is the first Jira comment; D is the description. Redacted links and omitted attachments are not reconstructed.'],
 ['Identified 3/270 subset','CRUIS-2742, CRUIS-2662 and CRUIS-2713 have mapped remedies and explicit prior-guidance references. CRUIS-2717 records IKB reuse but the actual procedural page is unidentified. The subset is not an overall preventable-escalation rate.'],
 ['Review remaining','244 raw records have screening-only results, including 6 excluded records. Contextual adjudication of the other 238 eligible tickets is required before a complete cohort-wide avoidability estimate.'],
]
for r,vals in enumerate(methods,5):
    for c,v in enumerate(vals,1):rd.cell(r,c,v).alignment=Alignment(wrap_text=True,vertical='top')
    rd.row_dimensions[r].height=57
sr=len(methods)+7
for col,val in enumerate(['Source file','SHA-256','Bytes','Use'],1):rd.cell(sr,col,val)
header(rd,sr,4)
for r,x in enumerate(d['sources'],sr+1):
    vals=[x['filename'],x['sha256'],x['bytes'],'Meeting requirements' if x['filename'].endswith('.pdf') else 'Source export']
    for c,v in enumerate(vals,1):rd.cell(r,c,v).alignment=Alignment(wrap_text=True,vertical='top')
    rd.row_dimensions[r].height=45;rd.cell(r,3).number_format='#,##0'

s=sheets['Summary'];stamp(s,44,8);title(s,'Knowledge base gaps and product issue cases');s.sheet_properties.tabColor=NAVY
for col,w in [('A',48),('B',15),('C',4),('D',88),('E',12),('F',12),('G',12),('H',12)]:s.column_dimensions[col].width=w
s['A4']='Coverage measure';s['B4']='Count';header(s,4,2)
metrics=[
 ('Raw Jira records',"=COUNTA('Ticket Register'!$B$5:$B$280)",276),
 ('Eligible customer Jira tickets',"=COUNTIF('Ticket Register'!$G$5:$G$280,\"Eligible\")",270),
 ('Excluded duplicate records',"=COUNTIF('Ticket Register'!$G$5:$G$280,\"Excluded - duplicate\")",4),
 ('Excluded internal records',"=COUNTIF('Ticket Register'!$G$5:$G$280,\"Excluded - internal\")",2),
 ('Focused case analyses',"=COUNTA('Case Analysis'!$A$5:$A$36)",32),
 ('Screening-only raw records',"=COUNTIF('Ticket Register'!$I$5:$I$280,\"Automated full-text screening\")",244),
 ('Supplied KB/IKB pages',"=COUNTA('KB Library'!$B$5:$B$460)",456),
 ('Mapped prior-guidance cases',"=SUM('Ticket Register'!$S$5:$S$280)",3),
 ('Identified fraction of eligible cohort','=B12/B6',3/270),
 ('Proposed article/process actions',"=COUNTA(Actions!$A$5:$A$19)",15),
]
cache={}
for row,(label,f,val) in enumerate(metrics,5):s.cell(row,1,label);s.cell(row,2,f).number_format='#,##0';cache[f'B{row}']=val
s['B13'].number_format='0.0%'
s['D4']='Scope and interpretation';s['D4'].font=Font(name='Arial',size=11,bold=True,color=NAVY)
for cell,text in [
 ('D5','All 276 Jira descriptions/comments screened; all 456 supplied articles searched.'),
 ('D7','32 contextual case analyses. Other 244 raw records: screening and retrieval, not final article sufficiency judgments.'),
 ('D9','3/270 is an identified mapped prior-guidance subset. It is not the complete avoidable-escalation rate. One further IKB procedure is unidentified.'),
 ('D12','P0: current hotel confirmation, AI content provenance and traveler privacy.'),
 ('D14','Historical March-September exports. Requirements: 19 November client meeting.'),
]:s[cell]=text;s[cell].alignment=Alignment(vertical='top',wrap_text=True);s.row_dimensions[s[cell].row].height=40
s['A18']='Selected case classification';s['B18']='Cases';header(s,18,2)
groups=['Technical or supplier work','First-line guidance opportunity','Guidance plus technical work','Existing guidance documented','Customer evidence outstanding','IKB reference not identifiable']
for row,g in enumerate(groups,19):
    s.cell(row,1,g);s.cell(row,2,f'=COUNTIF(\'Case Analysis\'!$B$5:$B$36,A{row})');cache[f'B{row}']=sum(c['group']==g for c in d['cases'])
s['A27']='Proposed action priority';s['B27']='Actions';header(s,27,2)
for row,g in enumerate(['P0','P1','P2'],28):
    s.cell(row,1,g);s.cell(row,2,f'=COUNTIF(Actions!$B$5:$B$19,A{row})');cache[f'B{row}']=sum(a['priority']==g for a in d['actions'])
chart=BarChart();chart.type='col';chart.title='15 proposed actions by priority';chart.y_axis.title='Actions';chart.x_axis.title='Proposed priority';chart.y_axis.scaling.min=0;chart.y_axis.scaling.max=12;chart.y_axis.majorUnit=2;chart.add_data(Reference(s,min_col=2,min_row=27,max_row=30),titles_from_data=True);chart.set_categories(Reference(s,min_col=1,min_row=28,max_row=30));chart.height=9;chart.width=21
chart.series[0].graphicalProperties.solidFill=BLUE;chart.series[0].graphicalProperties.line.solidFill=BLUE
chart.dLbls=DataLabelList();chart.dLbls.showVal=True;chart.legend=None
s.add_chart(chart,'D18')
s['A33']='Selected cases are not a prevalence sample.';s['A33'].font=Font(name='Arial',size=10,italic=True,color=GRAY)
s['A35']='Open Actions for page edits and acceptance tests.';s['A36']='Open Case Analysis for classified evidence chains.'
wb.calculation=CalcProperties(calcId=191029,fullCalcOnLoad=True,forceFullCalc=True,calcMode='auto')
for sh in wb:
    sh.sheet_properties.pageSetUpPr.fitToPage=True
    sh.page_setup.orientation='landscape';sh.page_setup.paperSize=sh.PAPERSIZE_A3;sh.page_setup.fitToWidth=1;sh.page_setup.fitToHeight=0
wb.active=0
path=OUT/'TravelWits_KB_Gap_Review_EN.xlsx';wb.save(path)

# Cache independently calculated summary results, retaining Excel formulas.
ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
tmp=path.with_suffix('.cached.xlsx')
with ZipFile(path) as zin, ZipFile(tmp,'w',ZIP_DEFLATED) as zout:
    for member in zin.infolist():
        raw=zin.read(member.filename)
        if member.filename=='xl/worksheets/sheet1.xml':
            tree=ET.fromstring(raw)
            for cell in tree.findall('.//m:c',ns):
                address=cell.get('r')
                if address in cache:
                    v=cell.find('m:v',ns)
                    if v is None:v=ET.SubElement(cell,'{'+ns['m']+'}v')
                    v.text=str(cache[address])
            raw=ET.tostring(tree,encoding='utf-8',xml_declaration=True)
        zout.writestr(member,raw)
tmp.replace(path)

# Verify both source preservation and cached formula results after serialization.
vr=load_workbook(path,data_only=False);vc=load_workbook(path,data_only=True)
assert len(vr['Ticket Register'].tables)==1
assert vr['Ticket Register'].max_row==280 and vr['Case Analysis'].max_row==36
assert vr['Jira Evidence'].max_row==len(d['evidence'])+4
assert vr['KB Library'].max_row==460
for row,source in enumerate(d['evidence'],5):assert vr['Jira Evidence'].cell(row,5).value==xml_safe(source[4])
for row,source in enumerate(d['kbindex'],5):assert vr['KB Library'].cell(row,7).value==xml_safe(source[6])
for addr,val in cache.items():assert abs(vc['Summary'][addr].value-val)<1e-12
assert sum(vc['Summary'].cell(r,2).value for r in range(19,25))==32
assert sum(vc['Summary'].cell(r,2).value for r in range(28,31))==15
for sh in vr:
    for row in sh:
        for cell in row:
            assert cell.data_type!='e',(sh.title,cell.coordinate,cell.value)
print(json.dumps({'path':str(path),'sheet_counts':{sh.title:sh.max_row-4 for sh in vr if sh.title not in ['Summary','Read Me']},'summary_cache':cache,'source_text_preserved':True,'chart_count':len(vr['Summary']._charts)},indent=2))
