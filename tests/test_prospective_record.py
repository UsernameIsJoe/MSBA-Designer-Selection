from pathlib import Path
import hashlib,json
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]


def test_frozen_forecast_integrity_and_pending_outcome():
    p=ROOT/'data/prospective/2026-12-14_west_springfield_john_ashley.json'
    meta=json.loads(p.read_text());f=pd.read_csv(p.with_suffix('.csv'),keep_default_na=False)
    assert meta['frozen_on']<meta['decision_date']
    assert meta['history_last_date']<meta['decision_date']
    assert meta['training_last_year']<int(meta['decision_date'][:4])
    assert meta['outcome_status']=='pending' and f.outcome.eq('').all()
    assert len(f)==2 and abs(f.probability.sum()-1)<1e-12
    assert f.probability.between(0,1,inclusive='neither').all()
    assert hashlib.sha256(p.with_suffix('.csv').read_bytes()).hexdigest()==meta['forecast_csv_sha256']
    for source in meta['source_snapshots']:
        assert hashlib.sha256((ROOT/source['path']).read_bytes()).hexdigest()==source['sha256']
