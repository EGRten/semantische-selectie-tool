#!/usr/bin/env python3
"""Vergelijk v1-bestanden met de vertrouwde basiscommit; voer geen head-code uit."""
import subprocess
import sys
base,head=sys.argv[1:3]
def files(commit):
 raw=subprocess.check_output(['git','ls-tree','-r','--name-only',commit,'--','bronlijsten']).decode()
 return {p for p in raw.splitlines() if '/v1/' in p and p.endswith('.json')}
previous=files(base)
if not previous:
 print('Nog geen geaccepteerde v1 in de basiscommit; eerste toevoeging toegestaan.')
 sys.exit(0)
changed=subprocess.check_output(['git','diff','--name-only',base,head,'--','bronlijsten']).decode().splitlines()
modified=sorted(previous.intersection(changed))
if modified:
 print('Bevroren v1 gewijzigd:',*modified,sep='\n',file=sys.stderr)
 sys.exit(1)
print('Bestaande v1-bestanden zijn ongewijzigd.')
