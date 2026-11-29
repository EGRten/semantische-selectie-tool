# Onafhankelijke PDF-bronextracties v1

Deze vier bronpakketten zijn uitsluitend uit de vier in [BRONREGISTER.md](BRONREGISTER.md) genoemde PDF's gegenereerd. De bestaande werkdatasets zijn geen invoer. Alle fysieke pagina's, ruwe tekstregels, tekstblokposities, afbeeldingen en de technisch herkende tabelrecords zijn vastgelegd. De bronpakketten worden door de webapplicatie niet geladen.

**Status:** technische extractie voor beoordeling. De 2017- en 2020-resultaatrijen zijn geometrisch herkend, maar complexe cellen vragen visuele controle. Voor 1983 en 1996/2012 zijn de tabelblokken nog niet betrouwbaar afgebakend tot volledige afzonderlijke voorschriften; fragmentrecords zijn geen officiële voorschrifttelling. Deze v1 is daarom nog niet geschikt voor definitieve acceptatie als volledig geverifieerde bronlaag.

De `extractie.json` bewaart de machinaal gelezen tekst met originele regeleinden. Bij 1996/2012 bevat deze laag ook de automatisch herkenbare afzonderlijke tabelcellen met posities; dit is geen volledige celafbakening. Afbeeldingsbytes staan afzonderlijk in `afbeeldingen/`, met positie en hash in de extractie. De afbeelding van de hotspotmonitor in 2017/2020 bevat tekst die niet in de PDF-tekstlaag staat. `voorschriften.json` bevat bij de oudere bronnen neutrale fragmentrecords en herkenbare genummerde categoriekoppen, en bij 2017/2020 geometrisch herkende resultaatrijen. Een lege cel is `null`, niet aangevuld uit andere bronnen. `bepalingen.json` bevat volledige paginapassages, met bij 1983 de afzonderlijk aangeduide aanvulling van 1985 en bij 2020 de pagina's van bijlage 8.

Reproductie met Python 3 en de versies in `scripts/requirements.txt`:

```sh
python -m pip install -r bronlijsten/scripts/requirements.txt
python bronlijsten/scripts/voorcontrole.py --pdf-map /pad/naar/vier-pdfs --uitvoer bronlijsten/controles/pdf-voorcontrole.csv
python bronlijsten/scripts/genereer.py --pdf-map /pad/naar/vier-pdfs --uitvoer bronlijsten
python bronlijsten/scripts/valideer.py --map bronlijsten --pdf-map /pad/naar/vier-pdfs
python bronlijsten/scripts/reproduceer.py --pdf-map /pad/naar/vier-pdfs
python bronlijsten/scripts/rapporteer.py --map bronlijsten
python bronlijsten/scripts/vergelijk-werkdatasets.py
```

De PDF-map moet precies de vier uploadbestandsnamen uit het bronregister bevatten. Het script stopt per bron bij een afwijkende SHA-256. De gegenereerde JSON gebruikt vaste volgorde en geen wisselende tijdstempels. `manifest.json` bevat SHA-256 voor de zes andere JSON-bestanden en alle afzonderlijke afbeeldingsbestanden. `reproduceer.py` voert twee aparte extractieprocessen uit en vergelijkt alle gegenereerde bestanden byte voor byte.
