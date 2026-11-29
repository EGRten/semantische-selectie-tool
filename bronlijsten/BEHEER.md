# Beheer en bevriezing

Een geaccepteerde v1 wordt nooit overschreven. Correcties krijgen een nieuwe map `v2` en een expliciet correctieregister. De PR-controle vergelijkt alle bestaande v1-bestanden met de vertrouwde basiscommit, zodat een gewijzigde bronlijst of afbeelding plus gewijzigde hash in dezelfde PR niet ongemerkt slaagt. De manifesthashes controleren de interne integriteit.

Git en SHA-256 garanderen op zichzelf geen absolute onveranderlijkheid. Bescherm `main` met verplichte review, geen directe pushes en een verplichte integriteitsjob. Deze repositoryinstellingen zijn niet gewijzigd. De controle geldt pas als vereiste statuscheck wanneer de beheerder dat in GitHub instelt.

De definitieve vervanging van uitsluitend `bronlijsten/1983/v1/` gebruikt een expliciete, handmatig aan te roepen uitzondering in `controleer-pr.py`. Die uitzondering controleert de vaste vijfdelige bestandsset, de PDF-hash, de manifesthashes en dat geen ander bestaand bronpakket is gewijzigd. De reguliere workflow roept deze uitzondering niet aan. Na acceptatie geldt daardoor automatisch weer de normale bevriezing voor de nieuwe 1983-v1. Een correctie moet in `v2` worden aangebracht.

De eenmalige vervanging van uitsluitend `bronlijsten/1996-2012/v1/` heeft een eigen, eveneens handmatig aan te roepen uitzondering (`--eenmalige-vervanging-1996-2012`). Deze controleert dezelfde vaste vijfdelige bestandsset, de specifieke PDF-hash en de interne manifesthashes. De reguliere integriteitsworkflow gebruikt deze uitzondering niet. Na acceptatie valt de nieuwe 1996/2012-v1 onder de gewone bevriezing; latere correcties horen in `v2`.
