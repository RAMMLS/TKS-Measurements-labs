"""Add required OOXML future-function prefixes omitted by the XLSX exporter.

Authoring and calculation are performed by build_journal.mjs. This narrow
compatibility pass preserves values, styles and formula semantics.
"""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from lxml import etree as E

ROOT = Path(__file__).resolve().parents[1]
path = ROOT / 'report/Лабораторный журнал 1.3.xlsx'
NS = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
with ZipFile(path) as z:
    parts = {n: z.read(n) for n in z.namelist()}
for name in list(parts):
    if name.startswith('xl/worksheets/sheet') and name.endswith('.xml'):
        tree = E.fromstring(parts[name])
        for formula in tree.findall('.//s:f', NS):
            for fn in ['CHISQ.INV', 'T.INV']:
                if formula.text.startswith(fn + '('):
                    formula.text = '_xlfn.' + formula.text
        parts[name] = E.tostring(tree, encoding='UTF-8', xml_declaration=True)
tree = E.fromstring(parts['xl/workbook.xml'])
calc = tree.find('s:calcPr', NS)
if calc is None:
    calc = E.SubElement(tree, '{' + NS['s'] + '}calcPr')
calc.attrib.update({'calcMode': 'auto', 'fullCalcOnLoad': '1', 'forceFullCalc': '1'})
parts['xl/workbook.xml'] = E.tostring(tree, encoding='UTF-8', xml_declaration=True)
with ZipFile(path, 'w', ZIP_DEFLATED) as z:
    for name, data in parts.items():
        z.writestr(name, data)
print('OOXML future-function prefixes and recalculation settings finalized.')
