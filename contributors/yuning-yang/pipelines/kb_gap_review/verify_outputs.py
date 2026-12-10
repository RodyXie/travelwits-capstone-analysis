import json
import os
import re
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from openpyxl import load_workbook
from pypdf import PdfReader

PROJECT = Path(__file__).resolve().parents[2]
OUT = Path(os.environ.get('TRAVELWITS_OUTPUT_DIR', PROJECT / 'outputs')) / 'kb_gap_review'
d=json.loads((OUT/'analysis_data.json').read_text(encoding='utf-8'))
path=OUT/'TravelWits_KB_Gap_Review_EN.xlsx'
f=load_workbook(path,data_only=False)
v=load_workbook(path,data_only=True)
assert f.sheetnames==['Summary','Actions','Case Analysis','Ticket Register','Jira Evidence','KB Library','Read Me']
assert f['Ticket Register'].max_row==280
assert f['Case Analysis'].max_row==36
assert f['Actions'].max_row==19
assert f['KB Library'].max_row==460
assert f['Jira Evidence'].max_row==2049
def normalized(s):
    return re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]',lambda m:'\\u'+format(ord(m[0]),'04x'),s)
escaped=[]
for row,src in enumerate(d['evidence'],5):
    actual=f['Jira Evidence'].cell(row,5).value or ''
    expected=normalized(src[4])
    if actual.startswith("'") and expected.startswith(('=','+','@')):actual=actual[1:]
    assert actual==expected,('Jira evidence',row)
    if expected!=src[4]:escaped.append('Jira Evidence!E'+str(row))
for row,src in enumerate(d['kbindex'],5):
    actual=f['KB Library'].cell(row,7).value or ''
    expected=normalized(src[6])
    if actual.startswith("'") and expected.startswith(('=','+','@')):actual=actual[1:]
    assert actual==expected,('KB',row)
    if expected!=src[6]:escaped.append('KB Library!G'+str(row))
expected={'B5':276,'B6':270,'B7':4,'B8':2,'B9':32,'B10':244,'B11':456,'B12':3,'B13':3/270,'B14':15,
          'B19':10,'B20':9,'B21':7,'B22':3,'B23':2,'B24':1,'B28':3,'B29':11,'B30':1}
for cell,val in expected.items():
    assert f['Summary'][cell].data_type=='f',(cell,'missing formula')
    assert isinstance(v['Summary'][cell].value,(int,float)),(cell,v['Summary'][cell].value)
    assert abs(v['Summary'][cell].value-val)<1e-10,(cell,v['Summary'][cell].value,val)
for s in f:
    for row in s:
        for c in row:assert c.data_type!='e',(s.title,c.coordinate,c.value)
for s in f:
    if s.title not in ['Summary','Read Me']:assert s.freeze_panes is not None
assert len(f['Summary']._charts)==1
with ZipFile(path) as z:
    chartname=next(n for n in z.namelist() if re.search(r'/chart[0-9]+\.xml$',n))
    chart=z.read(chartname).decode()
    assert 'A28:A30' in chart or '$A$28:$A$30' in chart
    assert 'B28:B30' in chart or '$B$28:$B$30' in chart
    assert '26778B' in chart.upper()
pdf=PdfReader(OUT/'TravelWits_KB_Gaps_and_Case_Analysis_EN.pdf')
assert len(pdf.pages)==7
text='\n'.join(p.extract_text() for p in pdf.pages)
flat=re.sub(r'\s+',' ',text)
assert '32 cases' in flat and '238' in flat and '270' in flat
assert '1.1%' not in flat
assert 'not a random sample' not in flat
assert 'Your assessment areas' not in text
assert all('A'+str(n).zfill(2) in text for n in range(1,16))
assert 'flight booking' not in next(c['finding'] for c in d['cases'] if c['key']=='CRUIS-2890')
report={'workbook_rows':{s.title:s.max_row for s in f},'all_2045_jira_text_cells_verified':True,'all_456_kb_text_cells_verified':True,
        'summary_formulas_and_caches_verified':len(expected),'native_chart_source_and_color_verified':True,'pdf_pages':7,
        'xml_control_characters_escaped_in_cells':escaped,'case_count':len(d['cases']),'actions':len(d['actions']),
        'raw_screening_count':len(d['register']),'contextual_review_count':32,'screening_only_count':244}
(OUT/'verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
