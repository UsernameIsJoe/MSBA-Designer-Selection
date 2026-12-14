"""Freeze the Dec 15, 2026 John Ashley shortlist forecast; refuse replacement."""
from pathlib import Path
import sys, json, hashlib, urllib.request, importlib.util
from datetime import datetime, timezone
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from msba_dsp.models import walk_forward as wf
from msba_dsp.processing.names import resolve_firm
from msba_dsp.research.budget_location import m2_design,distance_miles
AS_OF='2026-12-14';TARGET='2026-12-15'
AGENDA='https://www.massschoolbuildings.org/wp-content/uploads/2026/11/DSP_Agenda.pdf'
CHART='https://www.massschoolbuildings.org/wp-content/uploads/2026/10/DSP_Meeting_Results_Chart.xlsx'


def add_history(row,history):
    earlier=history.loc[history.selection_date.lt(row['selection_date'])&history.firm_id.eq(row['firm_id'])]
    wins=earlier.loc[earlier.winner.eq(1)]
    row.update(prior_wins=len(wins),prior_finals=len(earlier),prior_grade_wins=int(wins.school_category.eq(row['school_category']).sum()))
    age=(row['selection_date']-wins.selection_date).dt.days.to_numpy()/365.25
    for h in wf.HALF_LIVES:row[f'decay_wins_h{h:g}']=float(np.sum(.5**(age/h)))
    dist=distance_miles(row['latitude'],row['longitude'],wins.latitude.to_numpy(float),wins.longitude.to_numpy(float))
    for tau in [10.,25.,50.]:row[f'nearby_{tau:g}']=float(np.exp(-dist/tau).sum())
    return row


def main():
    if datetime.now(timezone.utc).date().isoformat()!=AS_OF:
        raise ValueError('This dated freeze script may only create its forecast on the stated as-of date')
    out=ROOT/'data/prospective';out.mkdir(exist_ok=True)
    stem='2026-12-14_west_springfield_john_ashley'
    if (out/(stem+'.json')).exists() or (out/(stem+'.csv')).exists():raise FileExistsError('Forecast already frozen; append a new dated version instead')
    source=out/'sources';source.mkdir(exist_ok=True)
    source_meta=[]
    for name,url in [('2026-12-14_DSP_Agenda.pdf',AGENDA),('2026-12-14_DSP_results.xlsx',CHART)]:
        content=(source/name).read_bytes() if (source/name).exists() else urllib.request.urlopen(url,timeout=45).read();(source/name).write_bytes(content)
        source_meta.append(dict(path=str((source/name).relative_to(ROOT)),url=url,sha256=hashlib.sha256(content).hexdigest()))
    import fitz
    with fitz.open(source/'2026-12-14_DSP_Agenda.pdf') as doc:text=' '.join(p.get_text() for p in doc)
    if not all(v in text for v in ['December 15, 2026','John Ashley','JCJ','Jones Whitsett']):raise ValueError('Agenda changed; review shortlist')
    spec=importlib.util.spec_from_file_location('collect_dsp_results',ROOT/'scripts/collect_dsp_results.py');collector=importlib.util.module_from_spec(spec);spec.loader.exec_module(collector)
    projects,applicants=collector.parse_chart(source/'2026-12-14_DSP_results.xlsx')
    f=wf.load(ROOT/'data/processed/alias_sensitivity/rebuilt_model_frame.csv')
    original_max=f.selection_date.max()
    mapping=f[['original_firm_id','firm_id']].drop_duplicates().set_index('original_firm_id').firm_id.to_dict()
    def identity(name):
        fid=resolve_firm(name).firm_id
        return mapping.get(fid,fid)
    gaz=pd.read_csv(ROOT/'data/reference/2025_gaz_cousubs_25.txt',sep='|')
    def point(town):
        matches=gaz.loc[gaz.NAME.isin([town+' town',town+' Town city',town+' city'])]
        if len(matches)!=1:raise ValueError('Town coordinate must be unique: '+town)
        return float(matches.iloc[0].INTPTLAT),float(matches.iloc[0].INTPTLONG)
    completed=[]
    for project in projects:
        date=project['interview_date'] or project['application_review_date']
        if not date or not (original_max<pd.Timestamp(date)<pd.Timestamp(AS_OF)):continue
        records=[r for r in applicants if r['project_id']==project['project_id'] and r['stage']=='final']
        if not records:continue
        if any(not str(r['rank']).isdigit() for r in records):continue
        if sum(int(r['rank'])==1 for r in records)!=1:raise ValueError('Ambiguous new ranking')
        town='Yarmouth' if project['district']=='Dennis-Yarmouth RSD' else project['district']
        lat,lon=point(town);new=[]
        for r in records:
            row=dict(selection_id='live_'+project['project_id']+'_'+date,selection_date=pd.Timestamp(date),selection_year=int(date[:4]),firm_id=identity(r['firm_raw']),firm_raw=r['firm_raw'],winner=int(int(r['rank'])==1),n_finalists=len(records),school_category='elementary',latitude=lat,longitude=lon,source_url=CHART,project_label=project['district']+' - '+project['school'])
            new.append(add_history(row,f))
        f=pd.concat([f,pd.DataFrame(new)],ignore_index=True);completed.extend(new)
    if completed:pd.DataFrame(completed).to_csv(out/'2026-12-14_new_completed_history.csv',index=False)
    upcoming=next(p for p in projects if p['district']=='West Springfield' and p['school']=='John Ashley Elementary School')
    current=[r for r in applicants if r['project_id']==upcoming['project_id'] and r['stage']=='final' and str(r['rank']).isdigit()]
    if current:raise ValueError('Final result already published; cannot call forecast prospective')
    candidates=['JCJ Architecture PC','Jones Whitsett Architects, Inc.']
    lat,lon=point('West Springfield');rows=[]
    for name in candidates:
        rows.append(add_history(dict(selection_id=stem,selection_date=pd.Timestamp(TARGET),selection_year=2026,firm_id=identity(name),firm_raw=name,school_category='elementary',latitude=lat,longitude=lon),f))
    target=pd.DataFrame(rows)
    # Preserve the reference's annual model-fitting protocol; histories update to the decision date.
    tr=f.loc[f.selection_year.lt(2026)]
    selected=pd.read_csv(ROOT/'data/processed/alias_sensitivity/chosen_hyperparameters.csv')
    c=selected.loc[selected.year.eq(2026)&selected.model.eq('pooled_retuned')].iloc[0]
    x=m2_design(tr,(c.half_life,None,c.tau));z=m2_design(target,(c.half_life,None,c.tau));mu,sd=x.mean(0),x.std(0);sd[sd==0]=1
    firms={fid:i for i,fid in enumerate(tr.firm_id.unique())};codes=tr.firm_id.map(firms).to_numpy(int)
    beta,alpha=wf.fit((x-mu)/sd,codes,len(firms),wf.Groups(tr),c.ridge,c.firm_ridge)
    tc=target.firm_id.map(firms).fillna(-1).to_numpy(int);scores=(z-mu)/sd@beta+np.where(tc>=0,alpha[np.clip(tc,0,None)],0.)
    probabilities=np.exp(scores-scores.max());probabilities/=probabilities.sum()
    target['probability']=probabilities;target['frozen_on']=AS_OF;target['outcome']='';target['model']='corrected M2 + location, annual 2026 fit';target['source_url']=AGENDA
    target.to_csv(out/(stem+'.csv'),index=False)
    meta=dict(frozen_on=AS_OF,decision_date=TARGET,project='John Ashley Elementary School, West Springfield',prediction_stage='after shortlist, before interviews',outcome_status='pending',model='corrected M2 + location',training_rows=len(tr),training_last_year=2025,history_last_date=f.selection_date.max().date().isoformat(),new_completed_rankings=len({r['selection_id'] for r in completed}),hyperparameters=dict(half_life=c.half_life,tau=c.tau,ridge=c.ridge,firm_ridge=c.firm_ridge),source_snapshots=source_meta,training_input_sha256=hashlib.sha256((ROOT/'data/processed/alias_sensitivity/rebuilt_model_frame.csv').read_bytes()).hexdigest(),note='Not a performance estimate. Do not edit frozen probabilities; record eventual results separately. No new scope/scale challenger deployed.')
    (out/(stem+'.json')).write_text(json.dumps(meta,indent=2)+'\n')
    print(target[['firm_raw','probability','prior_wins','prior_finals']].to_string(index=False));print(json.dumps(meta,indent=2))
if __name__=='__main__':main()
