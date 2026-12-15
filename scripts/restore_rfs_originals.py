"""Restore exact cataloged source PDFs outside the git checkout; fail on changed vintages."""
from pathlib import Path
import concurrent.futures,hashlib,urllib.request
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT.parent/'rfs_originals'
def restore(row):
    path=OUT/(row.doc_id+'.pdf')
    if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest()==row.source_sha256:return row.doc_id,'verified'
    content=urllib.request.urlopen(row.source_url,timeout=30).read()
    if hashlib.sha256(content).hexdigest()!=row.source_sha256:raise ValueError('Source changed; preserve catalog vintage: '+row.doc_id)
    path.write_bytes(content);return row.doc_id,'restored'
if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    rows=list(pd.read_csv(ROOT/'data/processed/rfs/catalog.csv',keep_default_na=False).itertuples())
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for result in pool.map(restore,rows):print(*result,flush=True)
