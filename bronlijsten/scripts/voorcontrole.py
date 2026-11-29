#!/usr/bin/env python3
"""Controleer uitsluitend de vier opgegeven PDF-identiteiten en technische leesbaarheid."""
import argparse
import csv
from pathlib import Path
import fitz
from genereer import SOURCES, digest

def main():
 p=argparse.ArgumentParser()
 p.add_argument('--pdf-map',type=Path,required=True)
 p.add_argument('--uitvoer',type=Path,required=True)
 a=p.parse_args()
 rows=[]
 for sid,(name,expected,pages) in SOURCES.items():
  path=a.pdf_map/name
  if not path.is_file():raise FileNotFoundError(path)
  actual=digest(path)
  if actual!=expected:raise ValueError(f'{sid}: SHA-256 verschilt, verwerking gestopt')
  doc=fitz.open(path)
  if not doc.is_pdf or len(doc)!=pages:raise ValueError(f'{sid}: PDF of pagina-aantal wijkt af')
  lengths=[len(page.get_text()) for page in doc]
  images=sum(len(page.get_images(full=True)) for page in doc)
  rows.append({'bron_id':sid,'bestandsnaam':name,'sha256':actual,
   'bytes':path.stat().st_size,'pdf_paginas':len(doc),
   'paginas_met_tekstlaag':sum(n>0 for n in lengths),
   'paginas_met_minder_dan_100_tekens':';'.join(str(i+1) for i,n in enumerate(lengths) if n<100),
   'afbeeldingsverwijzingen':images,
   'leesbaarheid':'PDF opent en alle pagina’s zijn technisch leesbaar',
   'beperking':'Tekstlaag en afbeeldingstellingen bewijzen geen correcte tabelcelindeling.'})
 a.uitvoer.parent.mkdir(parents=True,exist_ok=True)
 with a.uitvoer.open('w',encoding='utf-8',newline='') as f:
  writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
  writer.writeheader();writer.writerows(rows)
 for row in rows:print(row)
if __name__=='__main__':main()
