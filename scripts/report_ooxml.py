"""Report components copied from the user's DOCX, preserving other ZIP parts."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import re
from lxml import etree as E

NS = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
      'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
      'wp': 'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing',
      'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
      'pic': 'http://schemas.openxmlformats.org/drawingml/2006/picture'}
REFERENCE_HASH = '9b8c816abc1ec9bd10af6a9d8e0c60e0d8d447f94641e31c4ba984dc9c81aefe'


def w(tag, **attrs):
    el = E.Element('{'+NS['w']+'}'+tag)
    for key, value in attrs.items():
        el.set('{'+NS['w']+'}'+key, str(value))
    return el


class Report:
    def __init__(self, reference, *, lab_number='1.3', lab_title=None,
                 media_prefix='lab13'):
        self.reference = Path(reference)
        assert sha256(self.reference.read_bytes()).hexdigest() == REFERENCE_HASH
        with ZipFile(self.reference) as z:
            self.parts = {name: z.read(name) for name in z.namelist()}
        self.root = E.fromstring(self.parts['word/document.xml'])
        self.body = self.root.find('w:body', NS)
        self.body_properties = deepcopy(self.body[26].find('w:pPr', NS))
        self.heading_properties = deepcopy(self.body[24].find('w:pPr', NS))
        self.table_properties = deepcopy(self.body.findall('w:tbl', NS)[2].find('w:tblPr', NS))
        self.section = deepcopy(self.body.find('w:sectPr', NS))
        self.relations = E.fromstring(self.parts['word/_rels/document.xml.rels'])
        self.new_images = 0
        self.media_prefix = media_prefix
        text_nodes = self.body[10].findall('.//w:t', NS)
        assert len(text_nodes) == 5
        text_nodes[1].text = lab_number
        text_nodes[3].text = (lab_title or
                              'Стандартная обработка результатов прямых измерений '
                              'с многократными наблюдениями')
        for child in list(self.body)[24:]:
            self.body.remove(child)

    def paragraph(self, text='', *, bold=False, center=False, size=14, page_break=False, keep=False):
        p = w('p')
        pr = deepcopy(self.heading_properties if bold else self.body_properties)
        jc = pr.find('w:jc', NS)
        jc.set('{'+NS['w']+'}val', 'center' if center else 'left')
        if page_break:
            pr.append(w('pageBreakBefore'))
        if keep:
            pr.append(w('keepNext'))
        p.append(pr)
        chunks = re.split(r'(\*\*.*?\*\*)', text)
        for chunk in chunks:
            if not chunk:
                continue
            r = w('r')
            rp = w('rPr')
            rp.append(w('sz', val=size*2))
            rp.append(w('szCs', val=size*2))
            if bold or chunk.startswith('**'):
                rp.append(w('b'))
                rp.append(w('bCs'))
            r.append(rp)
            t = w('t')
            t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
            t.text = chunk[2:-2] if chunk.startswith('**') else chunk
            r.append(t)
            p.append(r)
        self.body.append(p)
        return p

    def heading(self, text, *, page_break=False):
        return self.paragraph(text, bold=True, center=True, page_break=page_break, keep=True)

    def table(self, rows, widths, *, header=True):
        """Widths in twips. Source's Table3 borders and 11-point numeric-table pattern."""
        tbl = w('tbl')
        pr = deepcopy(self.table_properties)
        pr.find('w:tblW', NS).set('{'+NS['w']+'}w', str(sum(widths)))
        tbl.append(pr)
        grid = w('tblGrid')
        for width in widths:
            grid.append(w('gridCol', w=width))
        tbl.append(grid)
        for i, row in enumerate(rows):
            tr = w('tr')
            trpr = w('trPr')
            trpr.append(w('cantSplit'))
            if i == 0 and header:
                trpr.append(w('tblHeader'))
            tr.append(trpr)
            for j, value in enumerate(row):
                tc = w('tc')
                tcpr = w('tcPr')
                tcpr.append(w('tcW', w=widths[j], type='dxa'))
                tcpr.append(w('vAlign', val='center'))
                tc.append(tcpr)
                p = self.paragraph(str(value), size=11, bold=(i == 0 and header),
                                   center=(j > 0 or (i == 0 and header)))
                ppr = p.find('w:pPr', NS)
                spacing = ppr.find('w:spacing', NS)
                spacing.set('{'+NS['w']+'}line', '240')
                spacing.set('{'+NS['w']+'}before', '40')
                spacing.set('{'+NS['w']+'}after', '40')
                self.body.remove(p)
                tc.append(p)
                tr.append(tc)
            tbl.append(tr)
        self.body.append(tbl)
        return tbl

    def image(self, path, width_cm, caption):
        from PIL import Image
        path = Path(path)
        self.new_images += 1
        num = self.new_images
        name = f'{self.media_prefix}-{num}.png'
        rid = f'rId{self.media_prefix.title().replace("-", "")}Image{num}'
        self.parts['word/media/'+name] = path.read_bytes()
        rel = E.SubElement(self.relations, '{http://schemas.openxmlformats.org/package/2006/relationships}Relationship')
        rel.set('Id', rid)
        rel.set('Type', NS['r']+'/image')
        rel.set('Target', 'media/'+name)
        with Image.open(path) as im:
            cx = int(width_cm * 360000)
            cy = int(cx * im.height / im.width)
        p = self.paragraph(center=True, keep=True)
        r = w('r')
        drawing = w('drawing')
        inline = E.fromstring(f'''<wp:inline xmlns:wp="{NS['wp']}" xmlns:a="{NS['a']}" xmlns:pic="{NS['pic']}" xmlns:r="{NS['r']}" distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{1000+num}" name="{name}"/><a:graphic><a:graphicData uri="{NS['pic']}"><pic:pic><pic:nvPicPr><pic:cNvPr id="0" name="{name}"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline>''')
        drawing.append(inline)
        r.append(drawing)
        p.append(r)
        self.paragraph(caption, center=True, size=11)

    def save(self, path):
        self.body.append(self.section)
        self.parts['word/document.xml'] = E.tostring(self.root, xml_declaration=True, encoding='UTF-8', standalone=True)
        if self.new_images:
            self.parts['word/_rels/document.xml.rels'] = E.tostring(self.relations, xml_declaration=True, encoding='UTF-8', standalone=True)
        with ZipFile(path, 'w', ZIP_DEFLATED) as out:
            for name, data in self.parts.items():
                out.writestr(name, data)
        return Path(path)
