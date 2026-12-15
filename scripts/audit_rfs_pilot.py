"""Check manually coded RFS evidence integrity and reproduce paired coverage.

This verifies provenance and derived counts, not semantic coding judgments.
Run from the repository root; no network or download operations.
"""
import csv
import hashlib
import json
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[1]
    catalog = {r['doc_id']: r for r in csv.DictReader((root / 'data/processed/rfs/catalog.csv').open())}
    pilot = root / 'data/processed/rfs/pilot'
    coded = json.loads((pilot / 'coded_evidence.json').read_text())
    assert coded['model_ready'] is False
    docs = set()
    fields = set()
    for e in coded['evidence']:
        c = catalog[e['doc_id']]
        docs.add(e['doc_id'])
        assert c['model_ready'] == 'False' and c['publication_verified'] == 'False'
        assert e['text_path'] == c['core_path']
        data = (root / e['text_path']).read_bytes()
        assert hashlib.sha256(data).hexdigest() == e['text_sha256'] == c['core_text_sha256']
        assert 1 <= e['line_start'] <= e['line_end'] <= len(data.decode().splitlines())
        assert (e['doc_id'], e['field']) not in fields or e['field'] == 'site'
        fields.add((e['doc_id'], e['field']))
        if e['evidence_medium'] == 'pdf_visual':
            assert e['pdf_sha256'] == c['core_sha256']
            assert e['pdf_path'] == c['core_pdf_cache']
            assert all(1 <= p <= int(c['core_end_page']) - int(c['core_start_page']) + 1 for p in e['pdf_pages_1based'])
            pdf = root / e['pdf_path']
            if pdf.exists():
                assert hashlib.sha256(pdf.read_bytes()).hexdigest() == e['pdf_sha256']
        else:
            assert e['evidence_medium'] == 'text'
        if e['field'] == 'construction_budget_usd':
            assert 0 < e['value']['min'] <= e['value']['max']
        if e['field'] == 'enrollment_scenarios':
            for scenario in e['value']:
                assert scenario['label'] and scenario['max'] > 0
                assert scenario['min'] is None or 0 < scenario['min'] <= scenario['max']
    prior = list(csv.DictReader((root / 'data/processed/project_experience/feature_audit.csv').open()))
    coverage = list(csv.DictReader((pilot / 'coverage.csv').open()))
    assert {r['doc_id'] for r in coverage} == docs and len(coverage) == len(docs)
    totals = dict.fromkeys(['candidate_rows', 'with_prior_projects', 'with_enrollment', 'with_area', 'with_construction_cost'], 0)
    complete = 0
    for row in coverage:
        c = catalog[row['doc_id']]
        assert row['selection_id'] == c['selection_id']
        assert row['selection_date'] == c['selection_date'] and c['document_date'] < c['selection_date']
        assert row['version_status'] == c['version_status'] and row['model_ready'] == 'False'
        a = [r for r in prior if r['selection_id'] == row['selection_id']]
        assert len({r['firm_id'] for r in a}) == len(a)
        counts = {'candidate_rows': len(a)}
        for output, source in [('with_prior_projects', 'source_projects'), ('with_enrollment', 'has_enrollment'), ('with_area', 'has_area'), ('with_construction_cost', 'has_budget')]:
            counts[output] = sum(float(r[source]) > 0 for r in a)
        for key, count in counts.items():
            assert int(row[key]) == count
            totals[key] += count
        for output, count in [('all_candidates_have_enrollment', counts['with_enrollment']), ('all_candidates_have_cost', counts['with_construction_cost'])]:
            assert row[output] == str(bool(a) and count == len(a))
        complete += row['all_candidates_have_enrollment'] == row['all_candidates_have_cost'] == 'True'
        assert (row['doc_id'], 'construction_budget_usd') in fields
        assert (row['doc_id'], 'enrollment_scenarios') in fields
    print(json.dumps({'documents': len(docs), 'evidence_records': len(coded['evidence']), 'coverage': totals, 'complete_scale_competitions': complete}, indent=2))


if __name__ == '__main__':
    main()
