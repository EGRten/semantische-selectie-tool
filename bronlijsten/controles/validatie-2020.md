# Validatie bronextractie 2020

## Bron en dekking

- Bron: `Selectielijst 2020.pdf`, SHA-256 `c72c5ab1ab32fcb54466a9c3fad186eefbbf0c250f9fdada2c446e3c220b24bf`; 869.069 bytes en 113 fysieke PDF-pagina’s. Dit komt overeen met `BRONREGISTER.md`.
- Alle 113 pagina’s zijn letterlijk per fysieke pagina bewaard. Pagina 2 heeft geen tekst en is visueel leeg; pagina 41 bevat alleen het gedrukte paginanummer. De overige pagina’s hebben een bruikbare tekstlaag. Originele ingebedde afbeeldingen zijn bewaard; de hotspotfiguur op pagina 17 is visueel bekeken.
- De resultaattypentabel staat op fysieke pagina’s 26–40. Inleiding, systematiek, legenda, voetnoten en bijlagen 1–8 zijn als volledige paginabron vastgelegd. Er zijn daarnaast 22 technisch herkende bijlagetabellen met 522 rijen en celposities geregistreerd.
- Bijlage 8 staat op fysieke pagina’s 88–113. Daarin zijn 210 tekstblokken met codevormen apart vastgelegd, zonder semantische doelrelaties af te leiden. Acht blokken bevatten meerdere codevormen; zie `manifest.json` voor de fysieke pagina en het blok-ID.

## Resultaattypen

- 29 procestypen (1–29), 346 unieke resultaattypen in PDF-volgorde. Het eerder bekende aantal 346 is pas na de zelfstandige extractie vergeleken.
- Letterlijke waardering: 255 × `Vernietigen`, 87 × `Bewaren`, 2 × `Bewaren met uitzondering van zie toelichting`, 2 lege cellen. De lege waarderingscellen horen bij `7.1.20` en `19.1.13` en zijn op de paginabeelden gecontroleerd.
- Bewaartermijn: 255 ingevuld, 91 leeg, 28 onderscheiden letterlijke waarden. Procestermijn: 250 ingevuld, 96 leeg, 8 onderscheiden letterlijke waarden. Lege cellen zijn niet ingevuld vanuit de legenda of een werkdataset.
- Alle resultaatregels hebben een record-ID, officiële code, fysieke PDF-pagina, coördinaten, letterlijke velden en afzonderlijke leesvelden. De woorden van alle 346 PDF-rijen komen exact overeen met de gezamenlijke afzonderlijke JSON-velden, zonder verlies of dubbeltelling.

| PDF-pagina | Regels | Eerste code | Laatste code |
| --- | ---: | --- | --- |
| 26 | 15 | 1.1 | 2.4 |
| 27 | 29 | 3.1 | 4.1.15 |
| 28 | 19 | 4.2 | 6.1.3 |
| 29 | 18 | 6.1.4 | 7.1 |
| 30 | 24 | 7.1.1 | 7.1.24 |
| 31 | 22 | 7.2 | 8.3.2 |
| 32 | 22 | 8.3.3 | 9.3 |
| 33 | 24 | 9.3.1 | 11.1.13 |
| 34 | 22 | 11.1.14 | 12.1.11 |
| 35 | 25 | 12.1.12 | 14.1.4 |
| 36 | 31 | 14.1.5 | 17.2.2 |
| 37 | 27 | 17.3 | 19.1.12 |
| 38 | 28 | 19.1.13 | 21.1.3 |
| 39 | 31 | 21.2 | 26.2 |
| 40 | 9 | 27.1 | 29.2 |

## Visuele broncontrole en grenzen

De paginabeelden van alle 15 resultaattypentabelpagina’s zijn op indeling, kolomgrenzen, rijdoorloop en paginawissels bekeken. De officiële kolomkoppen van pagina 26, de eerste en laatste resultaatregel van de tabel, de lege waarderings- en termijnvelden bij `7.1.20` en `19.1.13`, de figuur op pagina 17 en voorbeelden van de wijzigingen in bijlage 8 zijn vergroot gecontroleerd. De volledige woordvergelijking en de afzonderlijke kolomcoördinaten bieden een technische controle per rij.

Dit is geen bewering dat alle 346 resultaatregels en alle 522 technisch herkende bijlagetabelrijen afzonderlijk met het paginabeeld zijn gelezen. De recordstatus maakt dit onderscheid. De acht bijlage-8-blokken met meerdere codevormen zijn apart geregistreerd; daarin is geen doelcode gekozen. Dit is de resterende onzekerheid over de technische afbakening van die bronvermeldingen. De volledige letterlijke paginabron blijft bij alle bijlagetabellen leidend.

## Vergelijking, validatie en integratie

- De vergelijking met `datasets/2020/` vond pas na de zelfstandige bronextractie plaats. Beide gegevensverzamelingen hebben dezelfde 346 codes. `verschillen-2020-werkdataset.json` beschrijft 313 veldverschillen: 309 verschillen in bronveldafbakening (vooral samengestelde benamingen en samengevoegde taakvelden) en 4 presentatieverschillen. Geen werkdatasetwaarde is overgenomen.
- Twee onafhankelijke runs van het extractiescript met dezelfde PDF leverden byte-voor-byte gelijke bronbestanden op. De bestaande validatie controleert JSON-schema’s, hashes, bronlocaties, unieke codes, exacte PDF-paginatekst en rijwoorden.
- `python bronlijsten/scripts/valideer.py --map bronlijsten --pdf-2020 <PDF>` slaagt voor alle vier bronpakketten. `npm run build` en `node --test tests/productiebouw.test.mjs` slagen (2/2 artifacttests).
- De andere bronpakketten, werkdatasets en applicatiebestanden zijn ongewijzigd. De Pages-workflow publiceert uitsluitend `dist/site`; deze bronmap wordt niet in het websitepakket opgenomen.
