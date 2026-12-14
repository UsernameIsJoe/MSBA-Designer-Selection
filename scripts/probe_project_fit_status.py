"""Reproduce the limited MSBA project-ID extraction probe; not a model feature builder."""
from pathlib import Path
import csv
from datetime import datetime, timezone
import hashlib
import json
import re
import subprocess
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
URL = 'https://www.massschoolbuildings.org/wp-content/uploads/2019/11/Project-Overview-Report-December-2019-Final-Merged.pdf'

def main():
    with urllib.request.urlopen(URL, timeout=45) as response:
        content = response.read()
    if not content.startswith(b'%PDF'):
        raise ValueError('Expected PDF')
    with tempfile.TemporaryDirectory() as tmp:
        pdf = Path(tmp) / 'source.pdf'
        txt = Path(tmp) / 'source.txt'
        pdf.write_bytes(content)
        subprocess.run(['pdftotext', '-layout', str(pdf), str(txt)], check=True)
        text = txt.read_text()
    declared = int(re.search(r'Total Projects:\s*(\d+)', text).group(1))
    date = re.search(r'Date of Report:\s*([\d/]+)', text).group(1)
    rows = re.findall(r'^\s*(\d{4})\s+(\d{12})\s+', text, re.M)
    if len(rows) != declared or len({row[1] for row in rows}) != declared:
        raise ValueError('Extraction count or identity check failed')
    out = ROOT / 'data/processed/project_fit'
    out.mkdir(parents=True, exist_ok=True)
    with (out / 'status_2019_project_ids.csv').open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['soi_year', 'msba_project_id'])
        writer.writerows(rows)
    metadata = dict(source_url=URL, report_date=date, board_meeting_date='2019-12-11',
                    retrieved_date=datetime.now(timezone.utc).date().isoformat(), sha256=hashlib.sha256(content).hexdigest(),
                    bytes=len(content), declared_projects=declared, extracted_unique_ids=len(rows),
                    limitation='ID extraction only; scope/designer fields and historical coverage not validated. Report date is not proof of public posting date.')
    (out / 'status_probe.json').write_text(json.dumps(metadata, indent=2) + '\n')
    print(json.dumps(metadata, indent=2))

if __name__ == '__main__':
    main()
