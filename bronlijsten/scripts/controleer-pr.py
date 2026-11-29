#!/usr/bin/env python3
"""Vergelijk v1-bestanden met de vertrouwde basiscommit.

De afzonderlijke optionele uitzonderingen zijn uitsluitend bedoeld voor de
eenmalige PDF-gebaseerde vervanging van 1983/v1 of 1996-2012/v1. Na merge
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
parser.add_argument('--eenmalige-vervanging-1996-2012',action='store_true')
args=parser.parse_args()
if args.eenmalige_vervanging_1983 and args.eenmalige_vervanging_1996_2012:
 parser.error('Kies hoogstens één eenmalige vervanging.')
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
if modified and args.eenmalige_vervanging_1996_2012:
 allowed_prefix='bronlijsten/1996-2012/v1/'
 if any(not path.startswith(allowed_prefix) for path in modified):
  print('De uitzondering geldt niet voor andere bronpakketten.',file=sys.stderr);sys.exit(1)
 head_files=files(head)
 expected={allowed_prefix+name for name in
           ('README.md','bepalingen.json','bronlijst.json','manifest.json','voorschriften.json')}
 actual={path for path in head_files if path.startswith(allowed_prefix)}
 if actual!=expected:
  print('Onverwachte bestandsset in definitieve 1996/2012-v1.',sorted(actual),file=sys.stderr);sys.exit(1)
 def content(path):return subprocess.check_output(['git','show',f'{head}:{path}'])
 manifest=json.loads(content(allowed_prefix+'manifest.json'))
 if manifest.get('sha256_pdf')!='f8c265d61dfdb9fd97bc42fc83a1852287bbe8552979eae8e9090edd92ff1c2a':
  print('Onjuiste PDF-hash in 1996/2012-manifest.',file=sys.stderr);sys.exit(1)
 if set(manifest.get('bestanden_sha256',{}))!={'bronlijst.json','voorschriften.json','bepalingen.json'}:
  print('Onverwachte interne bestandsset in 1996/2012-manifest.',file=sys.stderr);sys.exit(1)
 for name,digest in manifest['bestanden_sha256'].items():
  if hashlib.sha256(content(allowed_prefix+name)).hexdigest()!=digest:
   print('Interne hash wijkt af:',name,file=sys.stderr);sys.exit(1)
 print('Eenmalige, strikt begrensde vervanging van uitsluitend 1996-2012/v1 toegestaan.')
 sys.exit(0)
if modified:
 print('Bevroren v1 gewijzigd:',*modified,sep='\n',file=sys.stderr)
 sys.exit(1)
print('Bestaande v1-bestanden zijn ongewijzigd.')
