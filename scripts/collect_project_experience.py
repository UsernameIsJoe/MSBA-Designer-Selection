"""Collect dated MSBA snapshot scope/scale evidence; no eventual target scope is used."""
from pathlib import Path
import sys, re, json, hashlib, urllib.request
from datetime import datetime, timezone
import fitz
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from msba_dsp.processing.names import resolve_firm
SOURCES=[
 ('2019','2019-12-11','https://www.massschoolbuildings.org/wp-content/uploads/2019/11/Project-Overview-Report-December-2019-Final-Merged.pdf'),
 ('2022','2022-12-21','https://www.massschoolbuildings.org/wp-content/uploads/2023/01/4.-Project-Overview-Report-December-2022-Final.pdf'),
 ('2023','2023-06-21','https://www.massschoolbuildings.org/wp-content/uploads/2023/06/Project-Overview-Report-June-2023-Final.pdf'),
 ('2025','2025-12-12','https://www.massschoolbuildings.org/wp-content/uploads/2025/12/Project_Overview_Report_December_2025.pdf'),
]
# December 2025 board date verified against the official board index.

def clean(x):return re.sub(r'\s+',' ',str(x or '')).strip()
def norm(x):return re.sub(r'[^a-z0-9]','',str(x).lower())
def project_key(x):
    x=str(x).lower().replace('&','and')
    x=re.sub(r'\b(elementary|middle|high|school|schools|regional|es|ms|hs|ct)\b',' ',x)
    return norm(x)


def parse_status(doc):
    rows=[]; expected=None; xs=None; in_status=False
    for n,page in enumerate(doc,1):
        text=page.get_text(); words=page.get_text('words')
        if 'MSBA ID' in text and 'Project Scope' in text:
            in_status=True
            ids=[w for w in words if re.fullmatch(r'\d{12}',w[4])]
            if not ids:continue
            top=min(w[1] for w in ids)
            soi_head=min((w for w in words if w[4]=='SOI' and w[1]<top),key=lambda w:w[1])
            head=[w for w in words if soi_head[1]-20 < (w[1]+w[3])/2 <= soi_head[3]+2]
            def anchor(token):
                hits=[w[0] for w in head if w[4]==token]
                if not hits:raise ValueError(f'Missing header {token} on page {n}')
                return min(hits)
            projects=sorted(w[0] for w in head if w[4]=='Project' and anchor('School') < w[0] < anchor('Procurement'))
            # Three Project prefixes belong to Phase, Type, Scope.
            if len(projects)!=3:raise ValueError(f'Ambiguous project headers on page {n}: {projects}')
            xs=[anchor('SOI'),anchor('MSBA'),anchor('District'),anchor('School'),*projects,anchor('Procurement'),anchor('OPM'),anchor('Designer')]
            cm=[w[0] for w in head if w[4].replace('\\','/').startswith('CM/')]
            xs += [min(cm),anchor('Commissioning'),page.rect.width-25]
            xs=[x-.65 for x in xs]
            match=re.search(r'Total Projects:\s*(\d+)',text)
            if match:expected=int(match.group(1))
        if not in_status:continue
        ids=[w for w in words if re.fullmatch(r'\d{12}',w[4])]
        if not ids:
            if rows:in_status=False
            continue
        if xs is None:raise ValueError('No validated status columns')
        lines=[]
        for item in page.get_drawings():
            rect=item['rect']
            if rect.width > page.rect.width*.75 and rect.height<page.rect.height*.004:
                y=(rect.y0+rect.y1)/2
                if not any(abs(y-old)<page.rect.height*.001 for old in lines):lines.append(y)
        lines=sorted(lines)
        for lower,upper in zip(lines,lines[1:]):
            inside=[w for w in words if lower<=(w[1]+w[3])/2<upper]
            vals=[' '.join(w[4] for w in sorted(inside,key=lambda w:(round(w[1],1),w[0])) if lo<=(w[0]+w[2])/2<hi) for lo,hi in zip(xs,xs[1:])]
            if len(vals)!=12 or not re.fullmatch(r'\d{12}',vals[1]):continue
            rows.append(dict(zip(['soi_year','msba_project_id','district','school','phase','program','scope','procurement','opm','designer','contractor','commissioning'],vals))|dict(page=n))
    result=pd.DataFrame(rows)
    if result.empty or result.msba_project_id.duplicated().any():raise ValueError('Empty/duplicate status extraction')
    if expected is not None and len(result)!=expected:raise ValueError(f'Status count {len(result)} != {expected}')
    return result,expected


def parse_scale(doc,status):
    rows=[]
    for n,page in enumerate(doc,1):
        text=page.get_text()
        if 'Projected' not in text or 'Enrollment' not in text or 'Construction\nCost*' not in text:continue
        for tab in page.find_tables().tables:
            table=tab.extract()
            header=next((i for i,r in enumerate(table) if clean(r[0])=='Project' and len(r)>6 and 'Enrollment' in clean(r[4])),None)
            if header is None:continue
            for row in table[header+1:]:
                if len(row)<7:continue
                label=clean(row[0]);enroll=clean(row[4]).replace(',','');area=clean(row[6]).replace(',','');budget=clean(row[3]).replace(',','').replace('$','')
                if not label or not re.fullmatch(r'\d+',enroll) or not re.fullmatch(r'\d+',area) or not re.fullmatch(r'\d+(\.\d+)?',budget):continue
                candidates=status.loc[status.program.eq('Core Program') & (status.district+' '+status.school).map(project_key).eq(project_key(label))]
                accepted=len(candidates)==1
                rows.append(dict(scale_label=label,page=n,enrollment=int(enroll),area_sqft=int(area),construction_budget=float(budget),match_count=len(candidates),msba_project_id=candidates.iloc[0].msba_project_id if accepted else '',match_status='exact normalized district/school' if accepted else 'unmatched; excluded'))
    return pd.DataFrame(rows)


def collect():
    out=ROOT/'data/processed/project_experience';out.mkdir(exist_ok=True)
    pinned={x['snapshot']:x['sha256'] for x in json.loads((out/'sources.json').read_text())} if (out/'sources.json').exists() else {}
    manifest=[];statuses=[];scales=[]
    for sid,board,url in SOURCES:
        cache=Path('/tmp/msba_experience')/(sid+'.pdf')
        content=cache.read_bytes() if cache.exists() else urllib.request.urlopen(url,timeout=45).read()
        if not content.startswith(b'%PDF'):raise ValueError('Expected PDF')
        if sid in pinned and hashlib.sha256(content).hexdigest()!=pinned[sid]:raise ValueError('Source vintage changed; review before replacing '+sid)
        with fitz.open(stream=content,filetype='pdf') as doc:
            status,expected=parse_status(doc);scale=parse_scale(doc,status)
        status['snapshot']=sid;status['board_date']=board;status['source_url']=url
        status['resolved_firm_id']=[resolve_firm(v).firm_id if v and v!='-' else '' for v in status.designer]
        statuses.append(status)
        if not scale.empty:scale['snapshot']=sid;scales.append(scale)
        manifest.append(dict(snapshot=sid,board_date=board,source_url=url,sha256=hashlib.sha256(content).hexdigest(),bytes=len(content),status_rows=len(status),declared_projects=expected,scale_rows=len(scale),scale_matches=int(scale.msba_project_id.ne('').sum()) if len(scale) else 0,retrieved_utc=datetime.now(timezone.utc).isoformat()))
        print(sid,manifest[-1]['status_rows'],manifest[-1]['scale_rows'],manifest[-1]['scale_matches'],flush=True)
    pd.concat(statuses,ignore_index=True).to_csv(out/'status_inventory.csv',index=False)
    pd.concat(scales,ignore_index=True).to_csv(out/'scale_inventory.csv',index=False)
    (out/'sources.json').write_text(json.dumps(manifest,indent=2)+'\n')
if __name__=='__main__':collect()
