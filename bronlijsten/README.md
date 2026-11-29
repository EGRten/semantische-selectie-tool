# Onafhankelijke PDF-bronextracties v1

Deze vier bronpakketten zijn uitsluitend uit de vier in [BRONREGISTER.md](BRONREGISTER.md) genoemde PDF's gegenereerd. De bestaande werkdatasets zijn geen invoer. Alle fysieke pagina's, ruwe tekstregels, tekstblokposities, afbeeldingen en de technisch herkende tabelrecords zijn vastgelegd. De bronpakketten worden door de webapplicatie niet geladen.

**Status:** technische extractie voor beoordeling. De 2017- en 2020-resultaatrijen zijn geometrisch herkend, maar complexe cellen vragen visuele controle. Voor 1983 en 1996/2012 zijn de tabelblokken nog niet betrouwbaar afgebakend tot volledige afzonderlijke voorschriften; fragmentrecords zijn geen officiële voorschrifttelling. Deze v1 is daarom nog niet geschikt voor definitieve acceptatie als volledig geverifieerde bronlaag.

De `extractie.json` bewaart de machinaal gelezen tekst met originele regeleinden. `voorschriften.json` bevat bij de oudere bronnen alleen neutrale fragmentrecords, en bij 2017/2020 geometrisch herkende resultaatrijen. Een lege cel is `null`, niet aangevuld uit andere bronnen. `bepalingen.json` bevat volledige paginapassages, met bij 1983 de afzonderlijk aangeduide aanvulling van 1985 en bij 2020 de pagina's van bijlage 8.

Reproductie met Python 3 en PyMuPDF (getest met versie vermeld in elk `bronlijst.json`):

```sh
python bronlijsten/scripts/genereer.py --pdf-map /pad/naar/vier-pdfs --uitvoer bronlijsten
python bronlijsten/scripts/valideer.py --map bronlijsten
```

De PDF-map moet precies de vier bestandsnamen uit het bronregister bevatten. Het script stopt per bron bij een afwijkende SHA-256. De gegenereerde JSON gebruikt vaste volgorde en geen wisselende tijdstempels. `manifest.json` bevat SHA-256 voor de zes andere JSON-bestanden.
