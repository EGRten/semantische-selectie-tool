#!/usr/bin/env python3
"""Genereer of controleer de zelfstandige werkdataset 1983 uit bronlijsten/1983/v1."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'bronlijsten/1983/v1'
TARGET = ROOT / 'datasets/1983'
SCHEMA = ROOT / 'schemas/werkdataset-1983.schema.json'
FILES = ('structuur.json', 'selectiegegevens.json', 'bepalingen.json', 'manifest.json')
SOURCE_FILES = ('bronlijst.json', 'voorschriften.json', 'bepalingen.json', 'manifest.json')
PDF_SHA = '9941712959c3d7df23db7fe6ef27219bc1bb55fec0073a1324a2bae04c49a29a'


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def source_data():
    manifest = load(SOURCE / 'manifest.json')
    assert manifest['status'] == 'definitieve_machineleesbare_bronrepresentatie'
    assert manifest['sha256_pdf'] == PDF_SHA
    for name, expected in manifest['bestanden_sha256'].items():
        assert digest(SOURCE / name) == expected, f'bronhash wijkt af: {name}'
    bronlijst = load(SOURCE / 'bronlijst.json')
    assert bronlijst['sha256_pdf'] == PDF_SHA and bronlijst['pdf_paginas'] == 25
    return bronlijst, load(SOURCE / 'voorschriften.json'), load(SOURCE / 'bepalingen.json'), manifest


def location(source_location):
    return {'bron_id': 'vernietigingslijst-gemeentearchieven-1983',
            'pdf_paginas': source_location['pdf_paginas'],
            'regel_bboxes': source_location.get('regel_bboxes', [])}


def generate(output):
    bronlijst, categories, source_provisions, source_manifest = source_data()
    output.mkdir(parents=True, exist_ok=True)
    structure = []
    records = []
    provisions = []
    source_sections = {part['nummer']: part for part in bronlijst['structuur']}

    def section(number, title, pages, parent_id=None):
        item = {'id': f'1983:hoofdstuk:{number}', 'type': 'hoofdstuk' if '.' not in number else 'functiehoofdstuk',
                'officiele_nummering': number, 'benaming_letterlijk': title,
                'parent_id': parent_id, 'volgorde': len(structure) + 1,
                'bronlocatie': {'bron_id': bronlijst['bron_id'], 'pdf_paginas': pages,
                               'regel_bboxes': []}}
        structure.append(item)
        return item['id']

    # De drie hoofdkoppen en de functiehoofdstukken komen letterlijk in de paginabron voor.
    one = source_sections['1']
    section('1', one['titel'], one['pdf_paginas'])
    two = source_sections['2']
    chapter_two = section('2', two['titel'], two['pdf_paginas'])
    chapter_three = None
    current_function = None
    for category in categories:
        number = category['hoofdstuk']
        if number != '2' and chapter_three is None:
            chapter_three = section('3', 'FUNCTIES', [10])
        if number != '2' and number != current_function:
            part = source_sections[number]
            section(number, part['titel'], part['pdf_paginas'], chapter_three)
            current_function = number
        category_id = f"1983:categorie:{category['id']}"
        structure.append({
            'id': category_id, 'type': 'categorie', 'officiele_nummering': category['officiele_nummering'],
            'hoofdstuk_officiele_nummering': number,
            'benaming_letterlijk': category['categorie_letterlijk'],
            'benaming_leesweergave': category['categorie_leesweergave'],
            'parent_id': chapter_two if number == '2' else f'1983:hoofdstuk:{number}',
            'volgorde': len(structure) + 1,
            'bronstatus': category['bronstatus'], 'bronjaar': category['bronjaar'],
            'bronlocatie': location(category['bronlocatie']), 'bronrecord_id': category['id']})
        for row in category['tabelrijen']:
            term = row['vernietigingstermijn_letterlijk']
            records.append({
                'id': f"1983:regel:{row['id']}", 'structuur_id': category_id,
                'bronrecord_id': row['id'], 'categorie_bronrecord_id': category['id'],
                'officiele_categorienummering': category['officiele_nummering'],
                'hoofdstuk_officiele_nummering': number,
                'omschrijving_letterlijk': row['omschrijving_letterlijk'],
                'omschrijving_leesweergave': row['omschrijving_leesweergave'],
                'vernietigingstermijn_letterlijk': term,
                'vernietigingstermijn_leesweergave': row['vernietigingstermijn_leesweergave'],
                'toelichting_letterlijk': row['toelichting_letterlijk'],
                'toelichting_leesweergave': row['toelichting_leesweergave'],
                'regeltype': 'vernietigingsvoorschrift_met_expliciete_termijn' if term is not None
                else 'inleidings_of_verwijzingsrij_zonder_expliciete_termijn',
                'waardering': {
                    'letterlijke_bronwaarde': None,
                    'presentatie_indicatie': 'vernietigen' if term is not None else None,
                    'herkomst_indicatie': 'aard_en_toepassingsbereik_vernietigingslijst' if term is not None else None},
                'bronstatus': category['bronstatus'], 'bronjaar': category['bronjaar'],
                'bronlocatie': location(row['bronlocatie'])})

    for provision in source_provisions:
        provisions.append({'id': f"1983:bepaling:{provision['id']}",
                           'bronrecord_id': provision['id'], 'soort': provision['soort'],
                           'bronjaar': provision['bronjaar'],
                           'letterlijke_tekst': provision['letterlijke_tekst'],
                           'bronlocatie': location(provision['bronlocatie']),
                           **({'betreft': provision['betreft']} if 'betreft' in provision else {})})

    save(output / 'structuur.json', structure)
    save(output / 'selectiegegevens.json', records)
    save(output / 'bepalingen.json', provisions)
    counts = {'categorieen': sum(x['type'] == 'categorie' for x in structure),
              'structuuronderdelen': len(structure), 'tabelrijen': len(records),
              'rijen_met_expliciete_termijn': sum(x['vernietigingstermijn_letterlijk'] is not None for x in records),
              'rijen_zonder_expliciete_termijn': sum(x['vernietigingstermijn_letterlijk'] is None for x in records),
              'categorieen_oorspronkelijke_lijst_1983': sum(x['bronstatus'] == 'oorspronkelijke_lijst_1983' for x in categories),
              'categorieen_aanvulling_1985': sum(x['bronstatus'] == 'aanvulling_1985' for x in categories)}
    source_counts = source_manifest['aantallen']
    assert counts['categorieen'] == source_counts['categorieen']
    assert counts['tabelrijen'] == source_counts['gestructureerde_tabelrijen']
    assert counts['rijen_met_expliciete_termijn'] == source_counts['rijen_met_expliciete_vernietigingstermijn']
    assert counts['rijen_zonder_expliciete_termijn'] == source_counts['inleidings_of_verwijzingsrijen_zonder_termijn']
    assert counts['categorieen_oorspronkelijke_lijst_1983'] == source_counts['oorspronkelijke_categorieen_1983']
    assert counts['categorieen_aanvulling_1985'] == source_counts['aanvullingscategorieen_1985']
    manifest = {'selectielijst_id': '1983', 'datasetversie': '1.0.0',
                'bron_id': bronlijst['bron_id'], 'bronversie': 'v1',
                'bron_pdf_sha256': PDF_SHA,
                'bronbestanden_sha256': {name: digest(SOURCE / name) for name in SOURCE_FILES},
                'generator': 'scripts/genereer-werkdataset-1983.py',
                'aantallen': counts,
                'bestanden_sha256': {name: digest(output / name) for name in FILES[:-1]}}
    save(output / 'manifest.json', manifest)
    validate(output, categories, source_provisions)
    return counts


def validate(output, categories, source_provisions):
    dataset = {name.removesuffix('.json'): load(output / name) for name in FILES}
    Draft202012Validator(load(SCHEMA)).validate(dataset)
    structure = dataset['structuur']; records = dataset['selectiegegevens']
    assert len({x['id'] for x in structure}) == len(structure)
    assert len({x['id'] for x in records}) == len(records)
    structure_ids = {x['id'] for x in structure}
    assert all(x['parent_id'] is None or x['parent_id'] in structure_ids for x in structure)
    assert all(x['structuur_id'] in structure_ids for x in records)
    assert [x['volgorde'] for x in structure] == list(range(1, len(structure) + 1))
    assert [x['bronrecord_id'] for x in records] == [r['id'] for c in categories for r in c['tabelrijen']]
    for c in categories:
        node = next(x for x in structure if x.get('bronrecord_id') == c['id'])
        assert node['officiele_nummering'] == c['officiele_nummering']
        assert node['benaming_letterlijk'] == c['categorie_letterlijk']
        assert node['bronstatus'] == c['bronstatus'] and node['bronlocatie']['pdf_paginas']
        for source_row in c['tabelrijen']:
            row = next(x for x in records if x['bronrecord_id'] == source_row['id'])
            assert row['structuur_id'] == node['id'] and row['bronstatus'] == c['bronstatus']
            for field in ('omschrijving_letterlijk', 'omschrijving_leesweergave',
                          'vernietigingstermijn_letterlijk', 'vernietigingstermijn_leesweergave',
                          'toelichting_letterlijk', 'toelichting_leesweergave'):
                assert row[field] == source_row[field], (source_row['id'], field)
            assert row['bronlocatie']['pdf_paginas'] == source_row['bronlocatie']['pdf_paginas']
            assert row['bronlocatie']['regel_bboxes'] == source_row['bronlocatie']['regel_bboxes']
            assert (row['waardering']['presentatie_indicatie'] is None) == (source_row['vernietigingstermijn_letterlijk'] is None)
    assert [x['bronrecord_id'] for x in dataset['bepalingen']] == [x['id'] for x in source_provisions]
    for item, source in zip(dataset['bepalingen'], source_provisions):
        assert item['letterlijke_tekst'] == source['letterlijke_tekst']
        assert item['bronlocatie']['pdf_paginas'] == source['bronlocatie']['pdf_paginas']
    for name, expected in dataset['manifest']['bestanden_sha256'].items():
        assert digest(output / name) == expected, f'datasethash wijkt af: {name}'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true', help='Vergelijk hergeneratie byte voor byte met datasets/1983')
    parser.add_argument('--uitvoer', type=Path, default=TARGET)
    args = parser.parse_args()
    if args.check:
        with tempfile.TemporaryDirectory(prefix='werkdataset-1983-') as temp:
            counts = generate(Path(temp))
            for name in FILES:
                assert (Path(temp) / name).read_bytes() == (args.uitvoer / name).read_bytes(), f'niet reproduceerbaar: {name}'
            print('1983: schema, bronvelden, verwijzingen, hashes en bytevergelijking geldig', counts)
    else:
        print('1983: werkdataset gegenereerd', generate(args.uitvoer))


if __name__ == '__main__':
    main()
