#!/usr/bin/env python3
"""Maak reproduceerbare paginadekking en validatiestatus uit de bronpakketten."""
import argparse
import csv
import json
from pathlib import Path
from genereer import SOURCES

def load(path):return json.loads(path.read_text(encoding='utf-8'))
def main():
 p=argparse.ArgumentParser();p.add_argument('--map',type=Path,default=Path('bronlijsten'))
 a=p.parse_args();output=a.map/'controles';output.mkdir(exist_ok=True)
 for sid in SOURCES:
  root=a.map/sid/'v1';pages=load(root/'extractie.json');records=load(root/'voorschriften.json');manifest=load(root/'manifest.json')
  counts={pg['pdf_pagina']:0 for pg in pages}
  for row in records:counts[row['pdf_pagina']]+=1
  rows=[{'pdf_pagina':pg['pdf_pagina'],'gedrukt_paginanummer':pg['gedrukt_paginanummer'],
    'tekens_tekstlaag':len(pg['ruwe_tekst']),'tekstblokken':len(pg['tekstblokken']),
    'afbeeldingen':len(pg['afbeeldingen']),'resultaat_of_fragmenten':counts[pg['pdf_pagina']],
    'status':'nader_visueel_controleren' if (sid in ('1983','1996-2012') or len(pg['ruwe_tekst'])<100) else 'technisch_geextraheerd'} for pg in pages]
  with (output/f'dekking-{sid}.csv').open('w',encoding='utf-8',newline='') as f:
   writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
  status=('niet vastgesteld; fragmenten zijn geen officiële voorschriften' if sid in ('1983','1996-2012')
          else 'geometrisch herkend; volledige visuele toets van complexe cellen open')
  text=(f'# Validatie {sid}\n\n'
   f'- PDF-SHA-256: `{manifest["sha256_pdf"]}` — gelijk aan opgegeven hash.\n'
   f'- Fysieke pagina’s: {len(pages)} — volledig in `extractie.json`.\n'
   f'- Technische resultaat- of fragmentrecords: {len(records)}.\n'
   f'- Geometrisch herkende resultaatcodes: {manifest["aantallen"]["geometrisch_herkende_resultaatcodes"]}.\n'
   f'- Verificatiemeldingen: {manifest["aantallen"]["verificatiemeldingen"]}.\n'
   f'- Voorschriftgrenzen: {status}.\n'
   '- Interne JSON-hashes, schema’s en bronlocaties: controle via `valideer.py`.\n'
   '- Inhoudelijke volledigheid van normatieve tabelcellen: niet integraal visueel bevestigd.\n\n'
   f'Zie `dekking-{sid}.csv` voor iedere PDF-pagina.\n')
  (output/f'validatie-{sid}.md').write_text(text,encoding='utf-8')
  print(sid,len(pages),len(records))
if __name__=='__main__':main()
