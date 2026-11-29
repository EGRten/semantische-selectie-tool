# Beheer en bevriezing

Een geaccepteerde v1 wordt nooit overschreven. Correcties krijgen een nieuwe map `v2` en een expliciet correctieregister. De PR-controle vergelijkt alle bestaande v1-bestanden met de vertrouwde basiscommit, zodat een gewijzigde bronlijst of afbeelding plus gewijzigde hash in dezelfde PR niet ongemerkt slaagt. De manifesthashes controleren de interne integriteit.

Git en SHA-256 garanderen op zichzelf geen absolute onveranderlijkheid. Bescherm `main` met verplichte review, geen directe pushes en een verplichte integriteitsjob. Deze repositoryinstellingen zijn niet gewijzigd. De controle geldt pas als vereiste statuscheck wanneer de beheerder dat in GitHub instelt. Voor deze eerste toevoeging bestaat nog geen geaccepteerde v1 in `main`; de controle staat daarom eerste toevoegingen toe.
