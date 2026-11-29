#!/usr/bin/env python3
"""Vergelijk v1-bestanden met de vertrouwde basiscommit.

De optionele uitzondering is uitsluitend bedoeld voor de eenmalige vervanging
van de technische 1983-extractie door de definitieve vijf bestanden. Na merge
vallen ook deze bestanden onder de gewone, strikte v1-bevriezing.
"""
import argparse
import hashlib
import json
import subprocess
import sys

parser=argparse.ArgumentParser()
parser.add_argument('base')
parser.add_argument('head')
parser.add_argument('--eenmalige-vervanging-1983',action='store_true')
args=parser.parse_args()
base,head=args.base,args.head
def files(commit):
 raw=subprocess.check_output(['git','ls-tree','-r','--name-only',commit,'--','bronlijsten']).decode()
 return {p for p in raw.splitlines() if '/v1/' in p}
previous=files(base)
if not previous:
 print('Nog geen geaccepteerde v1 in de basiscommit; eerste toevoeging toegestaan.')
 sys.exit(0)
changed=subprocess.check_output(['git','diff','--name-only',base,head,'--','bronlijsten']).decode().splitlines()
modified=sorted(previous.intersection(changed))
if modified and args.eenmalige_vervanging_1983:
 allowed_prefix='bronlijsten/1983/v1/'
 if any(not path.startswith(allowed_prefix) for path in modified):
  print('De uitzondering geldt niet voor andere bronpakketten.',file=sys.stderr);sys.exit(1)
 head_files=files(head)
 expected={allowed_prefix+name for name in
           ('README.md','bepalingen.json','bronlijst.json','manifest.json','voorschriften.json')}
 actual={path for path in head_files if path.startswith(allowed_prefix)}
 if actual!=expected:
  print('Onverwachte bestandsset in definitieve 1983-v1.',sorted(actual),file=sys.stderr);sys.exit(1)
 def content(path):return subprocess.check_output(['git','show',f'{head}:{path}'])
 manifest=json.loads(content(allowed_prefix+'manifest.json'))
 if manifest.get('sha256_pdf')!='9941712959c3d7df23db7fe6ef27219bc1bb55fec0073a1324a2bae04c49a29a':
  print('Onjuiste PDF-hash in 1983-manifest.',file=sys.stderr);sys.exit(1)
 for name,digest in manifest.get('bestanden_sha256',{}).items():
  if hashlib.sha256(content(allowed_prefix+name)).hexdigest()!=digest:
   print('Interne hash wijkt af:',name,file=sys.stderr);sys.exit(1)
 print('Eenmalige, strikt begrensde vervanging van uitsluitend 1983/v1 toegestaan.')
 sys.exit(0)
if modified:
 print('Bevroren v1 gewijzigd:',*modified,sep='\n',file=sys.stderr)
 sys.exit(1)
print('Bestaande v1-bestanden zijn ongewijzigd.')
