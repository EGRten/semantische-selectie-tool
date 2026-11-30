#!/usr/bin/env python3
"""Reproduceerbaar bronpakket 2020, uitsluitend uit de geregistreerde PDF."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import shutil

import fitz

EXPECTED = 'c72c5ab1ab32fcb54466a9c3fad186eefbbf0c250f9fdada2c446e3c220b24bf'
NAMES = ['procestypenummer', 'procestypenaam', 'procestypeomschrijving',
 'procestypetoelichting', 'procesobject', 'generiek_specifiek', 'resultaat', 'nr', 'omschrijving', 'herkomst', 'waardering', 'procestermijn',
 'bewaartermijn', 'toelichting_voorbeelden', 'algemeen_bestuur_en_inrichting_organisatie',
 'bedrijfsvoering_en_personeel', 'publieke_informatie_en_registratie',
 'burgerzaken', 'veiligheid', 'verkeer_en_vervoer', 'economie', 'onderwijs',
 'sport_cultuur_en_recreatie', 'sociaal_domein', 'volksgezondheid_en_milieu',
 'vhrosv', 'heffen_belastingen_etc', 'alle_taakgebieden']
EDGES = [29,54.3,95.5,210.5,325.5,374.7,408.9,438.2,456.2,504.2,
 535.8,567.1,624.4,656.2,773.3,804.0,834.0,861.0,888.0,915.0,
 942.0,969.0,996.0,1023.0,1050.0,1077.0,1104.0,1131.0,1160.0]
assert len(EDGES) == len(NAMES)+1

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def box(v): return [round(float(x), 2) for x in v]
def dump(path, value): path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
def readable(value):
 if value is None: return None
 return re.sub(r'\s+', ' ', value.replace('\u00ad\n', '').replace('\u00ad', '')).strip()

def printed(page):
 matches=[w[4] for w in page.get_text('words') if w[1]>page.rect.height-50 and re.fullmatch(r'\d{1,3}',w[4])]
 return matches[-1] if len(matches)==1 else None

def row_fields(page, y0, y1):
 lines=[]
 for block in page.get_text('rawdict')['blocks']:
  for line in block.get('lines',[]):
   lines.append([c for span in line['spans'] for c in span['chars']])
 result={}
 for name,x0,x1 in zip(NAMES,EDGES,EDGES[1:]):
  parts=[]
  for chars in lines:
   relevant=[c for c in chars if x0<=c['bbox'][0]<x1 and y0<=c['bbox'][1]<y1]
   if relevant:parts.append((min(c['bbox'][1] for c in relevant),min(c['bbox'][0] for c in relevant),''.join(c['c'] for c in relevant).strip()))
  parts.sort()
  result[name]='\n'.join(p[2] for p in parts if p[2]) or None
 return result

def generate(pdf, out):
 if sha(pdf)!=EXPECTED: raise ValueError('SHA-256 van PDF wijkt af; extractie gestopt')
 doc=fitz.open(pdf)
 if len(doc)!=113: raise ValueError('PDF heeft niet 113 fysieke pagina’s')
 out.mkdir(parents=True,exist_ok=True)
 image_dir=out/'afbeeldingen'
 if image_dir.exists():shutil.rmtree(image_dir)
 pages=[];locations=[];provisions=[];structure=[];rows=[];issues=[]
 for page_no,page in enumerate(doc,1):
  raw=page.get_text('text',sort=False);blocks=[];images=[]
  for bi,b in enumerate(page.get_text('dict')['blocks']):
   if b['type']!=0:continue
   lines=[{'bbox':box(line['bbox']),'spans':[{'tekst':s['text'],'bbox':box(s['bbox'])} for s in line['spans']]} for line in b['lines']]
   blocks.append({'id':f'p{page_no:03d}-b{bi:03d}','bbox':box(b['bbox']),'regels':lines})
  for item in page.get_images(full=True):
   xref=item[0];data=doc.extract_image(xref);h=hashlib.sha256(data['image']).hexdigest()
   image_dir.mkdir(exist_ok=True)
   name=f'{h}.{data["ext"]}';dest=image_dir/name
   if not dest.exists():dest.write_bytes(data['image'])
   for region in page.get_image_rects(xref):
    images.append({'xref':xref,'breedte':item[2],'hoogte':item[3],
      'bbox':box(region),'bestand':'afbeeldingen/'+name,'sha256':h,
      'tekstlaag':'afbeeldingsinhoud afzonderlijk visueel te raadplegen'})
  pages.append({'pdf_pagina':page_no,'gedrukt_paginanummer':printed(page),'ruwe_tekst':raw,
   'tekstblokken':blocks,'technische_tabelcellen':[],'afbeeldingen':images,
   'aantal_tekeningen':len(page.get_drawings())})
  locations.append({'record_id':f'pagina-{page_no:03d}','pdf_pagina':page_no,
   'gedrukt_paginanummer':printed(page),'bbox':box(page.rect),'soort':'volledige_pagina'})
  kind='resultaattypentabel' if 26<=page_no<=40 else 'inleiding_en_systematiek' if page_no<=25 else 'bijlage'
  provisions.append({'id':f'pagina-{page_no:03d}','type':kind,'pdf_pagina':page_no,
   'bron_id':'2020','letterlijke_extracted_tekst':raw,'leesweergave':readable(raw),
   'bronlocatie':{'pdf_pagina':page_no,'bbox':box(page.rect)},'afbakening':'fysieke pagina'})
  if page_no>=42:
   for ti,table in enumerate(page.find_tables().tables,1):
    values=table.extract();table_rows=[]
    for ri,table_row in enumerate(table.rows):
     cells=[{'kolom':ci,'bbox':box(region) if region is not None else None,
       'letterlijke_tekst':values[ri][ci] if region is not None else None}
       for ci,region in enumerate(table_row.cells)]
     table_rows.append({'rij':ri,'cellen':cells})
    tid=f'tabel-p{page_no:03d}-{ti:02d}'
    provisions.append({'id':tid,'bron_id':'2020','type':'bijlagetabel','pdf_pagina':page_no,
     'bronlocatie':{'pdf_pagina':page_no,'bbox':box(table.bbox)},'rijen':table_rows,
     'letterlijke_extracted_tekst':page.get_text('text',clip=fitz.Rect(table.bbox),sort=False),
     'verificatiestatus':'technisch herkende tabel; paginabron blijft leidend'})
    locations.append({'record_id':tid,'pdf_pagina':page_no,
     'gedrukt_paginanummer':printed(page),'bbox':box(table.bbox),'soort':'bijlagetabel'})
  if 26<=page_no<=40:
   marks=sorted([w for w in page.get_text('words') if abs(w[0]-438.8)<1.1 and
     re.fullmatch(r'\d+\.\d+(?:\.\d+)?',w[4]) and 55<w[1]<805],key=lambda w:w[1])
   for i,w in enumerate(marks):
    y0=w[1]-.6;y1=marks[i+1][1]-.6 if i+1<len(marks) else 805
    fields=row_fields(page,y0,y1)
    code=w[4]
    if fields['nr']!=code:issues.append({'pdf_pagina':page_no,'code':code,'probleem':'codeveld wijkt af van geometrische markering'})
    rid=f'resultaat-{len(rows)+1:04d}'
    uncertainty=[]
    explicit_refs=[]
    for field_name,field_text in fields.items():
     for match in re.finditer(r'\bresultaat\s+\d{1,2}\.\d+(?:\.\d+)?\b',field_text or '',re.I):
      explicit_refs.append({'bronveld':field_name,'letterlijke_verwijzing':match.group(),
       'bronlocatie':{'pdf_pagina':page_no,'bbox':box([EDGES[NAMES.index(field_name)],y0,EDGES[NAMES.index(field_name)+1],y1])}})
    record={'id':rid,'bron_id':'2020','officiele_code':code,
      'officieel_procestypenummer':fields['procestypenummer'],
      'pdf_pagina':page_no,'bbox':box([EDGES[0],y0,EDGES[-1],y1]),
      'velden':fields,'velden_leesbaar':{k:readable(v) for k,v in fields.items()},
      'letterlijke_brontekst':page.get_text('text',clip=fitz.Rect(EDGES[0],y0,EDGES[-1],y1),sort=False),
      'verificatiestatus':('afzonderlijke waardering- en termijnvelden visueel tegen PDF gecontroleerd'
       if code in ('7.1.20','19.1.13') else 'technisch aan kolommen gekoppeld; geen afzonderlijke visuele veldcontrole'),
      'expliciete_verwijzingen':explicit_refs,
      'onzekerheden':uncertainty}
    rows.append(record)
    locations.append({'record_id':rid,'pdf_pagina':page_no,
      'gedrukt_paginanummer':printed(page),'bbox':record['bbox'],'soort':'resultaatrij'})
  # Genummerde koppen buiten de resultaattabel, met volledige tekst en positie.
  if not 26<=page_no<=40:
   for block in blocks:
    for line in block['regels']:
     value=''.join(s['tekst'] for s in line['spans']).strip()
     heading=any(s['font'].endswith(('Bold','BoldItalic')) and s['size']>=8.5
      for source_block in page.get_text('dict')['blocks']
      for source_line in source_block.get('lines',[])
      if abs(source_line['bbox'][0]-line['bbox'][0])<.1 and abs(source_line['bbox'][1]-line['bbox'][1])<.1
      for s in source_line['spans'])
     if heading and re.match(r'^(?:[1-4](?:\.\d+)*\s+\S|Bijlage\s+\d+\b)',value,re.I):
      sid=f'kop-{len(structure)+1:04d}'
      structure.append({'id':sid,'bron_id':'2020','type':'genummerde_kop_of_bijlage',
       'letterlijke_tekst':value,'pdf_pagina':page_no,'bbox':line['bbox'],
       'ouder_id':None,
       'verificatiestatus':'tekstlaag; kophiërarchie waar nodig visueel te toetsen'})
      locations.append({'record_id':sid,'pdf_pagina':page_no,
       'gedrukt_paginanummer':printed(page),'bbox':line['bbox'],'soort':'kopregel'})
 # Eén procestype per officieel nummer; de herhaalde rijwaarden blijven per resultaat behouden.
 processes={}
 for row in rows:
  fields=row['velden'];number=fields['procestypenummer']
  if number not in processes:
   sid=f'proces-{number}'
   processes[number]={'id':sid,'bron_id':'2020','type':'procestype',
    'officiele_nummering':number,'letterlijke_naam':fields['procestypenaam'],
    'letterlijke_omschrijving':fields['procestypeomschrijving'],
    'letterlijke_toelichting':fields['procestypetoelichting'],
    'letterlijk_procesobject':fields['procesobject'],
    'pdf_pagina':row['pdf_pagina'],'bbox':row['bbox'],
    'ouder_id':None,
    'resultaat_ids':[],'verificatiestatus':'ontleend aan eerste tabelrij van procestype'}
   locations.append({'record_id':sid,'pdf_pagina':row['pdf_pagina'],
    'gedrukt_paginanummer':pages[row['pdf_pagina']-1]['gedrukt_paginanummer'],
    'bbox':row['bbox'],'soort':'procestype'})
  processes[number]['resultaat_ids'].append(row['id'])
 structure.extend(processes.values())
 top={x['letterlijke_tekst'].split()[0]:x['id'] for x in structure
  if x['type']=='genummerde_kop_of_bijlage' and x['letterlijke_tekst'].split()[0] in ('1','2','3')}
 appendix_parent=None
 for item in structure:
  if item['type']=='procestype':item['ouder_id']=top.get('2');continue
  name=item['letterlijke_tekst']
  if re.match(r'^1\.\d+\b',name):item['ouder_id']=top.get('1')
  elif name.startswith('Bijlage '):
   item['ouder_id']=top.get('3')
   if name.startswith('Bijlage 6.'):appendix_parent=item['id']
  elif appendix_parent and item['pdf_pagina'] in range(81,89):
   item['ouder_id']=appendix_parent
 # Bijlage 8 bevat bronvermeldingen van resultaatcodes. De tekstblokken zijn
 # de eenheid van vastlegging; meerduidige blokken krijgen geen gekozen doel.
 for page in pages[87:]:
  page_no=page['pdf_pagina']
  for block in page['tekstblokken']:
   value='\n'.join(''.join(s['tekst'] for s in line['spans']) for line in block['regels'])
   codes=list(dict.fromkeys(re.findall(r'(?<![\d.])\d{1,2}\.\d+(?:\.\d+)?(?![\d.])',value)))
   if not codes:continue
   refid=f'bijlage8-verwijzing-{page_no:03d}-{block["id"].split("-")[-1]}'
   if len(codes)>1:
    issues.append({'pdf_pagina':page_no,'record_id':refid,
     'probleem':'Meerdere codes in één bijlage-8-bronblok; doelrelatie niet bepaald.',
     'letterlijk_herkende_codes':codes})
   provisions.append({'id':refid,'bron_id':'2020','type':'bijlage8_technisch_herkende_code',
    'pdf_pagina':page_no,'bronlocatie':{'pdf_pagina':page_no,'bbox':block['bbox']},
    'letterlijke_extracted_tekst':value,'leesweergave':readable(value),
    'letterlijk_herkende_codes':codes,'doelcode':None,
    'verificatiestatus':'codevorm in bronblok herkend; geen semantische gelijkwaardigheid afgeleid',
    'onzekerheid':None if len(codes)==1 else 'Meerdere codes in hetzelfde bronblok; geen enkele doelcode gekozen.'})
   locations.append({'record_id':refid,'pdf_pagina':page_no,
    'gedrukt_paginanummer':page['gedrukt_paginanummer'],'bbox':block['bbox'],
    'soort':'bijlage8_bronverwijzing'})
 figure=pages[16]['afbeeldingen']
 if len(figure)!=1:issues.append({'pdf_pagina':17,'probleem':'hotspotfiguur niet eenduidig als ingebedde afbeelding aangetroffen'})
 else:
  provisions.append({'id':'afbeelding-hotspotmonitor','bron_id':'2020','type':'afbeelding',
   'pdf_pagina':17,'bronlocatie':{'pdf_pagina':17,'bbox':figure[0]['bbox']},
   'afbeeldingsbestand':figure[0]['bestand'],'letterlijke_extracted_tekst':'',
   'visueel_gecontroleerde_labels':['Signaleren hotspots','Adviseren selectie','Besluiten','Publiceren','periodiek herhalen'],
   'afbakening':'ingebedde figuur; originele afbeelding bewaard'})
  locations.append({'record_id':'afbeelding-hotspotmonitor','pdf_pagina':17,
   'gedrukt_paginanummer':pages[16]['gedrukt_paginanummer'],
   'bbox':figure[0]['bbox'],'soort':'afbeelding'})
 metadata={'bron_id':'2020','oorspronkelijke_bestandsnaam':'Selectielijst 2020.pdf',
  'sha256_pdf':EXPECTED,'bestandsgrootte_bytes':Path(pdf).stat().st_size,
  'pdf_paginas':113,'titel_letterlijke_bronregel':pages[0]['ruwe_tekst'].strip(),
  'vaststelling_en_publicatie':'VASTGESTELD STAATSCOURANT 11143, 26 februari 2020.',
  'letterlijke_paginaextractie':[{'pdf_pagina':p['pdf_pagina'],'letterlijke_extractie':p['ruwe_tekst']} for p in pages],
  'technische_extractieversie':'PyMuPDF '+fitz.VersionBind}
 content={'bronlijst.json':metadata,'structuur.json':structure,'voorschriften.json':rows,
  'bepalingen.json':provisions,'bronlocaties.json':locations,'extractie.json':pages}
 for name,value in content.items():dump(out/name,value)
 counts={'pdf_paginas':113,'procestypen':len(processes),'resultaattypen':len(rows),
  'waarderingen':dict(sorted(Counter(r['velden']['waardering'] or '(leeg)' for r in rows).items())),
  'bewaartermijnen_ingevuld':sum(r['velden']['bewaartermijn'] is not None for r in rows),
  'procestermijnen_ingevuld':sum(r['velden']['procestermijn'] is not None for r in rows),
  'bewaartermijnen_leeg':sum(r['velden']['bewaartermijn'] is None for r in rows),
  'procestermijnen_leeg':sum(r['velden']['procestermijn'] is None for r in rows),
  'tabelpaginas':15,'afbeeldingsplaatsingen':sum(len(p['afbeeldingen']) for p in pages),
  'extractie_onzekerheden':len(issues)}
 manifest={'versie':'v1','bron_id':'2020','sha256_pdf':EXPECTED,
  'script':'bronlijsten/scripts/extract_2020_definitief.py','aantallen':counts,
  'validatiestatus':'bronextractie met geregistreerde onzekerheden',
  'onzekerheden':issues,'bestanden_sha256':{name:sha(out/name) for name in content}}
 for path in sorted(image_dir.glob('*')):manifest['bestanden_sha256'][path.relative_to(out).as_posix()]=sha(path)
 dump(out/'manifest.json',manifest)
 return counts

if __name__=='__main__':
 parser=argparse.ArgumentParser()
 parser.add_argument('--pdf',type=Path,required=True)
 parser.add_argument('--uitvoer',type=Path,required=True)
 args=parser.parse_args()
 print(json.dumps(generate(args.pdf,args.uitvoer),ensure_ascii=False,indent=2))
