# Validatie definitieve bronextractie 2017

## Bron en dekking

- Bron: `Selectielijst 2017.pdf`, SHA-256 `7398d4e499079ea6b988572fc6a80af33ff9e47cb6ae2f69ecc5a264741b7689`; 1.087.005 bytes en 101 fysieke PDF-pagina’s. De hash en het aantal zijn tegen `BRONREGISTER.md` gecontroleerd.
- Alle 101 pagina’s zijn met `PyMuPDF` geëxtraheerd en letterlijk per pagina opgeslagen. Pagina 2 is visueel gecontroleerd en is daadwerkelijk leeg. De tekstlaag beslaat de overige pagina’s; de oorspronkelijke ingebedde afbeeldingen zijn bewaard. De hotspotfiguur op pagina 18 is visueel bekeken.
- De resultaattypentabel beslaat fysieke pagina’s 27–40. De rest van het document, inclusief inleiding, systematiek, legenda, voetnoten en zeven bijlagen, is als paginabron vastgelegd. Daarnaast zijn 22 automatisch herkenbare bijlagetabellen met 517 tabelrijen en hun celposities opgeslagen.

## Resultaattypen

- 29 procestypen, genummerd 1–29, en 305 unieke resultaatcodes in PDF-volgorde. Het eerdere aantal van 305 is uitsluitend achteraf vergeleken.
- Waardering volgens de letterlijke PDF-cel: 223 × `Vernietigen`, 80 × `Bewaren`, 2 × `Bewaren met uitzondering van zie toelichting` (in de letterlijke velden met de PDF-regeleinden). Geen lege waarderingscellen.
- 223 ingevulde en 82 lege bewaartermijncellen; 218 ingevulde en 87 lege procestermijncellen. Er zijn 23 onderscheiden letterlijke bewaartermijnwaarden en 8 onderscheiden letterlijke procestermijnwaarden. Lege cellen zijn niet op grond van de legenda of een werkdataset aangevuld.
- Alle 305 resultaatrijen hebben een record-ID, officiële code, fysieke PDF-pagina, begrenzende coördinaten, afzonderlijke letterlijke en leesbare velden en een paginabron. De 14 tabelpagina’s bevatten samen precies dezelfde woorden als de 305 gestructureerde rijvelden, zonder verlies of duplicatie. Ook de eerste en laatste code per pagina en de overgangen tussen de pagina’s zijn gecontroleerd.

| PDF-pagina | Regels | Eerste code | Laatste code |
| --- | ---: | --- | --- |
| 27 | 14 | 1.1 | 2.4 |
| 28 | 26 | 3.1 | 5.1.2 |
| 29 | 18 | 5.1.3 | 6.1.7 |
| 30 | 21 | 6.1.8 | 7.1.10 |
| 31 | 22 | 7.1.11 | 8.1.8 |
| 32 | 19 | 8.1.9 | 9.1.5 |
| 33 | 22 | 9.1.6 | 11.1.6 |
| 34 | 20 | 11.1.7 | 12.1.4 |
| 35 | 21 | 12.1.5 | 13.1.4 |
| 36 | 31 | 13.2 | 16.4 |
| 37 | 26 | 17.1 | 19.1.5 |
| 38 | 29 | 19.1.6 | 21.2 |
| 39 | 30 | 21.3 | 27.2 |
| 40 | 6 | 27.3 | 29.2 |

## Visuele controle en onzekerheden

De paginabeelden van alle 14 resultaattypentabellen zijn op tabelindeling, kolomgrenzen, rijdoorloop en paginawissels bekeken. De kolomkoppen en veldgrenzen van pagina 27, de lege procestermijncellen bij `7.1.2`, `7.1.3`, `7.1.5` en `7.1.6` op pagina 30, de afwijkende waardering en toelichting bij `22.1.2` en `22.1.3` op pagina 39, en de laatste tabelregels op pagina 40 zijn vergroot tegen de PDF gecontroleerd. Per rij is tevens de volledige woordverzameling van de PDF-rij vergeleken met alle afzonderlijke JSON-velden. Dit controleert volledigheid van de rij en de celgrenzen; niet iedere overige bijlagecel is afzonderlijk handmatig gelezen.

Eén brononzekerheid blijft: resultaat `22.1.3` op PDF-pagina 39 (`resultaat-0274`) heeft in de officiële PDF een toelichting die na het woord `onbruikbaar` midden in een zin eindigt. De tekst is letterlijk behouden en niet aangevuld. De 22 technisch herkende bijlagetabellen blijven eveneens ondergeschikt aan de volledig opgeslagen paginabron waar celherkenning niet afzonderlijk visueel is vastgesteld.

## Technische controles en integratie

- De zeven JSON-bestanden zijn syntactisch geldig en voldoen aan de aanwezige bruikbare schema’s. De bestaande validatie controleert tevens hashes, bronlocaties, unieke codes, pagina’s en de exacte PDF-tekst/rijwoorden.
- Twee onafhankelijke runs van `extract_2017_definitief.py` met dezelfde bron-PDF leverden byte-voor-byte gelijke bronbestanden op.
- `python bronlijsten/scripts/valideer.py --map bronlijsten --pdf-2017 <PDF>` slaagt voor alle vier bronpakketten. `npm run build` en `node --test tests/productiebouw.test.mjs` slagen (2/2 tests).
- De vergelijking met `datasets/2017/` is pas na de zelfstandige extractie uitgevoerd. Het afzonderlijke bestand `verschillen-2017-werkdataset.json` bevat alle veldverschillen. Beide sets hebben dezelfde 305 codes. Onder meer vier in de PDF lege procestermijncellen hebben in de werkdataset `Nihil`; geen werkdatasetwaarde is in dit bronpakket overgenomen.
- De andere bronpakketten, werkdatasets en applicatie zijn niet gewijzigd. De Pages-workflow publiceert uitsluitend `dist/site`; `bronlijsten/2017/v1/` is geen onderdeel van dat artifact.
