import importlib.util
from pathlib import Path
import hashlib
import pandas as pd
import pytest
ROOT=Path(__file__).resolve().parents[1]


def collector():
    pytest.importorskip('fitz')
    spec=importlib.util.spec_from_file_location('rfs_catalog',ROOT/'scripts/catalog_rfs.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def test_unrecognized_core_boundary_preserves_entire_source():
    pages=['Cover','Request for Designer Services\nInvitation: example','terms','attachments']
    start,end,method=collector().page_range(pages,'designer_rfs')
    assert (start,end)==(0,3)
    assert 'unresolved' in method


def test_core_boundary_includes_end_page_and_keeps_addenda_whole():
    pages=['cover','REQUEST FOR DESIGNER SERVICES\nInvitation: example','End of Request for Designer Services','attachment']
    start,end,_=collector().page_range(pages,'designer_rfs')
    assert start<=1<=end and end==2  # A preceding cover page is allowed; no RFS page may be lost.
    assert collector().page_range(pages,'designer_addendum')[:2]==(0,3)


def test_catalog_integrity_and_temporal_link_gates():
    c=pd.read_csv(ROOT/'data/processed/rfs/catalog.csv',keep_default_na=False)
    assert len(c)==40 and c.source_sha256.nunique()==40
    assert not c.model_ready.any()
    for row in c.itertuples():
        assert hashlib.sha256((ROOT/row.core_path).read_bytes()).hexdigest()==row.core_text_sha256
        if row.document_date and row.selection_date:
            assert pd.Timestamp(row.document_date)<pd.Timestamp(row.selection_date)
    assert not c.project.str.contains('Housing|Highway',case=False).any()
