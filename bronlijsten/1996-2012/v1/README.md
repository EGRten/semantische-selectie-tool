# Selectielijst 1996, actualisatie 2012 — bronrepresentatie v1

Deze bronrepresentatie is rechtstreeks opgebouwd uit `Selectielijst 1996 (2012).pdf` (SHA-256: `f8c265d61dfdb9fd97bc42fc83a1852287bbe8552979eae8e9090edd92ff1c2a`). De selectielijst betreft archiefbescheiden opgemaakt of ontvangen vanaf 1 januari 1996 en is als actualisatie vastgesteld in de Staatscourant van 25 juni 2012, nr. 11906.

`bronlijst.json` bevat de documentidentiteit, hoofdstukken, rubrieken en de exacte PDF-tekstlaag van alle 120 fysieke pagina’s. `voorschriften.json` bevat de 90 officiële categorieën met 489 afzonderlijk herkende tabelrijen. Per rij staan de omschrijving, waardering, termijn en broncoördinaten afzonderlijk. `bepalingen.json` bevat toelichtingen, hoofdstukinleidingen en de integrale tekst van de bijlagen. `manifest.json` bevat tellingen en controlesommen.

De generatie staat in `bronlijsten/scripts/extracteer-definitief-1996-2012.py`. Het script stopt vóór extractie als de PDF-hash of het pagina-aantal afwijkt. Twee afzonderlijke runs leveren bytegelijke JSON-bestanden op. De tekst is niet taalkundig gecorrigeerd of inhoudelijk aangevuld; de leesweergave heft uitsluitend technische regeleinden op.

Zes tabelrijen hebben een gemarkeerde, niet eenduidige fragmentgrens bij gedeelde tekstregels of kolommen. Bij categorie 3.7.1 staat één afzonderlijke omschrijving zonder eigen waarderingscel; die is als onafgebakend bronfragment bewaard. Gebruik die gemarkeerde gevallen met de bijgevoegde PDF-bronlocatie. Een toekomstige inhoudelijke correctie vereist een nieuwe versie.
