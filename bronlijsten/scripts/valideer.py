#!/usr/bin/env python3
"""Controleer interne hashes, pagina's, ID's en bronlocaties van v1."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import fitz
from jsonschema import Draft202012Validator
from genereer import SOURCES

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path): return json.loads(path.read_text(encoding='utf-8'))
def main():
 p=argparse.ArgumentParser();p.add_argument('--map',type=Path,default=Path('bronlijsten'))
 p.add_argument('--pdf-map',type=Path,help='Controleer ook alle woorden van de 2017/2020-tabelrijen tegen de originele PDF')
 p.add_argument('--pdf-1996',type=Path,help='Controleer de definitieve 1996/2012-extractie rechtstreeks tegen de PDF')
 p.add_argument('--pdf-2017',type=Path,help='Controleer de definitieve 2017-extractie rechtstreeks tegen de PDF')
 p.add_argument('--pdf-2020',type=Path,help='Controleer de definitieve 2020-extractie rechtstreeks tegen de PDF')
 a=p.parse_args()
 for sid,(_,expected,pages) in SOURCES.items():
  root=a.map/sid/'v1';m=read(root/'manifest.json');assert m['sha256_pdf']==expected
  if sid=='1983' and m.get('status')=='definitieve_machineleesbare_bronrepresentatie':
   for name,h in m['bestanden_sha256'].items(): assert sha(root/name)==h,(sid,name)
   b=read(root/'bronlijst.json');v=read(root/'voorschriften.json');p=read(root/'bepalingen.json')
   assert b['pdf_paginas']==25 and len(b['letterlijke_paginaextractie'])==25
   assert [x['pdf_pagina'] for x in b['letterlijke_paginaextractie']]==list(range(1,26))
   assert len(v)==m['aantallen']['categorieen']==94
   rows=[row for category in v for row in category['tabelrijen']]
   assert len(rows)==m['aantallen']['gestructureerde_tabelrijen']==232
   assert sum(row['vernietigingstermijn_letterlijk'] is not None for row in rows)==206
   assert sum(category['bronstatus']=='aanvulling_1985' for category in v)==4
   assert all(category['bronlocatie']['pdf_paginas'] for category in v)
   assert all(row['bronlocatie']['pdf_paginas'] for row in rows)
   assert any(item['id']=='aanvullingsbeschikking-1985' for item in p)
   if a.pdf_map:
    name,_,_=SOURCES[sid];pdf=a.pdf_map/name
    assert sha(pdf)==expected,(sid,'pdf-hash')
    doc=fitz.open(pdf);assert len(doc)==25
    assert all(doc[i].get_text('text',sort=False)==row['letterlijke_extractie']
               for i,row in enumerate(b['letterlijke_paginaextractie'])),(sid,'paginadekking')
   print(f'{sid}: 25 pagina’s, 94 categorieën, 232 tabelrijen en hashes geldig')
   continue
  if sid=='1996-2012' and m.get('validatiestatus')=='definitieve_machineleesbare_bronrepresentatie_met_geregistreerde_onzekerheden':
   for name,h in m['bestanden_sha256'].items(): assert sha(root/name)==h,(sid,name)
   b=read(root/'bronlijst.json');v=read(root/'voorschriften.json');provisions=read(root/'bepalingen.json')
   assert b['sha256_pdf']==expected and b['pdf_paginas']==pages==120
   page_rows=b['letterlijke_paginaextractie']
   assert [x['pdf_pagina'] for x in page_rows]==list(range(1,121))
   assert len(v)==m['aantallen']['categorieen']
   ids=[x['id'] for x in v];assert len(ids)==len(set(ids))
   assert all(x['bronlocatie']['pdf_paginas'] and x['categorie_letterlijk'] for x in v)
   rows=[r for category in v for r in category['tabelrijen']]
   assert len(rows)==m['aantallen']['afzonderlijke_voorschriften']
   assert len({r['id'] for r in rows})==len(rows)
   assert all(r['termijn_letterlijk'] and r['waardering'] in ('bewaren','vernietigen') for r in rows)
   assert all(r['bronlocatie']['pdf_paginas'] and r['termijn_bronlocatie']['regels'] for r in rows)
   assert sum(r['waardering']=='bewaren' for r in rows)==m['aantallen']['waardering_bewaren']
   assert sum(r['waardering']=='vernietigen' for r in rows)==m['aantallen']['waardering_vernietigen']
   assert sum(r['segmentatiestatus']!='visueel_gecontroleerd' for r in rows)==m['aantallen']['onzekere_rijafbakeningen']
   assert sum('onafgebakend_fragment' in x for x in v)==m['aantallen']['onafgebakende_bronfragmenten']
   assert all(1<=page<=120 for x in v for page in x['bronlocatie']['pdf_paginas'])
   assert all(1<=page<=120 for x in provisions for page in x['bronlocatie'].get('pdf_paginas',[x['pdf_pagina']]))
   if a.pdf_1996:
    assert sha(a.pdf_1996)==expected,(sid,'pdf-hash')
    doc=fitz.open(a.pdf_1996);assert len(doc)==120
    assert all(doc[i].get_text('text',sort=False)==page_rows[i]['letterlijke_extractie'] for i in range(120)),(sid,'paginadekking')
   print(f'{sid}: 120 pagina’s, {len(v)} categorieën, {len(rows)} tabelrijen en hashes geldig')
   continue
  if sid=='2017' and m.get('script')=='bronlijsten/scripts/extract_2017_definitief.py':
   schema_root=Path(__file__).resolve().parents[1]/'schemas'
   for name in ('bronlijst','structuur','voorschriften','bepalingen','bronlocaties','extractie','manifest'):
    schema_name='bronpakket' if name=='bronlijst' else name
    Draft202012Validator(read(schema_root/f'{schema_name}.schema.json')).validate(read(root/f'{name}.json'))
   for name,h in m['bestanden_sha256'].items():assert sha(root/name)==h,(sid,name)
   b=read(root/'bronlijst.json');e=read(root/'extractie.json');v=read(root/'voorschriften.json')
   l=read(root/'bronlocaties.json');s=read(root/'structuur.json')
   assert len(e)==len(b['letterlijke_paginaextractie'])==pages==101
   assert [x['pdf_pagina'] for x in e]==list(range(1,102))
   assert all(e[i]['ruwe_tekst']==b['letterlijke_paginaextractie'][i]['letterlijke_extractie'] for i in range(101))
   assert len(v)==m['aantallen']['resultaattypen'] and len({x['officiele_code'] for x in v})==len(v)
   assert len([x for x in s if x['type']=='procestype'])==m['aantallen']['procestypen']
   assert {x['id'] for x in v}.issubset({x['record_id'] for x in l})
   assert all(x['bron_id']=='2017' and 27<=x['pdf_pagina']<=40 and x['velden']['nr']==x['officiele_code'] for x in v)
   if a.pdf_2017 or a.pdf_map:
    name,_,_=SOURCES[sid];pdf=a.pdf_2017 or a.pdf_map/name
    assert sha(pdf)==expected and len(fitz.open(pdf))==pages
    doc=fitz.open(pdf)
    assert all(doc[i].get_text('text',sort=False)==e[i]['ruwe_tekst'] for i in range(101))
    for row in v:
     p=doc[row['pdf_pagina']-1];b=row['bbox']
     words=Counter(w[4] for w in p.get_text('words') if b[0]<=w[0]<b[2] and b[1]<=w[1]<b[3])
     record=Counter(re.findall(r'\S+',' '.join(value or '' for value in row['velden'].values())))
     assert words==record,(sid,row['officiele_code'],'tabelwoorden')
   print(f'{sid}: 101 pagina’s, {len(v)} resultaattypen, bronlocaties en hashes geldig')
   continue
  if sid=='2020' and m.get('script')=='bronlijsten/scripts/extract_2020_definitief.py':
   schema_root=Path(__file__).resolve().parents[1]/'schemas'
   for name in ('bronlijst','structuur','voorschriften','bepalingen','bronlocaties','extractie','manifest'):
    schema_name='bronpakket' if name=='bronlijst' else name
    Draft202012Validator(read(schema_root/f'{schema_name}.schema.json')).validate(read(root/f'{name}.json'))
   for name,h in m['bestanden_sha256'].items():assert sha(root/name)==h,(sid,name)
   b=read(root/'bronlijst.json');e=read(root/'extractie.json');v=read(root/'voorschriften.json')
   l=read(root/'bronlocaties.json');s=read(root/'structuur.json');provisions=read(root/'bepalingen.json')
   assert len(e)==len(b['letterlijke_paginaextractie'])==pages==113
   assert [x['pdf_pagina'] for x in e]==list(range(1,114))
   assert all(e[i]['ruwe_tekst']==b['letterlijke_paginaextractie'][i]['letterlijke_extractie'] for i in range(113))
   assert len(v)==m['aantallen']['resultaattypen'] and len({x['officiele_code'] for x in v})==len(v)
   assert len({x['id'] for x in v})==len(v)
   assert len([x for x in s if x['type']=='procestype'])==m['aantallen']['procestypen']
   assert {x['id'] for x in v}.issubset({x['record_id'] for x in l})
   assert all(x['bron_id']=='2020' and 26<=x['pdf_pagina']<=40 and x['velden']['nr']==x['officiele_code'] for x in v)
   assert all(1<=x['pdf_pagina']<=113 for x in provisions)
   if a.pdf_2020 or a.pdf_map:
    name,_,_=SOURCES[sid];pdf=a.pdf_2020 or a.pdf_map/name
    assert sha(pdf)==expected and len(fitz.open(pdf))==pages
    doc=fitz.open(pdf)
    assert all(doc[i].get_text('text',sort=False)==e[i]['ruwe_tekst'] for i in range(113))
    for row in v:
     p=doc[row['pdf_pagina']-1];b=row['bbox']
     words=Counter(w[4] for w in p.get_text('words') if b[0]<=w[0]<b[2] and b[1]<=w[1]<b[3])
     record=Counter(re.findall(r'\S+',' '.join(value or '' for value in row['velden'].values())))
     assert words==record,(sid,row['officiele_code'],'tabelwoorden')
   print(f'{sid}: 113 pagina’s, {len(v)} resultaattypen, bronlocaties en hashes geldig')
   continue
  schema_root=Path(__file__).resolve().parents[1]/'schemas'
  for name in ('bronlijst','structuur','voorschriften','bepalingen','bronlocaties','extractie','manifest'):
   schema_name='bronpakket' if name=='bronlijst' else name
   validator=Draft202012Validator(read(schema_root/f'{schema_name}.schema.json'))
   validator.validate(read(root/f'{name}.json'))
  for name,h in m['bestanden_sha256'].items(): assert sha(root/name)==h,(sid,name)
  e=read(root/'extractie.json');v=read(root/'voorschriften.json');l=read(root/'bronlocaties.json')
  assert len(e)==pages and [x['pdf_pagina'] for x in e]==list(range(1,pages+1))
  for page in e:
   for image in page['afbeeldingen']:
    image_file=image['bestand']
    assert image_file in m['bestanden_sha256']
    assert sha(root/image_file)==image['sha256']
  ids=[x['id'] for x in v];assert len(ids)==len(set(ids))
  linked={x['record_id'] for x in l};assert set(ids)<=linked
  assert all(1<=x['pdf_pagina']<=pages for x in l)
  if sid in ('2017','2020'):
   codes=[x['officiele_code'] for x in v];assert len(codes)==len(set(codes)) and all(codes)
  else:assert all(x['officiele_code'] is None for x in v)
  if a.pdf_map:
   name,_,_=SOURCES[sid];pdf=a.pdf_map/name
   assert sha(pdf)==expected,(sid,'pdf-hash')
   doc=fitz.open(pdf);assert len(doc)==pages
   # Ruwe paginabron mag geen tekst verliezen: exact dezelfde extractiemethode.
   assert all(doc[i].get_text('text',sort=False)==row['ruwe_tekst'] for i,row in enumerate(e)),(sid,'paginadekking')
   if sid in ('2017','2020'):
    matched=0
    for row in v:
     b=row['bbox'];page=doc[row['pdf_pagina']-1]
     pdf_words=[word[4] for word in page.get_text('words')
                if b[0]<=word[0]<b[2] and b[1]<=word[1]<b[3]]
     record_words=re.findall(r'\S+',' '.join(value or '' for value in row['velden'].values()))
     assert Counter(pdf_words)==Counter(record_words),(sid,row['officiele_code'],'tabelwoorden')
     matched+=len(pdf_words)
    print(f'{sid}: {matched} tabelwoorden zonder verlies gekoppeld aan {len(v)} resultaatrijen')
   if sid=='1983':
    passage=next(x for x in read(root/'bepalingen.json') if x['id']=='aanvulling-1985-3-7-punten-3-6')
    assert all(fragment in passage['letterlijke_extracted_tekst'] for fragment in
               ('3.  Besmettelijke ziekten.','4.  Ambulancevervoer.','5.  Lijkbezorging.','6.  Levensmiddelen'))
    assert '3.8.' not in passage['letterlijke_extracted_tekst']
  print(f'{sid}: {pages} pagina’s, {len(v)} records/fragmenten, hashes en verwijzingen geldig')
if __name__=='__main__':main()
