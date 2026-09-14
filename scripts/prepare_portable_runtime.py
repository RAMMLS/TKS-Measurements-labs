"""Reconstruct original NI runtime files from the supplied MSI file tables.

Run after extracting the MSI/CAB and exporting File, Component, Directory via msidb.
This does not modify the supplied laboratory executable.
"""
from pathlib import Path
import csv
import shutil

ROOT = Path(__file__).resolve().parents[1]
EXTRACT = ROOT / '.runtime-extract'
PREFIX = ROOT / '.wine'
SHARED = PREFIX / 'drive_c/Program Files (x86)/National Instruments/Shared'
RUNTIME = SHARED / 'LabVIEW Run-Time/7.1'

def table(name):
    lines = (EXTRACT / f'{name}.idt').read_text(encoding='cp1252').splitlines()
    return list(csv.DictReader([lines[0], *lines[3:]], delimiter='\t'))

directories = {r['Directory']: r for r in table('Directory')}
components = {r['Component']: r for r in table('Component')}

def target_directory(key):
    if key == 'LV71RTEDIR':
        return RUNTIME
    if key == 'NISHAREDDIR':
        return SHARED
    row = directories.get(key)
    if not row:
        return None
    parent = target_directory(row['Directory_Parent'])
    if parent is None:
        return None
    name = row['DefaultDir'].split(':')[0].split('|')[-1]
    return parent / name if name != '.' else parent

copied = []
for row in table('File'):
    component = components[row['Component_']]
    dest_dir = target_directory(component['Directory_'])
    source = EXTRACT / 'cab' / row['File']
    if dest_dir is None or not source.is_file():
        continue
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / row['FileName'].split('|')[-1]
    shutil.copy2(source, dest)
    copied.append(str(dest.relative_to(PREFIX)))

shutil.copytree(ROOT / 'stand/Жданова/Lab', PREFIX / 'drive_c/Lab', dirs_exist_ok=True)
residue = EXTRACT / 'failed-install-residue'
residue.mkdir(exist_ok=True)
for pattern in ('*.dll', '*.ocx', '*.tlb', '*.ttf'):
    for source in ROOT.glob(pattern):
        shutil.move(source, residue / source.name)
print(f'Copied {len(copied)} original runtime files to {SHARED}')
(ROOT / 'validation/portable-runtime-files.txt').write_text('\n'.join(copied) + '\n')
