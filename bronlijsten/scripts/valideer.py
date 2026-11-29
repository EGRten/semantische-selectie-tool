#!/usr/bin/env python3
"""Controleer interne hashes, pagina's, ID's en bronlocaties van v1."""
import argparse
import hashlib
import json
from pathlib import Path
from genereer import SOURCES

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path): return json.loads(path.read_text(encoding='utf-8'))
def main():
 p=argparse.ArgumentParser();p.add_argument('--map',type=Path,default=Path('bronlijsten'));a=p.parse_args()
 for sid,(_,expected,pages) in SOURCES.items():
  root=a.map/sid/'v1';m=read(root/'manifest.json');assert m['sha256_pdf']==expected
  for name,h in m['bestanden_sha256'].items(): assert sha(root/name)==h,(sid,name)
  e=read(root/'extractie.json');v=read(root/'voorschriften.json');l=read(root/'bronlocaties.json')
  assert len(e)==pages and [x['pdf_pagina'] for x in e]==list(range(1,pages+1))
  ids=[x['id'] for x in v];assert len(ids)==len(set(ids))
  linked={x['record_id'] for x in l};assert set(ids)<=linked
  assert all(1<=x['pdf_pagina']<=pages for x in l)
  if sid in ('2017','2020'):
   codes=[x['officiele_code'] for x in v];assert len(codes)==len(set(codes)) and all(codes)
  else:assert all(x['officiele_code'] is None for x in v)
  print(f'{sid}: {pages} pagina’s, {len(v)} records/fragmenten, hashes en verwijzingen geldig')
if __name__=='__main__':main()
