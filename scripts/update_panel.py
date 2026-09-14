"""Append manually read, screenshot-grounded stand values to a series record."""
import argparse,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('series');p.add_argument('values');a=p.parse_args()
f=Path('measurements')/a.series/'panel-values.json';d=json.loads(f.read_text());d.update(json.loads(a.values));f.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
