# Onafhankelijke PDF-bronextracties v1

Deze vier bronpakketten zijn uitsluitend uit de vier in [BRONREGISTER.md](BRONREGISTER.md) genoemde PDF's gegenereerd. De bestaande werkdatasets zijn geen invoer. Alle fysieke pagina's, ruwe tekstregels, tekstblokposities, afbeeldingen en de technisch herkende tabelrecords zijn vastgelegd. De bronpakketten worden door de webapplicatie niet geladen.

**Status:** de bronrepresentaties 1983 en 1996/2012 zijn afzonderlijk uit hun PDF herbouwd. Voor 1996/2012 zijn alle 120 fysieke pagina’s, 90 categorieën en 489 tabelrijen opgenomen; zeven afbakeningsgevallen zijn expliciet gemarkeerd. De 2017- en 2020-resultaatrijen behouden hun bestaande technische status.

Voor 1983 staan de volledige letterlijke paginateksten in `bronlijst.json`, de categorieën en afzonderlijke tabelrijen in `voorschriften.json`, en de beschikkingen en algemene bepalingen in `bepalingen.json`. De aanvulling van 1985 is per record herkenbaar. Een lege cel is `null`, niet aangevuld uit andere bronnen. De andere pakketten behouden hun bestaande technische extractiestructuur.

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

De definitieve 1983-representatie wordt afzonderlijk en uitsluitend uit haar PDF gereproduceerd:

```sh
python bronlijsten/scripts/extracteer-definitief-1983.py /pad/naar/'Vernietigingslijst 1983.pdf' bronlijsten/1983/v1
```

De representatie 1996/2012 wordt op dezelfde wijze uitsluitend uit de vastgestelde PDF gereproduceerd:

```sh
python bronlijsten/scripts/extracteer-definitief-1996-2012.py /pad/naar/'Selectielijst 1996 (2012).pdf' bronlijsten/1996-2012/v1
python bronlijsten/scripts/valideer.py --map bronlijsten --pdf-1996 /pad/naar/'Selectielijst 1996 (2012).pdf'
```

De PDF-map moet precies de vier uploadbestandsnamen uit het bronregister bevatten. Het script stopt per bron bij een afwijkende SHA-256. De gegenereerde JSON gebruikt vaste volgorde en geen wisselende tijdstempels. `manifest.json` bevat SHA-256 voor de zes andere JSON-bestanden en alle afzonderlijke afbeeldingsbestanden. `reproduceer.py` voert twee aparte extractieprocessen uit en vergelijkt alle gegenereerde bestanden byte voor byte.
