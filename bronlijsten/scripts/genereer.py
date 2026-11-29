#!/usr/bin/env python3
"""Deterministische, onafhankelijke PDF-extractie van vier versiegebonden bronpakketten."""
import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path
import fitz
from extract_tables import extract

SOURCES = {
 '1983': ('Vernietigingslijst 1983.pdf', '9941712959c3d7df23db7fe6ef27219bc1bb55fec0073a1324a2bae04c49a29a', 25),
 '1996-2012': ('Selectielijst 1996 (2012).pdf', 'f8c265d61dfdb9fd97bc42fc83a1852287bbe8552979eae8e9090edd92ff1c2a', 120),
 '2017': ('Selectielijst 2017.pdf', '7398d4e499079ea6b988572fc6a80af33ff9e47cb6ae2f69ecc5a264741b7689', 101),
 '2020': ('Selectielijst 2020.pdf', 'c72c5ab1ab32fcb54466a9c3fad186eefbbf0c250f9fdada2c446e3c220b24bf', 113),
}
TABLE_PAGES = {'1983': range(5, 26), '1996-2012': range(18, 74), '2017': range(27, 68), '2020': range(26, 71)}

def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path, obj): path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
def box(vals): return [round(float(v), 2) for v in vals]
def printed_number(page):
 numbers=[]
 for block in page.get_text('dict')['blocks']:
  for line in block.get('lines',[]):
   value=''.join(span['text'] for span in line['spans']).strip()
   if re.fullmatch(r'\d{1,3}',value) and line['bbox'][1]>page.rect.height-60:
    numbers.append(value)
 return numbers[-1] if len(numbers)==1 else None

def explicit_sections(doc, source_id):
 """Lees uitsluitend herkenbare, letterlijk genummerde hoofdstuk- en sectiekoppen."""
 if source_id not in ('1983','1996-2012'): return []
 found=[]
 for page_no,page in enumerate(doc,1):
  lines=[]
  for block in page.get_text('dict')['blocks']:
   for line in block.get('lines',[]):
    value=''.join(span['text'] for span in line['spans']).strip()
    if value:lines.append((line['bbox'][0],line['bbox'][1],line['bbox'],value))
  for x,y,bbox,value in lines:
   if not 85<x<120:continue
   if source_id=='1983':
    match=re.fullmatch(r'(1|2|3|1\.[1-4]|3\.(?:[1-9]|1[0-3]))\.',value)
    if not match:continue
    code=match.group(1)
    adjacent=[entry for entry in lines if 120<entry[0]<450 and abs(entry[1]-y)<2]
    title=adjacent[0][3] if adjacent else None
   else:
    match=re.match(r'^3\.(\d{1,2})\s+(.+)$',value)
    chapter=re.fullmatch(r'Hoofdstuk\s+2',value,re.I)
    if match and 1<=int(match.group(1))<=16:
     code=f'3.{int(match.group(1))}';title=match.group(2).strip()
    elif chapter:
     code='2';title=None
    else:continue
   if any(item['officiele_nummering']==code for item in found):continue
   found.append({'id':'sectie-'+code.replace('.','-'),'type':'expliciete_sectiekop',
    'officiele_nummering':code,'letterlijke_naam':title,'pdf_pagina':page_no,
    'bbox':box(bbox),'ouder_id':None,
    'verificatiestatus':'letterlijke kopregel en paginapositie vastgesteld'})
 existing={item['officiele_nummering']:item['id'] for item in found}
 if source_id=='1983':
  for item in found:
   parent=item['officiele_nummering'].split('.')[0]
   if parent!=item['officiele_nummering'] and parent in existing:
    item['ouder_id']=existing[parent]
 return found

def generate_one(source_id, pdf_path, root):
 name, expected, expected_pages = SOURCES[source_id]
 actual = digest(pdf_path)
 if actual != expected: raise ValueError(f'{source_id}: SHA-256 verschilt: {actual} != {expected}; bron overgeslagen')
 doc = fitz.open(pdf_path)
 if len(doc) != expected_pages or not doc.is_pdf: raise ValueError(f'{source_id}: PDF-identiteit of pagina-aantal wijkt af')
 out = root / source_id / 'v1'; out.mkdir(parents=True, exist_ok=True)
 image_dir=out/'afbeeldingen'
 if image_dir.exists():shutil.rmtree(image_dir)
 pages=[]; locations=[]; provisions=[]; structure=[]; determinations=[]; warnings=[]
 for idx,page in enumerate(doc):
  page_no=idx+1; raw=page.get_text('text', sort=False); blocks=[]
  printed=printed_number(page)
  for bi,b in enumerate(page.get_text('dict')['blocks']):
   if b['type'] != 0: continue
   lines=[]
   for line in b['lines']:
    spans=[{'tekst':s['text'],'bbox':box(s['bbox'])} for s in line['spans']]
    lines.append({'bbox':box(line['bbox']),'spans':spans})
   blocks.append({'id':f'p{page_no:03d}-b{bi:03d}','bbox':box(b['bbox']),'regels':lines})
  images=[]
  for item in page.get_images(full=True):
   xref=item[0];data=doc.extract_image(xref);raw_image=data['image']
   image_hash=hashlib.sha256(raw_image).hexdigest()
   image_dir.mkdir(exist_ok=True)
   image_name=f'{image_hash}.{data["ext"]}'
   image_path=image_dir/image_name
   if not image_path.exists():image_path.write_bytes(raw_image)
   for region in page.get_image_rects(xref):
    images.append({'xref':xref,'breedte':item[2], 'hoogte':item[3],
     'bbox':box(region),'bestand':'afbeeldingen/'+image_name,
     'sha256':image_hash,'tekstlaag':'afbeeldingsinhoud niet als tekst geëxtraheerd'})
  cells=[]
  if source_id=='1996-2012' and page_no in TABLE_PAGES[source_id]:
   for ti,table in enumerate(page.find_tables().tables,1):
    if table.col_count!=3 or table.bbox[0]>=95 or table.bbox[2]<=540:
     continue
    values=table.extract()
    for ri,row in enumerate(table.rows):
     for ci,region in enumerate(row.cells):
      if region is None:continue
      cells.append({'id':f'p{page_no:03d}-t{ti:02d}-r{ri:03d}-c{ci}',
       'tabel_index':ti,'rij_index':ri,'kolom_index':ci,
       'bbox':box(region),'technisch_geextraheerde_tekst':values[ri][ci],
       'verificatiestatus':'automatisch herkende cel; bronlayout niet integraal visueel geverifieerd'})
  pages.append({'pdf_pagina':page_no,'gedrukt_paginanummer':printed,'ruwe_tekst':raw,
   'tekstblokken':blocks,'technische_tabelcellen':cells,
   'afbeeldingen':images,'aantal_tekeningen':len(page.get_drawings())})
  locations.append({'record_id':f'pagina-{page_no:03d}','pdf_pagina':page_no,'gedrukt_paginanummer':printed,'bbox':box(page.rect),'soort':'volledige_pagina'})
  if not raw.strip(): warnings.append({'pdf_pagina':page_no,'reden':'Geen bruikbare tekstlaag op deze pagina; visuele controle vereist.'})
  if source_id in ('1983','1996-2012'):
   # Behoud alle tekst van de niet betrouwbaar te segmenteren tabellen als bronpassage.
   kind='tabel_en_toelichting' if page_no in TABLE_PAGES[source_id] else 'inleiding_of_bepaling'
   determinations.append({'id':f'pagina-{page_no:03d}','type':kind,'pdf_pagina':page_no,'letterlijke_extracted_tekst':raw,
     'bronstatus':('aanvulling_1985_vermelding' if page_no==2 else 'gemengd_1983_en_1985'
                    if page_no==21 else 'hoofddocument') if source_id=='1983' else 'hoofddocument',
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
   locations.append({'record_id':rid,'pdf_pagina':row['pagina'],'gedrukt_paginanummer':pages[row['pagina']-1]['gedrukt_paginanummer'],'bbox':box(row['bbox']),'soort':'resultaatrij'})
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
    locations.append({'record_id':rid,'pdf_pagina':p['pdf_pagina'],'gedrukt_paginanummer':p['gedrukt_paginanummer'],'bbox':block['bbox'],'soort':'tabel_of_tekstfragment'})
  # Alleen koppen waarvan nummering, linkerkolom en bronlettertype zichtbaar
  # samenkomen. Het volledige voorschrift blijft apart als ruwe fragmenten.
  for page_no in TABLE_PAGES[source_id]:
   for block in doc[page_no-1].get_text('dict')['blocks']:
    for line in block.get('lines',[]):
     x=line['bbox'][0]
     if not 90<x<100 or not line['spans']:continue
     value=''.join(span['text'] for span in line['spans']).strip()
     match=re.match(r'^(\d+(?:\.\d+)?\.)\s+\S',value)
     if not match:continue
     first=line['spans'][0]
     if source_id=='1996-2012' and (first['font']!='Times-Roman' or first['size']<9):continue
     if source_id=='1983' and first['font']!='Helvetica':continue
     rid=f'categorie-{len([item for item in provisions if item["id"].startswith("categorie-")])+1:04d}'
     provisions.append({'id':rid,'officiele_code':None,
      'officiele_nummering':match.group(1),'letterlijk_kopbegin':value,
      'pdf_pagina':page_no,'bbox':box(line['bbox']),
      'extractiemethode':'nummering in linkertabelkolom met bronlettertype',
      'verificatiestatus':'kopregel herkend; volledig categorievoorschrift niet afgebakend'})
     locations.append({'record_id':rid,'pdf_pagina':page_no,
      'gedrukt_paginanummer':pages[page_no-1]['gedrukt_paginanummer'],
      'bbox':box(line['bbox']),'soort':'categorie_kopregel'})
  for p in pages:
   for block in p['tekstblokken']:
    for line in block['regels']:
     text=''.join(s['tekst'] for s in line['spans']).strip()
     if re.match(r'^(?:Hoofdstuk\s+\d+|\d+(?:\.\d+)*\.?\s+\S)',text,re.I):
      structure.append({'id':f'kop-{len(structure)+1:05d}','type':'mogelijke_bronkop',
        'letterlijke_tekst':text,'pdf_pagina':p['pdf_pagina'],'bbox':line['bbox'],
        'ouder_id':None,'verificatiestatus':'automatisch herkend; hiërarchie niet vastgesteld'})
  for section in explicit_sections(doc,source_id):
   structure.append(section)
   locations.append({'record_id':section['id'],'pdf_pagina':section['pdf_pagina'],
    'gedrukt_paginanummer':pages[section['pdf_pagina']-1]['gedrukt_paginanummer'],
    'bbox':section['bbox'],'soort':'expliciete_sectiekop'})
 if source_id=='1983':
  # De toelichting op fysieke pagina 2 noemt uitdrukkelijk punten 3 t/m 6
  # van hoofdstuk 3.7 als toevoeging uit 1985. Pagina 21 is gemengd.
  page=doc[20]
  area=fitz.Rect(90,304,520,509)
  supplement=page.get_text(clip=area,sort=False)
  determinations.append({'id':'aanvulling-1985-3-7-punten-3-6',
   'type':'toegevoegde_bronpassage','bronstatus':'aanvulling_1985',
   'vaststellingsvermelding_pdf_pagina':2,'pdf_pagina':21,
   'bbox':box(area),'letterlijke_extracted_tekst':supplement,
   'afbakening':'punten 3 t/m 6 van hoofdstuk 3.7, tot kop 3.8'})
  locations.append({'record_id':'aanvulling-1985-3-7-punten-3-6',
   'pdf_pagina':21,'gedrukt_paginanummer':pages[20]['gedrukt_paginanummer'],'bbox':box(area),
   'soort':'aanvulling_1985'})
 if source_id in ('2017','2020'):
  figure_page=18 if source_id=='2017' else 17
  figures=pages[figure_page-1]['afbeeldingen']
  if len(figures)!=1:raise ValueError(f'{source_id}: hotspotafbeelding niet eenduidig gevonden')
  figure=figures[0]
  determinations.append({'id':'afbeelding-hotspotmonitor','type':'afbeelding_met_brontekst',
   'pdf_pagina':figure_page,'bbox':figure['bbox'],'afbeeldingsbestand':figure['bestand'],
   'letterlijke_extracted_tekst':'',
   'visueel_gecontroleerde_labels':['Signaleren hotspots','Adviseren selectie',
     'Besluiten','Publiceren','periodiek herhalen'],
   'verificatiestatus':'labels visueel leesbaar; kleine titeltekst niet getranscribeerd; originele afbeelding bewaard'})
  locations.append({'record_id':'afbeelding-hotspotmonitor','pdf_pagina':figure_page,
   'gedrukt_paginanummer':pages[figure_page-1]['gedrukt_paginanummer'],
   'bbox':figure['bbox'],'soort':'afbeelding_met_brontekst'})
 requested_name={'2017':'Selectielijst 2017(2).pdf',
                 '2020':'Selectielijst 2020(2).pdf'}.get(source_id,name)
 metadata={'bron_id':source_id,'oorspronkelijke_bestandsnaam':name,
   'opgegeven_bestandsnaam':requested_name,
   'sha256_pdf':actual,'bestandsgrootte_bytes':Path(pdf_path).stat().st_size,'pdf_paginas':len(doc),
   'titel_letterlijke_bronregel':next((x.strip() for x in pages[0]['ruwe_tekst'].splitlines() if 'SELECTIELIJST' in x.upper() or 'LIJST VAN VOOR VERNIETIGING' in x.upper()),None),
   'jaargang':source_id,'vaststelling_en_publicatie':pages[0]['ruwe_tekst'][:1200],
   'toepassingsbereik':None,
   'technische_extractieversie':'v1.0; PyMuPDF '+fitz.VersionBind,
   'bestanden':['structuur.json','voorschriften.json','bepalingen.json','bronlocaties.json','extractie.json','manifest.json']}
 if source_id=='1983': metadata['bronstatus_1985']={'vaststellingsvermelding_pdf_pagina':2,
  'toegevoegde_tekst_pdf_pagina':21,'bepaling_id':'aanvulling-1985-3-7-punten-3-6',
  'beschrijving':'Punten 3 t/m 6 onder hoofdstuk 3.7 Gezondheidszorg; de rest van pagina 21 heeft gemengde herkomst.'}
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
 for image_file in sorted(image_dir.glob('*')) if image_dir.exists() else []:
  manifest['bestanden_sha256'][image_file.relative_to(out).as_posix()]=digest(image_file)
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
