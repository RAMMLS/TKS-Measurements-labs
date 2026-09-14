"""Record the immutable report reference and its editable body boundary."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
from lxml import etree
import json

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / 'sources/Лаба 1 Шакиров.docx'
ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
with ZipFile(source) as archive:
    inventory = {
        name: {'bytes': len(archive.read(name)), 'sha256': sha256(archive.read(name)).hexdigest(),
               'role': 'editable' if name == 'word/document.xml' else 'preserve'}
        for name in archive.namelist()
    }
    document = etree.fromstring(archive.read('word/document.xml'))
    body = document.find('w:body', ns)
    children = []
    for index, child in enumerate(body):
        text = ''.join(child.xpath('.//w:t/text()', namespaces=ns))
        children.append({'index': index, 'tag': etree.QName(child).localname, 'text': text[:160]})
    fields = document.xpath('//w:instrText/text()', namespaces=ns)
    controls = document.xpath('count(//w:sdt)', namespaces=ns)
    sections = document.xpath('//w:sectPr', namespaces=ns)
    evidence = {'source_sha256': sha256(source.read_bytes()).hexdigest(),
                'parts': inventory, 'body_children': children, 'fields': fields,
                'content_controls': int(controls),
                'sections': [etree.tostring(x, encoding='unicode') for x in sections]}
(ROOT / 'validation/template-inventory.json').write_text(json.dumps(evidence, ensure_ascii=False, indent=2))
print(json.dumps({k: evidence[k] for k in ('source_sha256', 'fields', 'content_controls')}, ensure_ascii=False))
print(json.dumps(children[:28], ensure_ascii=False, indent=2))
