#!/usr/bin/env python3
"""Read-only, exacte code- en veldvergelijking NA bronextractie."""
import json
from pathlib import Path
root=Path(__file__).resolve().parents[2]
for sid in ['1983','1996-2012','2017','2020']:
 if sid=='1983':
  result={'bron_id':sid,'status':'geen werkdataset','vergelijkbaar':False}
 else:
  source=json.loads((root/'bronlijsten'/sid/'v1'/'voorschriften.json').read_text())
  work=json.loads((root/'datasets'/sid/'selectiegegevens.json').read_text())
  sc={r['officiele_code']:r for r in source if r['officiele_code']}
  wc={r['code']:r for r in work if r.get('code')}
  equal=sorted(sc.keys() & wc.keys())
  differences=[]
  if sid in ('2017','2020'):
   fields={'omschrijving':'officiele_omschrijving','waardering':'waardering','bewaartermijn':'bewaartermijn','procestermijn':'procestermijn'}
   for code in equal:
    for src_field,work_field in fields.items():
     a=sc[code]['velden'].get(src_field);b=wc[code].get(work_field)
     if a!=b:differences.append({'code':code,'veld':src_field,'bronextractie':a,'werkdataset':b})
  result={'bron_id':sid,'status':'technische vergelijking; geen inhoudelijk oordeel',
   'bronrecords_of_fragmenten':len(source),'werkdataset_records':len(work),
   'exacte_codes':len(equal),'alleen_bronextractie':sorted(sc.keys()-wc.keys()),
   'alleen_werkdataset':sorted(wc.keys()-sc.keys()),'letterlijke_veldverschillen':differences,
   'beperking':'Oudere bron bevat nog geen betrouwbare voorschriftcodes.' if sid=='1996-2012' else 'Ruwe geometrische celtekst kan afwijken van leesbare werkdataset.'}
 (root/'bronlijsten'/'controles'/f'verschillen-{sid}.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 print(sid,result['status'],result.get('exacte_codes'),len(result.get('letterlijke_veldverschillen',[])))
