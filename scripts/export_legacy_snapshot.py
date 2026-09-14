"""Prepare a values-only compatibility copy; editable formulas remain in XLSX.

Legacy BIFF export in this LibreOffice build loses cached string-formula values.
The compatibility XLS is deliberately a numerical snapshot, not the source model.
"""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from lxml import etree as E

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / 'report/Лабораторный журнал 1.3.xlsx'
target = ROOT / 'validation/journal-legacy/Лабораторный журнал 1.3.xlsx'
target.parent.mkdir(exist_ok=True)
NS = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
with ZipFile(source) as z:
    parts = {n: z.read(n) for n in z.namelist()}
for name in list(parts):
    if name.startswith('xl/worksheets/sheet') and name.endswith('.xml'):
        tree = E.fromstring(parts[name])
        for cell in tree.findall('.//s:c', NS):
            formula = cell.find('s:f', NS)
            if formula is None:
                continue
            cell.remove(formula)
            if cell.get('t') == 'str':
                value = cell.find('s:v', NS)
                text = value.text
                cell.remove(value)
                cell.set('t', 'inlineStr')
                inline = E.SubElement(cell, '{' + NS['s'] + '}is')
                E.SubElement(inline, '{' + NS['s'] + '}t').text = text
        parts[name] = E.tostring(tree, encoding='UTF-8', xml_declaration=True)
with ZipFile(target, 'w', ZIP_DEFLATED) as z:
    for name, data in parts.items():
        z.writestr(name, data)
print(target)
