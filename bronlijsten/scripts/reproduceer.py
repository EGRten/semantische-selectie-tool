#!/usr/bin/env python3
"""Draai twee afzonderlijke extractieprocessen en vergelijk alle bytes."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

SCRIPT=Path(__file__).with_name('genereer.py')
def main():
 p=argparse.ArgumentParser();p.add_argument('--pdf-map',type=Path,required=True);a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='bronlijsten-reproductie-') as tmp:
  roots=[Path(tmp)/'run1',Path(tmp)/'run2']
  for root in roots:
   subprocess.run([sys.executable,str(SCRIPT),'--pdf-map',str(a.pdf_map),'--uitvoer',str(root)],check=True)
  one,two=roots
  files=sorted(p.relative_to(one) for p in one.rglob('*') if p.is_file())
  assert files==sorted(p.relative_to(two) for p in two.rglob('*') if p.is_file())
  assert all((one/path).read_bytes()==(two/path).read_bytes() for path in files)
  print(f'{len(files)} bestanden bytegelijk in twee afzonderlijke extractieprocessen')
if __name__=='__main__':main()
