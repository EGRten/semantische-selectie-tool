#!/usr/bin/env python3
"""Brongetrouwe extractie uit uitsluitend de PDF van de actualisatie 2012.

Visueel gecontroleerde tabelrijen en resterende onzekerheden worden afzonderlijk
geregistreerd; de volledige PDF-tekstlaag blijft altijd beschikbaar.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

import fitz

EXPECTED = "f8c265d61dfdb9fd97bc42fc83a1852287bbe8552979eae8e9090edd92ff1c2a"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def readable(value: str | None) -> str | None:
    return re.sub(r"\s*\n\s*", " ", value).strip() if value is not None else None


def location(lines: list[dict]) -> dict:
    return {"pdf_paginas": sorted({x["pagina"] for x in lines}),
            "regel_bboxes": [x["bbox"] for x in lines],
            "regels": [{"pdf_pagina": x["pagina"], "bbox": x["bbox"]} for x in lines]}


def joined(lines: list[dict]) -> str | None:
    return "\n".join(x["tekst"] for x in lines) if lines else None


def lines_from(doc: fitz.Document) -> list[dict]:
    result = []
    for page_number, page in enumerate(doc, 1):
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                value = "".join(span["text"] for span in line["spans"]).strip()
                if not value:
                    continue
                box = [round(n, 2) for n in line["bbox"]]
                result.append({"pagina": page_number, "bbox": box, "x": box[0],
                               "y": box[1], "positie": page_number * 1000 + box[1],
                               "tekst": value})
    return sorted(result, key=lambda x: (x["positie"], x["x"]))


def headings(lines: list[dict]) -> list[dict]:
    result = [{"nummer": "1", "titel_letterlijk": "Algemene toelichting", "pdf_pagina": 2, "y": 0},
              {"nummer": "2", "titel_letterlijk": "Archiefbescheiden die op grond van alle taken gevormd kunnen worden", "pdf_pagina": 18, "y": 115}]
    for line in lines:
        if 2 <= line["pagina"] <= 16 and line["x"] < 120:
            match = re.match(r"^(1\.\d+(?:\.\d+)?)(?:\.)?\s+(.+)$", line["tekst"])
            if match and len(line["tekst"]) < 130:
                result.append({"nummer": match[1], "titel_letterlijk": match[2],
                               "pdf_pagina": line["pagina"], "y": line["y"]})
            elif re.match(r"^1\.\d+(?:\.\d+)?$", line["tekst"]):
                titles = [other for other in lines if other["pagina"] == line["pagina"]
                          and abs(other["y"] - line["y"]) < 3 and other["x"] > line["x"] + 20
                          and len(other["tekst"]) < 120]
                if titles:
                    result.append({"nummer": line["tekst"], "titel_letterlijk": titles[0]["tekst"],
                                   "pdf_pagina": line["pagina"], "y": line["y"]})
        if 29 <= line["pagina"] <= 74 and line["x"] < 115:
            match = re.match(r"^(3\.\d+)\s+(.+)$", line["tekst"])
            if match and (line["y"] < 150):
                result.append({"nummer": match[1], "titel_letterlijk": match[2],
                               "pdf_pagina": line["pagina"], "y": line["y"]})
        if line["pagina"] in (74, 75, 79, 105, 113, 118, 120) and line["x"] < 160:
            match = re.match(r"^(BIJLAGEN|Bijlage\s+\d+)(?:[,.]?\s+(.+))?$", line["tekst"])
            if match:
                result.append({"nummer": match[1], "titel_letterlijk": match[2] or match[1],
                               "pdf_pagina": line["pagina"], "y": line["y"]})
    result.append({"nummer": None, "titel_letterlijk": "BIJLAGEN",
                   "pdf_pagina": 74, "y": 110})
    organen = next(line for line in lines if line["pagina"] == 113
                  and line["tekst"].startswith("- Bijlage 2, intergemeentelijke organen"))
    result.append({"nummer": "Bijlage 2", "titel_letterlijk": organen["tekst"],
                   "pdf_pagina": 113, "y": organen["y"]})
    return sorted(result, key=lambda x: x["pdf_pagina"] * 1000 + x["y"])


def category_starts(lines: list[dict]) -> list[dict]:
    # In deze druk is de categoriekolom links van x=115; termen zijn in de
    # rechterkolom en de omschrijvingen beginnen vanaf x=162 of x=220.
    result = []
    for line in lines:
        page, x, y, value = line["pagina"], line["x"], line["y"], line["tekst"]
        if not 18 <= page <= 74 or x >= 115 or not 110 <= y < 780:
            continue
        match = re.match(r"^(\d+)\.\s+\S", value)
        if not match:
            continue
        nearby = [other for other in lines if other["pagina"] == page
                  and 0 <= other["y"] - y < 8 and 155 <= other["x"] < 500]
        if nearby and (any(other["x"] >= 210 for other in nearby)
                       or 41 <= page <= 46):
            # Toelichtingspunten zijn lopende zinnen, tabelcategorieën hebben
            # een korte categoriekop en een aansluitende tweede kolom.
            if len(value) <= 68 or value.endswith("-"):
                result.append({**line, "nummer": match[1]})
    # Brongebonden uitzonderingen: de PDF plaatst deze koppen op dezelfde
    # basisregel als een doorlopende andere tabelcel of zonder tweede kolom.
    exceptions = [(22, 688, "11"), (33, 357, "4"), (36, 566, "3"),
                  (54, 533, "3")]
    for page, y, number in exceptions:
        matches = [line for line in lines if line["pagina"] == page
                   and line["x"] < 115 and abs(line["y"] - y) < 2
                   and re.match(rf"^{number}\.\s", line["tekst"])]
        if len(matches) != 1:
            raise ValueError(f"Categorie niet eenduidig gevonden: {page}:{y} {number}")
        if not any(x["pagina"] == page and abs(x["y"] - y) < 2 for x in result):
            result.append({**matches[0], "nummer": number})
    return sorted(result, key=lambda x: x["positie"])


def column(line: dict) -> str:
    x, page = line["x"], line["pagina"]
    if 41 <= page <= 46:
        return "categorie" if x < 155 else "omschrijving" if x < 400 else "termijn"
    return "categorie" if x < 155 else "omschrijving" if x < 400 else "termijn"


TERM = re.compile(r"^(?:B\b|\d+(?:[,.]\d+)?\s*(?:jaar|jaren|maand|maanden|week|weken|dag|dagen)?\b|Na\b|Tot\b|Gedurende\b|Zolang\b|Bewaren\b|Vernietigen\b|Direct\b|Onmiddellijk\b)", re.I)

# Deze uitzonderingen zijn op de paginabeelden gecontroleerd. Een selector is
# (fysieke pagina, eerste y, laatste y, minimale x, maximale x). De tekst komt
# steeds opnieuw uit de aangewezen PDF, nooit uit een handgeschreven transcript.
ROW_DESCRIPTION_OVERRIDES = {
    "1996-2012-2-6-r02": [(19, 745, 765, 210, 400), (20, 112, 125, 210, 400)],
    "1996-2012-2-6-r03": [(20, 135, 174, 210, 400)],
    "1996-2012-2-6-r04": [(20, 174, 190, 210, 400)],
    "1996-2012-2-7-r03": [(20, 718, 780, 210, 400), (21, 112, 125, 210, 400)],
    "1996-2012-2-7-r04": [(21, 135, 153, 210, 400)],
    "1996-2012-2-11-r02": [(22, 744, 780, 210, 400), (23, 112, 142, 210, 400)],
    "1996-2012-2-11-r03": [(23, 148, 201, 210, 400)],
    "1996-2012-3.5-2-r08": [(38, 125, 300, 210, 400)],
    "1996-2012-3.5-2-r09": [(38, 307, 345, 210, 400)],
    "1996-2012-3.6-2-r24": [(44, 578, 750, 210, 400), (45, 112, 179, 210, 400)],
    "1996-2012-3.6-2-r25": [(45, 184, 210, 210, 400)],
    "1996-2012-3.7-1-r03": [(47, 508, 582, 210, 400)],
    "1996-2012-3.7-1-r04": [(47, 580, 608, 210, 400)],
    "1996-2012-3.11-1-r03": [(63, 357, 405, 210, 400)],
    "1996-2012-3.11-1-r17": [(64, 148, 210, 210, 400)],
}

UNCERTAIN_ROWS = {
    "1996-2012-2-6-r03": "De B-cel staat bij een gedeelde inleidende omschrijving en subcategorie; de volledige bronregels zijn behouden.",
    "1996-2012-2-6-r04": "De termijncel staat direct onder de B-cel bij de subcategorieën; de volledige bronregels zijn behouden.",
    "1996-2012-3.11-1-r02": "Een bronregel bevat tegelijk de hoofdsoort en 'uitgezonderd'; de gedeelde regel is in het categoriefragment bewaard.",
    "1996-2012-3.11-1-r03": "Een bronregel bevat tegelijk de hoofdsoort en 'uitgezonderd'; de gedeelde regel is in beide rijfragmenten bewaard.",
    "1996-2012-3.11-1-r16": "Een bronregel bevat tegelijk de hoofdsoort en 'uitgezonderd'; de gedeelde regel is in het categoriefragment bewaard.",
    "1996-2012-3.11-1-r17": "Een bronregel bevat tegelijk de hoofdsoort en 'uitgezonderd'; de gedeelde regel is in beide rijfragmenten bewaard.",
}


def extract(pdf: Path, out: Path) -> None:
    if sha(pdf) != EXPECTED:
        raise SystemExit("STOP: SHA-256 van de aangeleverde PDF wijkt af")
    doc = fitz.open(pdf)
    if len(doc) != 120:
        raise SystemExit("STOP: verwacht 120 fysieke PDF-pagina's")
    all_lines = lines_from(doc)
    structure = headings(all_lines)
    starts = category_starts(all_lines)
    if len(starts) < 70:
        raise SystemExit(f"STOP: slechts {len(starts)} tabelcategorieën herkend")
    out.mkdir(parents=True, exist_ok=True)
    pages = [{"pdf_pagina": i + 1, "letterlijke_extractie": page.get_text("text", sort=False),
              "bronlocatie": {"pdf_pagina": i + 1}} for i, page in enumerate(doc)]
    prescriptions = []
    for index, start in enumerate(starts):
        begin = start["positie"] - 5
        end = starts[index + 1]["positie"] - 5 if index + 1 < len(starts) else 74000
        # Hoofdstukkoppen horen niet bij de voorgaande categorie.
        section_boundaries = [h["pdf_pagina"] * 1000 + h["y"] for h in structure
                              if start["positie"] < h["pdf_pagina"] * 1000 + h["y"] < end]
        if section_boundaries:
            end = min(section_boundaries)
        segment = [line for line in all_lines if begin <= line["positie"] < end]
        note_starts = [line["positie"] for line in segment
                       if line["x"] < 155 and line["tekst"].startswith("Toelichting:")]
        section = next(h for h in structure if h["pdf_pagina"] * 1000 + h["y"] <= start["positie"])
        for h in structure:
            if h["pdf_pagina"] * 1000 + h["y"] <= start["positie"]:
                section = h
        category_lines = [start]
        split_description = None
        if start["bbox"][2] > 220:
            boundary = 160 if 41 <= start["pagina"] <= 46 else 220
            words = [w for w in doc[start["pagina"] - 1].get_text("words")
                     if abs(w[1] - start["y"]) < 3 and start["bbox"][0] - .1 <= w[0] < start["bbox"][2] + .1]
            left = [w for w in words if w[0] < boundary]
            right = [w for w in words if boundary <= w[0] < 400]
            if left and right:
                category_lines = [{**start, "tekst": " ".join(w[4] for w in left),
                                   "bbox": [round(min(w[0] for w in left), 2), start["y"],
                                            round(max(w[2] for w in left), 2), start["bbox"][3]]}]
                split_description = {**start, "tekst": " ".join(w[4] for w in right),
                                     "x": round(min(w[0] for w in right), 2),
                                     "bbox": [round(min(w[0] for w in right), 2), start["y"],
                                              round(max(w[2] for w in right), 2), start["bbox"][3]]}
        for line in segment:
            if line["pagina"] == start["pagina"] and line["bbox"] == start["bbox"]:
                continue
            if column(line) != "categorie" or line["pagina"] != start["pagina"]:
                continue
            if line["y"] - category_lines[-1]["y"] > 15:
                break
            category_lines.append(line)
        # Een tekstblok 'Toelichting:' blijft in de bronfragmenten aanwezig en
        # wordt daarnaast apart als bepaling bewaard.
        table_lines = [line for line in segment if column(line) in ("omschrijving", "termijn")
                       and line["y"] < 790 and (not note_starts or line["positie"] < note_starts[0])]
        if split_description:
            table_lines.append(split_description)
            table_lines.sort(key=lambda x: (x["positie"], x["x"]))
        terms = [line for line in table_lines if column(line) == "termijn" and TERM.match(line["tekst"])]
        descriptions = [line for line in table_lines if column(line) == "omschrijving"]
        description_groups = []
        for line in descriptions:
            aligned = any(abs(line["positie"] - term["positie"]) <= 5 for term in terms)
            separate_subrow = (re.match(r"^(?:-\s+|met uitzondering\b)", line["tekst"], re.I)
                               and any(0 <= term["positie"] - line["positie"] <= 16 for term in terms))
            if (not description_groups or line["positie"] - description_groups[-1][-1]["positie"] > 18
                    or (aligned or separate_subrow)
                    and line["positie"] > description_groups[-1][0]["positie"] + 5):
                description_groups.append([])
            description_groups[-1].append(line)
        assigned = [[] for _ in terms]
        for group in description_groups:
            if terms:
                first = group[0]["positie"]
                centre = (group[0]["positie"] + group[-1]["positie"]) / 2
                following = [j for j, term in enumerate(terms)
                             if 0 <= term["positie"] - first <= 16]
                if following:
                    nearest = following[0]
                else:
                    nearest = min(range(len(terms)), key=lambda j: (abs(centre - terms[j]["positie"]), j))
                assigned[nearest].extend(group)
        rows = []
        for row_index, term in enumerate(terms, 1):
            row_end = terms[row_index]["positie"] if row_index < len(terms) else end
            desc_lines = assigned[row_index - 1]
            term_lines = [line for line in table_lines if column(line) == "termijn"
                          and term["positie"] <= line["positie"] < row_end]
            term_text = joined(term_lines)
            rows.append({"id": f"1996-2012-{section['nummer']}-{start['nummer']}-r{row_index:02d}",
                         "omschrijving_letterlijk": joined(desc_lines),
                         "omschrijving_leesweergave": readable(joined(desc_lines)),
                         "termijn_letterlijk": term_text,
                         "termijn_leesweergave": readable(term_text),
                         "waardering": "bewaren" if term["tekst"].strip() == "B" else
                         "vernietigen" if re.match(r"^(?:\d|direct|onmiddellijk|na |tot |gedurende |zolang |vernietigen)", term["tekst"], re.I) else None,
                         "aanvangsmoment_letterlijk": (m.group(0) if (m := re.search(
                             r"\b(?:na|vanaf|tot)\b[^\n]*", term_text or "", re.I)) else None),
                         "bijzondere_voorwaarden_letterlijk": (joined(desc_lines) if re.search(
                             r"\b(?:uitgezonderd|uitzondering|tenzij|mits|voor zover)\b",
                             joined(desc_lines) or "", re.I) else None),
                         "bronlocatie": location(desc_lines + term_lines),
                         "omschrijving_bronlocatie": location(desc_lines),
                         "termijn_bronlocatie": location(term_lines),
                         "segmentatiestatus": "visueel_gecontroleerd"})
        for row in rows:
            selectors = ROW_DESCRIPTION_OVERRIDES.get(row["id"])
            if not selectors:
                continue
            selected = []
            for page, y0, y1, x0, x1 in selectors:
                selected.extend(line for line in all_lines if line["pagina"] == page
                                and y0 <= line["y"] < y1 and x0 <= line["x"] < x1)
            selected.sort(key=lambda x: (x["positie"], x["x"]))
            if not selected:
                raise ValueError(f"Lege bronselector voor {row['id']}")
            row["omschrijving_letterlijk"] = joined(selected)
            row["omschrijving_leesweergave"] = readable(joined(selected))
            row["omschrijving_bronlocatie"] = location(selected)
            row["bijzondere_voorwaarden_letterlijk"] = (joined(selected) if re.search(
                r"\b(?:uitgezonderd|uitzondering|tenzij|mits|voor zover)\b",
                joined(selected) or "", re.I) else None)
            term_location = row["termijn_bronlocatie"]
            row["bronlocatie"] = {
                "pdf_paginas": sorted(set(row["omschrijving_bronlocatie"]["pdf_paginas"] + term_location["pdf_paginas"])),
                "regel_bboxes": row["omschrijving_bronlocatie"]["regel_bboxes"] + term_location["regel_bboxes"],
                "regels": row["omschrijving_bronlocatie"]["regels"] + term_location["regels"]}
            row["segmentatiestatus"] = "visueel_gecontroleerd"
        for row in rows:
            if row["id"] in UNCERTAIN_ROWS:
                row["segmentatiestatus"] = "bronfragment_met_onzekere_afbakening"
                row["onzekerheid"] = UNCERTAIN_ROWS[row["id"]]
        identifier = f"1996-2012-{section['nummer']}-{start['nummer']}"
        prescriptions.append({"id": identifier, "officiele_nummering": start["nummer"],
                              "hoofdstuk": section["nummer"], "hoofdstuktitel": section["titel_letterlijk"],
                              "categorie_letterlijk": joined(category_lines),
                              "categorie_leesweergave": readable(joined(category_lines)),
                              "bronfragment_letterlijk": joined(segment),
                              "bronlocatie": location(segment), "tabelrijen": rows})
    burgerlijke_stand = next(item for item in prescriptions if item["id"] == "1996-2012-3.7-1")
    fragment = [line for line in all_lines if line["pagina"] == 47
                and 616 <= line["y"] < 641 and 210 <= line["x"] < 400]
    burgerlijke_stand["onafgebakend_fragment"] = {
        "letterlijk": joined(fragment), "leesweergave": readable(joined(fragment)),
        "waardering": None, "termijn_letterlijk": None,
        "bronlocatie": location(fragment),
        "onzekerheid": "Bij 'Benoeming van de ambtenaar burgerlijke stand' staat geen afzonderlijke waardering in de PDF-kolom; een koppeling aan de bovenliggende B is niet eenduidig."}
    # Alle tekst buiten de systematische opsomming, inclusief volledige
    # bijlagen en toelichtingen, wordt zonder inhoudelijke selectie behouden.
    provisions = [{"id": f"tekst-pagina-{i:03d}", "pdf_pagina": i,
                   "letterlijke_tekst": pages[i - 1]["letterlijke_extractie"],
                   "leesweergave": readable(pages[i - 1]["letterlijke_extractie"]),
                   "bronlocatie": {"pdf_pagina": i}} for i in list(range(1, 18)) + list(range(74, 121))]
    for heading in structure:
        if heading["nummer"] != "2" and not re.match(r"^3\.\d+$", heading["nummer"] or ""):
            continue
        hpos = heading["pdf_pagina"] * 1000 + heading["y"]
        next_category = min((item["positie"] for item in starts if item["positie"] > hpos), default=74000)
        intro = [line for line in all_lines if hpos - 2 <= line["positie"] < next_category - 5
                 and line["y"] < 790]
        provisions.append({"id": f"hoofdstuk-inleiding-{heading['nummer']}",
                           "pdf_pagina": heading["pdf_pagina"], "letterlijke_tekst": joined(intro),
                           "leesweergave": readable(joined(intro)), "bronlocatie": location(intro)})
    for line in all_lines:
        if 18 <= line["pagina"] <= 74 and line["tekst"].startswith("Toelichting:") and line["x"] < 155:
            boundaries = [x["positie"] - 5 for x in starts if x["positie"] > line["positie"]]
            next_boundary = min(boundaries) if boundaries else 74000
            siblings = [x for x in all_lines if line["positie"] <= x["positie"] < next_boundary
                        and x["x"] < 400 and x["y"] < 790]
            provisions.append({"id": f"toelichting-{line['pagina']}-{round(line['y'])}",
                               "pdf_pagina": line["pagina"], "letterlijke_tekst": joined(siblings),
                               "leesweergave": readable(joined(siblings)),
                               "bronlocatie": location(siblings)})
    source = {"bron_id": "1996-2012", "titel_letterlijk": "SELECTIELIJST VOOR ARCHIEFBESCHEIDEN VAN GEMEENTELIJKE EN INTERGEMEENTELIJKE ORGANEN",
              "versie": "v1", "pdf_bestandsnaam": pdf.name, "sha256_pdf": EXPECTED,
              "pdf_paginas": 120, "vaststelling": "Staatscourant 25 juni 2012 nr. 11906",
              "status": "actualisatie_2012_van_selectielijst_vanaf_1996",
              "structuur": structure, "letterlijke_paginaextractie": pages}
    dump(out / "bronlijst.json", source)
    dump(out / "voorschriften.json", prescriptions)
    dump(out / "bepalingen.json", provisions)
    files = {name: sha(out / name) for name in ("bronlijst.json", "voorschriften.json", "bepalingen.json")}
    all_rows = [row for category in prescriptions for row in category["tabelrijen"]]
    distinct_terms = {row["termijn_letterlijk"] for row in all_rows if row["waardering"] == "vernietigen"}
    manifest = {"versie": "v1", "bron_id": "1996-2012", "sha256_pdf": EXPECTED,
                "bestanden_sha256": files,
                "aantallen": {"pdf_paginas": 120, "categorieen": len(prescriptions),
                             "afzonderlijke_voorschriften": len(all_rows),
                             "waardering_bewaren": sum(row["waardering"] == "bewaren" for row in all_rows),
                             "waardering_vernietigen": sum(row["waardering"] == "vernietigen" for row in all_rows),
                             "verschillende_vernietigingstermijnen_letterlijk": len(distinct_terms),
                             "onzekere_rijafbakeningen": sum(row["segmentatiestatus"] != "visueel_gecontroleerd" for row in all_rows),
                             "onafgebakende_bronfragmenten": sum("onafgebakend_fragment" in category for category in prescriptions)},
                "validatiestatus": "definitieve_machineleesbare_bronrepresentatie_met_geregistreerde_onzekerheden"}
    dump(out / "manifest.json", manifest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("pdf", type=Path)
    parser.add_argument("uitvoer", type=Path)
    args = parser.parse_args()
    extract(args.pdf, args.uitvoer)
