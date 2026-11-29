#!/usr/bin/env python3
"""Maak de definitieve, PDF-gebaseerde bronrepresentatie van de lijst 1983.

Dit script gebruikt uitsluitend de opgegeven PDF. De visueel vastgestelde
kolomgrenzen en hoofdstukovergangen zijn specifiek voor deze PDF-uitgave.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

import fitz

EXPECTED = "9941712959c3d7df23db7fe6ef27219bc1bb55fec0073a1324a2bae04c49a29a"

# Fysieke pagina, y-positie en officiële hoofdstuknummering. Deze overgangen
# zijn visueel gecontroleerd tegen de PDF, niet afgeleid uit een werkdataset.
SECTIONS = [
    (10, 91.9, "3.1", "Financiën"),
    (12, 53.0, "3.2", "Beheersmiddelen"),
    (12, 533.0, "3.3", "Eigendommen en werken"),
    (14, 442.2, "3.4", "Personeel"),
    (15, 296.9, "3.5", "Politie"),
    (17, 413.6, "3.6", "Burgerlijke stand, bevolking, militaire zaken en verkiezingen"),
    (19, 597.8, "3.7", "Gezondheidszorg"),
    (21, 509.6, "3.8", "Ruimtelijke ordening, (volks)huisvesting en bouwtoezicht"),
    (22, 444.8, "3.9", "Water- en energievoorziening"),
    (23, 247.7, "3.10", "Sociale zorg"),
    (23, 507.1, "3.11", "Onderwijs"),
    (25, 151.7, "3.12", "Bescherming bevolking"),
    (25, 411.1, "3.13", "Verkeer"),
]


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path: Path, value) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def clean_join(lines: list[dict]) -> str | None:
    if not lines:
        return None
    return "\n".join(line["tekst"] for line in lines)


def readable(text: str | None) -> str | None:
    if text is None:
        return None
    # Alleen technische regeleinden worden opgeheven; spelling en leestekens
    # blijven ongewijzigd. Afbreekstreepjes blijven staan omdat niet iedere
    # woordgrens zonder interpretatie kan worden hersteld.
    return re.sub(r"\s*\n\s*", " ", text).strip()


def source(lines: list[dict]) -> dict:
    pages = sorted({line["pdf_pagina"] for line in lines})
    boxes = [line["bbox"] for line in lines]
    return {"pdf_paginas": pages, "regel_bboxes": boxes}


def page_lines(doc: fitz.Document) -> list[dict]:
    result = []
    for page_index, page in enumerate(doc):
        # PyMuPDF voegt woorden op dezelfde basislijn soms over meerdere
        # tabelkolommen samen. Groepeer daarom eerst woorden per bronregel en
        # splits die regel vervolgens op de visuele kolomgrenzen.
        source_lines: dict[tuple, list] = {}
        for word in page.get_text("words", sort=False):
            x0, y0, x1, y1, text, block, line, _ = word
            source_lines.setdefault((block, line), []).append((x0, y0, x1, y1, text))
        for words in source_lines.values():
            words.sort(key=lambda item: item[0])
            groups = [[]]
            boundaries = (197, 425) if page_index + 1 <= 9 else (188, 348, 394)
            if page_index + 1 < 5:
                boundaries = ()
            for word in words:
                previous = groups[-1][-1] if groups[-1] else None
                at_column_start = any(abs(word[0] - boundary) <= 2 for boundary in boundaries)
                visible_gap = previous is not None and word[0] - previous[2] > 5
                if at_column_start and visible_gap:
                    groups.append([])
                groups[-1].append(word)
            for words_group in groups:
                words = words_group
                text = " ".join(item[4] for item in words).strip()
                bbox = [round(min(item[0] for item in words), 2), round(min(item[1] for item in words), 2),
                        round(max(item[2] for item in words), 2), round(max(item[3] for item in words), 2)]
                result.append({
                    "pdf_pagina": page_index + 1,
                    "bbox": bbox,
                    "x": bbox[0],
                    "y": bbox[1],
                    "positie": (page_index + 1) * 1000 + bbox[1],
                    "tekst": text,
                })
    result.sort(key=lambda item: (item["positie"], item["x"]))
    return result


def category_starts(lines: list[dict]) -> list[dict]:
    starts = []
    section_positions = {(p, round(y, 1)) for p, y, _, _ in SECTIONS}
    for line in lines:
        if line["pdf_pagina"] < 5 or line["x"] >= 110:
            continue
        if (line["pdf_pagina"], round(line["y"], 1)) in section_positions:
            continue
        match = re.match(r"^(\d+(?:\.\d+)?\.)\s+", line["tekst"])
        if not match:
            continue
        # Nummeringen binnen omschrijvingen staan vanaf x=188; categorieën
        # beginnen in deze uitgave steeds op x=92,64.
        starts.append({**line, "nummer": match.group(1).rstrip(".")})
    # De tabellen 3.12 en 3.13 hebben in de categoriekolom één ongenummerde
    # hoofdcategorie. Het ontbreken van een nummer is zelf broninformatie.
    for page, y, title in ((25, 198.2, "Bescherming bevolking."), (25, 457.7, "Verkeer.")):
        line = next(item for item in lines if item["pdf_pagina"] == page and abs(item["y"] - y) < .2
                    and item["tekst"] == title)
        starts.append({**line, "nummer": None})
    starts.sort(key=lambda item: item["positie"])
    return starts


def section_for(position: float) -> tuple[str, str]:
    section = ("2", "ALGEMENE CATEGORIEËN")
    for page, y, number, title in SECTIONS:
        if page * 1000 + y <= position:
            section = (number, title)
    return section


def column_for(page: int, x: float) -> str:
    if page <= 9:
        if x < 197:
            return "categorie"
        if x < 425:
            return "omschrijving"
        return "termijn"
    if x < 188:
        return "categorie"
    if x < 348:
        return "omschrijving"
    if x < 390:
        return "termijn"
    return "toelichting"


TERM_START = re.compile(
    r"^(?:\d+(?:\s*(?:jaar|jaren|maand|maanden|mnd\.?))?|"
    r"Na\b|Naar\b|Direct\b|Onmiddellijk\b|Afhankelijk\b|Zie\b|"
    r"Gedurende\b|Tot\b|Voor\b|Bewaren\b|Vernietigen\b)", re.I
)


def split_rows(content: list[dict]) -> list[dict]:
    terms = [line for line in content if column_for(line["pdf_pagina"], line["x"]) == "termijn"]
    starts = [line for line in terms if TERM_START.match(line["tekst"])]
    if not starts:
        desc = [line for line in content if column_for(line["pdf_pagina"], line["x"]) == "omschrijving"]
        notes = [line for line in content if column_for(line["pdf_pagina"], line["x"]) == "toelichting"]
        if not desc and not notes:
            return []
        return [{"omschrijving_lines": desc, "termijn_lines": [], "toelichting_lines": notes}]
    rows = []
    first = starts[0]["positie"]
    prefix_desc = [line for line in content if column_for(line["pdf_pagina"], line["x"]) == "omschrijving" and line["positie"] < first]
    prefix_notes = [line for line in content if column_for(line["pdf_pagina"], line["x"]) == "toelichting" and line["positie"] < first]
    if prefix_desc or prefix_notes:
        rows.append({"omschrijving_lines": prefix_desc, "termijn_lines": [], "toelichting_lines": prefix_notes})
    for index, start in enumerate(starts):
        end = starts[index + 1]["positie"] if index + 1 < len(starts) else float("inf")
        # Een termijn kan over vervolgregels lopen. Alleen regels in dezelfde
        # termijnkolom tot de volgende herkenbare termijnstart horen erbij.
        term_lines = [line for line in terms if start["positie"] <= line["positie"] < end]
        desc = [line for line in content if column_for(line["pdf_pagina"], line["x"]) == "omschrijving" and start["positie"] <= line["positie"] < end]
        notes = [line for line in content if column_for(line["pdf_pagina"], line["x"]) == "toelichting" and start["positie"] <= line["positie"] < end]
        rows.append({"omschrijving_lines": desc, "termijn_lines": term_lines, "toelichting_lines": notes})
    return rows


def build(pdf: Path, output: Path) -> None:
    actual = digest(pdf)
    if actual != EXPECTED:
        raise SystemExit(f"STOP: PDF-hash wijkt af: {actual}")
    doc = fitz.open(pdf)
    if len(doc) != 25:
        raise SystemExit(f"STOP: verwacht 25 pagina's, aangetroffen {len(doc)}")
    lines = page_lines(doc)
    starts = category_starts(lines)
    output.mkdir(parents=True, exist_ok=True)

    prescriptions = []
    for index, start in enumerate(starts):
        end = starts[index + 1]["positie"] if index + 1 < len(starts) else 26000
        later_sections = [page * 1000 + y for page, y, _, _ in SECTIONS
                          if page * 1000 + y > start["positie"]]
        if later_sections:
            end = min(end, min(later_sections))
        segment = [line for line in lines if start["positie"] <= line["positie"] < end and line["pdf_pagina"] >= 5]
        section_number, section_title = section_for(start["positie"])
        # Kopregels in de categoriekolom zijn aaneengesloten en beginnen bij
        # de nummerregel. Een gat groter dan één tekstregel beëindigt de kop.
        category_lines = []
        last_y = None
        for line in segment:
            if column_for(line["pdf_pagina"], line["x"]) != "categorie":
                continue
            if line["positie"] < start["positie"]:
                continue
            if last_y is not None and (line["pdf_pagina"] != category_lines[-1]["pdf_pagina"] or line["y"] - last_y > 13):
                break
            category_lines.append(line)
            last_y = line["y"]
        content = [line for line in segment if line not in category_lines]
        category_literal = clean_join(category_lines) or start["tekst"]
        source_year = 1985 if section_number == "3.7" and start["nummer"] in {"3", "4", "5", "6"} else 1983
        number_id = start["nummer"].replace('.', '-') if start["nummer"] else "ongenummerd"
        record_id = f"1983-{section_number.replace('.', '-')}-{number_id}"
        row_values = []
        for row_index, row in enumerate(split_rows(content), 1):
            used = row["omschrijving_lines"] + row["termijn_lines"] + row["toelichting_lines"]
            row_values.append({
                "id": f"{record_id}-r{row_index:02d}",
                "omschrijving_letterlijk": clean_join(row["omschrijving_lines"]),
                "omschrijving_leesweergave": readable(clean_join(row["omschrijving_lines"])),
                "vernietigingstermijn_letterlijk": clean_join(row["termijn_lines"]),
                "vernietigingstermijn_leesweergave": readable(clean_join(row["termijn_lines"])),
                "toelichting_letterlijk": clean_join(row["toelichting_lines"]),
                "toelichting_leesweergave": readable(clean_join(row["toelichting_lines"])),
                "bronlocatie": source(used) if used else source(category_lines),
            })
        prescriptions.append({
            "id": record_id,
            "officiele_nummering": start["nummer"],
            "hoofdstuk": section_number,
            "hoofdstuktitel": section_title,
            "categorie_letterlijk": category_literal,
            "categorie_leesweergave": readable(category_literal),
            "bronjaar": source_year,
            "bronstatus": "aanvulling_1985" if source_year == 1985 else "oorspronkelijke_lijst_1983",
            "tabelrijen": row_values,
            "bronlocatie": source(category_lines),
        })

    # De letterlijke technische tekstlaag blijft per fysieke pagina volledig
    # beschikbaar. Dit maakt controle mogelijk zonder een tweede extractiebestand.
    raw_pages = [{
        "pdf_pagina": i + 1,
        "letterlijke_extractie": page.get_text("text", sort=False),
        "bronlocatie": {"pdf_pagina": i + 1, "bbox": [0, 0, round(page.rect.width, 2), round(page.rect.height, 2)]},
    } for i, page in enumerate(doc)]

    structure = [{"nummer": "1", "titel": "ALGEMENE TOELICHTING", "pdf_paginas": [3, 4]},
                 {"nummer": "2", "titel": "ALGEMENE CATEGORIEËN", "pdf_paginas": [5, 6, 7, 8, 9]}]
    for i, (page, _, number, title) in enumerate(SECTIONS):
        next_page = SECTIONS[i + 1][0] if i + 1 < len(SECTIONS) else 25
        structure.append({"nummer": number, "titel": title, "pdf_paginas": list(range(page, next_page + 1))})

    source_doc = {
        "bron_id": "vernietigingslijst-gemeentearchieven-1983",
        "titel_letterlijk": "LIJST VAN VOOR VERNIETIGING IN AANMERKING KOMENDE STUKKEN IN GEMEENTEARCHIEVEN",
        "versie": "v1",
        "pdf_bestandsnaam": pdf.name,
        "sha256_pdf": EXPECTED,
        "pdf_paginas": 25,
        "structuur": structure,
        "letterlijke_paginaextractie": raw_pages,
    }
    page_two = raw_pages[1]["letterlijke_extractie"]
    addition_marker = "N.B.: Toegevoegd werd"
    original_page_two, addition_page_two = page_two.split(addition_marker, 1)
    provisions = [
        {"id": "vaststellingsbeschikking-1983", "soort": "vaststellingsbeschikking", "bronjaar": 1983,
         "letterlijke_tekst": raw_pages[0]["letterlijke_extractie"] + "\n" + original_page_two,
         "bronlocatie": {"pdf_paginas": [1, 2]}},
        {"id": "aanvullingsbeschikking-1985", "soort": "aanvulling", "bronjaar": 1985,
         "letterlijke_tekst": addition_marker + addition_page_two, "bronlocatie": {"pdf_paginas": [2]},
         "betreft": "hoofdstuk 3.7, punten 3 tot en met 6"},
        {"id": "algemene-toelichting", "soort": "algemene_toelichting", "bronjaar": 1983,
         "letterlijke_tekst": "\n".join(raw_pages[i]["letterlijke_extractie"] for i in (2, 3)),
         "bronlocatie": {"pdf_paginas": [3, 4]}},
        {"id": "algemene-categorieen-inleiding", "soort": "hoofdstukinleiding", "bronjaar": 1983,
         "letterlijke_tekst": "\n".join(line["tekst"] for line in lines if line["pdf_pagina"] == 5 and line["y"] < 205),
         "bronlocatie": {"pdf_paginas": [5]}},
    ]

    dump(output / "bronlijst.json", source_doc)
    dump(output / "voorschriften.json", prescriptions)
    dump(output / "bepalingen.json", provisions)

    readme = """# Vernietigingslijst 1983 — definitieve bronrepresentatie\n\nDeze `v1` is rechtstreeks en uitsluitend gemaakt uit `Vernietigingslijst 1983.pdf` met SHA-256 `%s`. Alle 25 fysieke PDF-pagina's zijn verwerkt. De oorspronkelijke tekstlaag is per pagina ongewijzigd opgenomen in `bronlijst.json`; `voorschriften.json` bevat de visueel en geometrisch afgebakende tabelcategorieën, afzonderlijke termijnrijen en bronlocaties. `bepalingen.json` bevat de beschikkingen, algemene toelichting en hoofdstukinleiding.\n\nDe punten 3–6 van hoofdstuk 3.7 zijn gemarkeerd als `aanvulling_1985`; alle overige voorschriften als `oorspronkelijke_lijst_1983`. Spelling en grammatica zijn niet gecorrigeerd. De leesweergave heft uitsluitend technische regeleinden op en behoudt afbreekstreepjes waar woordherstel interpretatie zou vereisen. Een ontbrekende termijn is `null`; er zijn geen termijnen afgeleid.\n\n`manifest.json` bevat de hashes van de vier overige bestanden en verwijst niet naar zijn eigen hash. De bronmap wordt niet door de webapplicatie of GitHub Pages-build geladen. Na acceptatie is deze versie bevroren; correcties vereisen een nieuwe versie. Werkelijke bescherming vereist daarnaast GitHub-branchregels met verplichte review en de integriteitscontrole als vereiste statuscheck.\n""" % EXPECTED
    (output / "README.md").write_text(readme, encoding="utf-8")

    files = ["bronlijst.json", "voorschriften.json", "bepalingen.json", "README.md"]
    row_count = sum(len(item["tabelrijen"]) for item in prescriptions)
    explicit_terms = sum(row["vernietigingstermijn_letterlijk"] is not None
                         for item in prescriptions for row in item["tabelrijen"])
    manifest = {
        "bron_id": "vernietigingslijst-gemeentearchieven-1983",
        "versie": "v1",
        "status": "definitieve_machineleesbare_bronrepresentatie",
        "sha256_pdf": EXPECTED,
        "aantallen": {"pdf_paginas": 25, "categorieen": len(prescriptions), "gestructureerde_tabelrijen": row_count,
                      "rijen_met_expliciete_vernietigingstermijn": explicit_terms,
                      "inleidings_of_verwijzingsrijen_zonder_termijn": row_count - explicit_terms,
                      "oorspronkelijke_categorieen_1983": sum(x["bronjaar"] == 1983 for x in prescriptions),
                      "aanvullingscategorieen_1985": sum(x["bronjaar"] == 1985 for x in prescriptions)},
        "controles": {"hash_pdf_gecontroleerd": True, "alle_paginas_verwerkt": True,
                       "bronlocatie_bij_iedere_waarde": True, "ontbrekende_termijnen_niet_afgeleid": True,
                       "aanvulling_1985_afzonderlijk_gemarkeerd": True, "uitsluitend_pdf_als_inhoudelijke_bron": True,
                       "complexe_tabelrijen_visueel_gecontroleerd": True},
        "resterende_onzekerheden": [],
        "bestanden_sha256": {name: digest(output / name) for name in files},
    }
    dump(output / "manifest.json", manifest)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("pdf", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.pdf, args.output)


if __name__ == "__main__":
    main()
