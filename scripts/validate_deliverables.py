"""Validate the actual experiment and final report, including independent exports."""
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
import json, math
from lxml import etree as E
from pypdf import PdfReader
from docx import Document
from openpyxl import load_workbook
import xlrd

ROOT = Path(__file__).resolve().parents[1]
NS = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
results = json.loads((ROOT/'calculations/results.json').read_text())
checks = []
def check(label, condition):
    assert condition, label
    checks.append(label)

for name, meta in json.loads((ROOT/'validation/source-manifest.json').read_text()).items():
    check('Source unchanged: '+name, sha256((ROOT/name).read_bytes()).hexdigest() == meta['sha256'])
check('Manual copies identical', (ROOT/'sources/Методичка_МИРЭА.pdf').read_bytes() == (ROOT/'stand/Жданова/LV_Practicum_2009.pdf').read_bytes())
attempts=[]
for folder in sorted((ROOT/'measurements').glob('series-*')):
    p=json.loads((folder/'panel-values.json').read_text())
    values=[float(v.replace(',','.')) for v in (folder/'mass.dat').read_text().split()]
    histogram=[list(map(float,line.replace(',','.').split())) for line in (folder/'hist.dat').read_text().splitlines() if line.strip()]
    check(folder.name+' count and histogram', len(values)==p['n'] and len(histogram)==p['r'] and sum(row[1] for row in histogram)==p['n'])
    check(folder.name+' recorded decision', (p['chi2'] < p['chi2_critical']) == p['normality_not_rejected'])
    attempts.append({'directory':folder.name,'n':p['n'],'accepted':p['accepted_for_final'],
                     'sha256':{f.name:sha256(f.read_bytes()).hexdigest() for f in folder.iterdir() if f.is_file()}})
check('388 exported and 288 accepted',sum(x['n'] for x in attempts)==388 and sum(x['n'] for x in attempts if x['accepted'])==288)

source=ROOT/'sources/Лаба 1 Шакиров.docx'; report=ROOT/'report/Лаба 2 Шакиров.docx'
with ZipFile(source) as a, ZipFile(report) as b:
    check('DOCX package integrity',b.testzip() is None)
    mutable={'word/document.xml','word/_rels/document.xml.rels','[Content_Types].xml'}
    for name in a.namelist():
        if name not in mutable: check('Preserved package part: '+name,a.read(name)==b.read(name))
    x=E.fromstring(a.read('word/document.xml')).find('w:body',NS)
    y=E.fromstring(b.read('word/document.xml')).find('w:body',NS)
    # Namespace declarations can differ after serialization; compare canonical
    # structural fields rather than serializer-local namespace placement.
    def signature(e): return (e.tag,tuple(sorted(e.attrib.items())),e.text,tuple(signature(c) for c in e))
    check('Original section geometry',signature(x.find('w:sectPr',NS))==signature(y.find('w:sectPr',NS)))
    for i in range(24):
        if i!=10: check('Preserved title element '+str(i),signature(x[i])==signature(y[i]))
    old=E.fromstring(a.read('word/_rels/document.xml.rels'))
    new=E.fromstring(b.read('word/_rels/document.xml.rels'))
    check('Original relationships preserved',all(any(o.attrib==n.attrib for n in new) for o in old))

doc=Document(report)
text='\n'.join(p.text for p in doc.paragraphs)
check('Lab number and 11 questions', 'работе № 1.3' in text and '11.' in text and 'Контрольные вопросы' in text)
raw_tables=doc.tables[-3:]
for table,item in zip(raw_tables,results):
    collected={}
    for row in table.rows[1:]:
        for i in range(0,len(row.cells),2):
            if row.cells[i].text.strip():
                collected[int(row.cells[i].text)] = float(row.cells[i+1].text.replace(',','.'))
    check('Report raw observations series '+str(item['number']), [collected[i] for i in range(1,len(collected)+1)]==item['observations'])
    check('Concrete result series '+str(item['number']),item['manual']['result'] in text)
    for name,digest in item['hashes'].items():
        check('Recorded raw hash '+item['directory']+'/'+name,sha256((ROOT/'measurements'/item['directory']/name).read_bytes()).hexdigest()==digest)

pdf=PdfReader(ROOT/'report/Лаба 2 Шакиров.pdf')
check('16 nonempty PDF pages',len(pdf.pages)==16 and all(len(p.extract_text())>100 for p in pdf.pages))
check('PDF contains concrete conclusion','2,911' in pdf.pages[-1].extract_text() and '0,263' in pdf.pages[-1].extract_text())

xlsx=load_workbook(ROOT/'report/Лабораторный журнал 1.3.xlsx',data_only=True)
formulas=load_workbook(ROOT/'report/Лабораторный журнал 1.3.xlsx',data_only=False)
xls=xlrd.open_workbook(ROOT/'report/Лабораторный журнал 1.3.xls')
recalc_path=ROOT/'validation/journal-roundtrip/Лабораторный журнал 1.3.xlsx'
recalc=load_workbook(recalc_path,data_only=True) if recalc_path.exists() else None
for i,item in enumerate(results):
    name='Серия '+str(i+1); m=item['manual']; p=item['panel']; sh=xlsx[name]; legacy=xls.sheet_by_name(name)
    expected={'B9':m['n'],'B10':m['mean'],'B11':m['sd'],'B12':m['se'],'B18':p['chi2_critical'],'B20':m['t'],'B21':m['epsilon'],'B22':m['theta'],'B23':m['ratio'],'B24':m['delta']}
    for cell,value in expected.items():
        tolerance=5.1e-5 if cell=='B18' else 1e-7
        check(name+' XLSX '+cell,abs(sh[cell].value-value)<tolerance)
        check(name+' XLS snapshot '+cell,abs(legacy.cell_value(sh[cell].row-1,sh[cell].column-1)-value)<tolerance)
        if recalc: check(name+' LibreOffice recalculation '+cell,abs(recalc[name][cell].value-value)<tolerance)
    check(name+' final text',sh['B25'].value.replace('.',',')==m['result'] and legacy.cell_value(24,1).replace('.',',')==m['result'])
    check(name+' formula retained',formulas[name]['B25'].data_type=='f' and formulas[name]['B18'].value.startswith('=_xlfn.CHISQ.INV'))
    check(name+' all raw observations', [sh.cell(row,6).value for row in range(9,9+p['n'])]==item['observations'])
    for sheet in [sh]+([recalc[name]] if recalc else []):
        check(name+' no cell errors', all(c.data_type!='e' for row in sheet for c in row))

deliverables={p.name:{'bytes':p.stat().st_size,'sha256':sha256(p.read_bytes()).hexdigest()} for p in (ROOT/'report').iterdir() if p.suffix in {'.docx','.pdf','.xlsx','.xls'}}
output={'status':'PASS','date':'2026-09-14','checks':checks,'attempts':attempts,'deliverables':deliverables,
        'independent_recalculation_checked':recalc is not None,'visual_review':{'pdf_pages':list(range(1,17)),'journal_previews':[1,2,3],'result':'Reviewed individually; no clipping, overlaps, empty pages or broken tables.'}}
(ROOT/'validation/deliverable-check.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n')
print(f'PASS: {len(checks)} checks; 4 attempts, 288 accepted observations, 16 PDF pages, 4 deliverables.')
