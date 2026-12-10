"""Generate suggestions only; reviewed budget joins are never overwritten.

No outcome or designer identity enters the candidate score.
"""
import os
from pathlib import Path
import pandas as pd, re
from difflib import SequenceMatcher

def norm(s):
    s = re.sub('[^a-z0-9 ]', ' ', str(s).lower())
    return ' '.join(s.split())

def district(s):
    s = norm(s)
    s = re.sub('\\b(town of|city of|regional school district|school district|regional|rsd|rvt|rvtsd|ma)\\b', ' ', s)
    s = re.sub('\\d+$', '', s)
    return ' '.join(s.split()).replace('chesire', 'cheshire').replace('manchester essex', 'manchester')

def school(s):
    s = norm(s)
    s = re.sub('\\b(es|ms|hs|elementary|middle|high|school|senior|junior|regional|vocational|technical|community|k|8)\\b', ' ', s)
    return ' '.join(s.split())

def main():
    os.chdir(Path(__file__).resolve().parents[1])
    f = pd.read_csv('data/processed/model_frame.csv').drop_duplicates('selection_id').merge(pd.read_csv('data/reference/selection_locations.csv')[['selection_id', 'town']], on='selection_id')
    b = pd.read_csv('data/processed/schematic_project_budgets.csv').fillna('')
    rows = []
    for r in f.itertuples():
        sn = r.school_name
        if str(r.district).startswith('MA -'):
            sn = r.district[5:]
        elif str(sn).endswith(', MA') or str(r.district) == 'October 19' or str(r.district) == 'MA)':
            sn = re.split('[,–(]', str(r.project_label))[0]
            if str(r.district) == 'October 19':
                sn = 'Lynch Elementary School'
        cand = b.loc[b.district.map(district).isin({district(r.district), district(r.town)})]
        vals = []
        for q in cand.itertuples():
            when = pd.to_datetime(q.board_month or q.construction_month, format='%b-%y', errors='coerce')
            if pd.notna(when) and (when < pd.Timestamp(r.selection_date) or (when - pd.Timestamp(r.selection_date)).days > 5 * 366):
                continue
            a, c = (school(sn), school(q.school))
            for word in norm(r.town).split():
                a = re.sub('\\b' + word + '\\b', ' ', a)
                c = re.sub('\\b' + word + '\\b', ' ', c)
            a, c = (' '.join(a.split()), ' '.join(c.split()))
            if not a or not c:
                a, c = (school(sn), school(q.school))
            if not a or not c:
                continue
            score = max(SequenceMatcher(None, a, c).ratio(), len(set(a.split()) & set(c.split())) / max(len(set(c.split())), len(set(a.split()))))
            vals.append((score, q.cost_id, q.school, q.designer, q.total_project_budget))
        vals.sort(reverse=True)
        if vals:
            best = vals[0]
            margin = best[0] - (vals[1][0] if len(vals) > 1 else 0)
            rows.append(dict(selection_id=r.selection_id, town=r.town, school=sn, cost_id=best[1], cost_school=best[2], designer=best[3], budget=best[4], score=best[0], margin=margin, status='auto_candidate' if best[0] >= 0.7 and margin >= 0.12 else 'review'))
        else:
            rows.append(dict(selection_id=r.selection_id, town=r.town, school=sn, status='no_candidate'))
    out = pd.DataFrame(rows)
    out.to_csv('data/processed/budget_match_candidates.csv', index=False)
    print(out.status.value_counts())

if __name__ == "__main__":
    main()
