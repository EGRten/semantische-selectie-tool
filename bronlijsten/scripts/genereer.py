#!/usr/bin/env python3
"""Deterministische, onafhankelijke PDF-extractie van vier versiegebonden bronpakketten."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import fitz
from extract_tables import extract

SOURCES = {
 '1983': ('Vernietigingslijst 1983.pdf', '9941712959c3d7df23db7fe6ef27219bc1bb55fec0073a1324a2bae04c49a29a', 25),
 '1996-2012': ('Selectielijst 1996 (2012).pdf', 'f8c265d61dfdb9fd97bc42fc83a1852287bbe8552979eae8e9090edd92ff1c2a', 120),
 '2017': ('Selectielijst 2017.pdf', '7398d4e499079ea6b988572fc6a80af33ff9e47cb6ae2f69ecc5a264741b7689', 101),
 '2020': ('Selectielijst 2020.pdf', 'c72c5ab1ab32fcb54466a9c3fad186eefbbf0c250f9fdada2c446e3c220b24bf', 113),
}
TABLE_PAGES = {'1983': range(4, 26), '1996-2012': range(18, 121), '2017': range(27, 68), '2020': range(26, 71)}

def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path, obj): path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
def box(vals): return [round(float(v), 2) for v in vals]

def generate_one(source_id, pdf_path, root):
 name, expected, expected_pages = SOURCES[source_id]
 actual = digest(pdf_path)
 if actual != expected: raise ValueError(f'{source_id}: SHA-256 verschilt: {actual} != {expected}; bron overgeslagen')
 doc = fitz.open(pdf_path)
 if len(doc) != expected_pages or not doc.is_pdf: raise ValueError(f'{source_id}: PDF-identiteit of pagina-aantal wijkt af')
 out = root / source_id / 'v1'; out.mkdir(parents=True, exist_ok=True)
 pages=[]; locations=[]; provisions=[]; structure=[]; determinations=[]; warnings=[]
 for idx,page in enumerate(doc):
  page_no=idx+1; raw=page.get_text('text', sort=False); blocks=[]
  for bi,b in enumerate(page.get_text('dict')['blocks']):
   if b['type'] != 0: continue
   lines=[]
   for line in b['lines']:
    spans=[{'tekst':s['text'],'bbox':box(s['bbox'])} for s in line['spans']]
    lines.append({'bbox':box(line['bbox']),'spans':spans})
   blocks.append({'id':f'p{page_no:03d}-b{bi:03d}','bbox':box(b['bbox']),'regels':lines})
  images=[{'xref':item[0], 'breedte':item[2], 'hoogte':item[3]} for item in page.get_images(full=True)]
  pages.append({'pdf_pagina':page_no,'gedrukt_paginanummer':None,'ruwe_tekst':raw,'tekstblokken':blocks,'afbeeldingen':images,'aantal_tekeningen':len(page.get_drawings())})
  locations.append({'record_id':f'pagina-{page_no:03d}','pdf_pagina':page_no,'gedrukt_paginanummer':None,'bbox':box(page.rect),'soort':'volledige_pagina'})
  if not raw.strip(): warnings.append({'pdf_pagina':page_no,'reden':'Geen bruikbare tekstlaag op deze pagina; visuele controle vereist.'})
  if source_id in ('1983','1996-2012'):
   # Behoud alle tekst van de niet betrouwbaar te segmenteren tabellen als bronpassage.
   kind='tabel_en_toelichting' if page_no in TABLE_PAGES[source_id] else 'inleiding_of_bepaling'
   determinations.append({'id':f'pagina-{page_no:03d}','type':kind,'pdf_pagina':page_no,'letterlijke_extracted_tekst':raw,
     'bronstatus':'aanvulling_1985' if source_id=='1983' and page_no==2 else 'hoofddocument',
     'afbakening':'pagina; afzonderlijke voorschriftgrenzen niet vastgesteld'})
   if page_no in TABLE_PAGES[source_id]:
    warnings.append({'pdf_pagina':page_no,'reden':'Gedeelde of doorlopende tabelcellen: voorschriftsegmentatie niet volledig visueel geverifieerd.'})
  elif source_id=='2020' and page_no>=88:
   determinations.append({'id':f'bijlage-pagina-{page_no:03d}','type':'bijlage_of_toelichting','pdf_pagina':page_no,'letterlijke_extracted_tekst':raw,'afbakening':'pagina'})
  else:
   determinations.append({'id':f'pagina-{page_no:03d}','type':'toelichting_of_bepaling','pdf_pagina':page_no,'letterlijke_extracted_tekst':raw,'afbakening':'pagina'})
 if source_id in ('2017','2020'):
  version='2017-upload' if source_id=='2017' else '2020'
  rows=extract(pdf_path,version)
  for index,row in enumerate(rows,1):
   code=row['code']; rid=f'resultaat-{index:04d}'
   fields={key:(value if value != '' else None) for key,value in row.items() if key not in ('pagina','bbox')}
   provisions.append({'id':rid,'officiele_code':code,'velden':fields,'pdf_pagina':row['pagina'],
    'bbox':box(row['bbox']),'extractiemethode':'geometrische_tabelrij',
    'verificatiestatus':'technisch_geextraheerd; visuele controle van complexe cellen vereist'})
   locations.append({'record_id':rid,'pdf_pagina':row['pagina'],'gedrukt_paginanummer':None,'bbox':box(row['bbox']),'soort':'resultaatrij'})
   if row['procestype'].strip():
    structure.append({'id':f'proces-{index:04d}','type':'procestype_fragment','officiele_nummering':row['procestype'],
      'letterlijke_naam':row['procesnaam'] or None,'pdf_pagina':row['pagina'],'bbox':box(row['bbox']),
      'relatie_resultaat_id':rid,'ouder_id':None})
 else:
  # Een ongesegmenteerde tabelcel wordt bewust niet tot een voorschrift verheven.
  for p in pages:
   if p['pdf_pagina'] not in TABLE_PAGES[source_id]: continue
   for block in p['tekstblokken']:
    text='\n'.join(''.join(s['tekst'] for s in line['spans']) for line in block['regels'])
    if not text.strip():continue
    rid=f"fragment-{p['pdf_pagina']:03d}-{block['id'].split('-')[-1]}"
    provisions.append({'id':rid,'officiele_code':None,'letterlijk_bronfragment':text,'pdf_pagina':p['pdf_pagina'],
      'bbox':block['bbox'],'extractiemethode':'tekstblok; geen voorschriftafgrenzing',
      'verificatiestatus':'niet als afzonderlijk voorschrift geverifieerd'})
    locations.append({'record_id':rid,'pdf_pagina':p['pdf_pagina'],'gedrukt_paginanummer':None,'bbox':block['bbox'],'soort':'tabel_of_tekstfragment'})
  for p in pages:
   for block in p['tekstblokken']:
    for line in block['regels']:
     text=''.join(s['tekst'] for s in line['spans']).strip()
     if re.match(r'^(?:Hoofdstuk\s+\d+|\d+(?:\.\d+)*\.?\s+\S)',text,re.I):
      structure.append({'id':f'kop-{len(structure)+1:05d}','type':'mogelijke_bronkop',
        'letterlijke_tekst':text,'pdf_pagina':p['pdf_pagina'],'bbox':line['bbox'],
        'ouder_id':None,'verificatiestatus':'automatisch herkend; hiërarchie niet vastgesteld'})
 metadata={'bron_id':source_id,'oorspronkelijke_bestandsnaam':name,'opgegeven_bestandsnaam':name,
   'sha256_pdf':actual,'bestandsgrootte_bytes':Path(pdf_path).stat().st_size,'pdf_paginas':len(doc),
   'titel_letterlijke_bronregel':next((x.strip() for x in pages[0]['ruwe_tekst'].splitlines() if 'SELECTIELIJST' in x.upper() or 'LIJST VAN VOOR VERNIETIGING' in x.upper()),None),
   'jaargang':source_id,'vaststelling_en_publicatie':pages[0]['ruwe_tekst'][:1200],
   'toepassingsbereik':None,
   'technische_extractieversie':'v1.0; PyMuPDF '+fitz.VersionBind,
   'bestanden':['structuur.json','voorschriften.json','bepalingen.json','bronlocaties.json','extractie.json','manifest.json']}
 if source_id=='1983': metadata['bronstatus_1985']={'pdf_pagina':2,'beschrijving':'Afzonderlijke vermelding van de aanvulling 1985 op hoofdstuk 3.7 Gezondheidszorg; zie letterlijke passage in bepalingen.json.'}
 if source_id=='2020':metadata['bijlage_8']={'status':'Paginabron behouden; exacte bijlagegrenzen nog te verifiëren','mogelijke_paginas':'zie bepalingen.json'}
 content={'bronlijst.json':metadata,'structuur.json':structure,'voorschriften.json':provisions,
  'bepalingen.json':determinations,'bronlocaties.json':locations,'extractie.json':pages}
 for file,obj in content.items():write(out/file,obj)
 manifest={'versie':'v1','bron_id':source_id,'sha256_pdf':actual,'extractiedatum':'2026-11-29',
  'scripts':['bronlijsten/scripts/genereer.py','bronlijsten/scripts/extract_tables.py'],
  'aantallen':{'pdf_paginas':len(pages),'resultaat_of_fragmentrecords':len(provisions),'geometrisch_herkende_resultaatcodes':sum(x.get('officiele_code') is not None for x in provisions),'structuurfragmenten':len(structure),'bronlocaties':len(locations),'verificatiemeldingen':len(warnings)},
  'validatiestatus':'technische extractie; inhoudelijke volledigheid en tabelsegmentatie niet volledig geverifieerd',
  'bekende_extractiebeperkingen':warnings,
  'bestanden_sha256':{file:digest(out/file) for file in content}}
 write(out/'manifest.json',manifest)
 return manifest

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--pdf-map',type=Path,required=True);ap.add_argument('--uitvoer',type=Path,required=True);a=ap.parse_args()
 for source_id,(name,_,_) in SOURCES.items():
  path=a.pdf_map/name
  if not path.is_file():raise FileNotFoundError(f'{source_id}: ontbreekt: {path}')
  result=generate_one(source_id,path,a.uitvoer)
  print(source_id,result['aantallen'])
if __name__=='__main__':main()
