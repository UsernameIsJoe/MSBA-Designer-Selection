"""Prior portfolio scope/scale from dated snapshots; never use eventual target values."""
from pathlib import Path
import hashlib,itertools,json
import numpy as np
import pandas as pd
from msba_dsp.models import walk_forward as wf
from msba_dsp.research.budget_location import TAUS,m2_design
from msba_dsp.research.model_diagnostics import ranking_metrics
SPECS={'reference':(), 'portfolio_count':('portfolio_count',),
       'scope':('portfolio_count','known_scope_count','new_count','renovation_count'),
       'enrollment':('portfolio_count','has_enrollment','max_enrollment'),
       'area':('portfolio_count','has_area','max_area'),
       'budget':('portfolio_count','has_budget','max_budget'),
       'all':('portfolio_count','known_scope_count','new_count','renovation_count','has_enrollment','max_enrollment','has_area','max_area','has_budget','max_budget')}


def make_features(frame,status,scale,lag_days=90):
    f=frame.copy();s=status.copy()
    mapping=f[['original_firm_id','firm_id']].drop_duplicates().set_index('original_firm_id').firm_id.to_dict()
    s['firm_id']=s.resolved_firm_id.map(lambda x:mapping.get(x,x))
    s['available_date']=pd.to_datetime(s.board_date)+pd.Timedelta(days=lag_days)
    for table in (s,scale):
        for key in ['snapshot','msba_project_id']:table[key]=table[key].astype(str)
    accepted=scale.loc[scale.msba_project_id.ne('')].copy()
    if accepted.duplicated(['snapshot','msba_project_id']).any():raise ValueError('Duplicate scale join')
    s=s.merge(accepted[['snapshot','msba_project_id','enrollment','area_sqft','construction_budget']],on=['snapshot','msba_project_id'],how='left',validate='one_to_one')
    s=s.sort_values(['available_date','snapshot'])
    for col in ['scope','enrollment','area_sqft','construction_budget']:
        s[col]=s[col].replace({'':np.nan,'-':np.nan})
        source_col=col+'_evidence_snapshot'
        s[source_col]=s.snapshot.where(s[col].notna())
        s[[col,source_col]]=s.groupby('msba_project_id')[[col,source_col]].ffill()
    s['scope']=s.scope.fillna('')
    feature_rows=[]
    for row in f.itertuples():
        # Retain last known evidence for every project, including projects absent in later snapshots.
        past=s.loc[s.available_date.lt(row.selection_date)].sort_values(['available_date','snapshot']).drop_duplicates('msba_project_id',keep='last')
        past=past.loc[past.firm_id.eq(row.firm_id)&past.program.eq('Core Program')]
        # Exclude the target by normalized district/school identity when it exists in snapshots.
        target=(past.district.str.lower().eq(str(row.district).lower()) & past.school.str.lower().eq(str(row.school_name).lower()))
        past=past.loc[~target]
        scope=past.scope.str.lower()
        rec=dict(portfolio_count=np.log1p(len(past)),known_scope_count=np.log1p((scope.ne('')&scope.ne('-')).sum()),new_count=np.log1p(scope.str.startswith('new construction').sum()),renovation_count=np.log1p(scope.str.contains('renovation').sum()),source_projects=len(past))
        for name,col,unit in [('enrollment','enrollment',1000.),('area','area_sqft',100000.),('budget','construction_budget',100000000.)]:
            known=past.loc[past[col].gt(0),col]
            rec['has_'+name]=float(len(known)>0);rec['max_'+name]=np.log1p(known.max()/unit) if len(known) else 0.
        feature_rows.append(rec)
    return pd.concat([f.reset_index(drop=True),pd.DataFrame(feature_rows)],axis=1),s


def design(frame,h,tau,spec):
    return np.column_stack([m2_design(frame,(h,None,tau)),frame[list(SPECS[spec])].to_numpy(float)])


def prepared(frame,year,h,tau,spec):
    tr,te=frame.loc[frame.selection_year.lt(year)],frame.loc[frame.selection_year.eq(year)]
    x,z=design(tr,h,tau,spec),design(te,h,tau,spec)
    mu,sd=x.mean(0),x.std(0);sd[sd==0]=1.
    firms={fid:i for i,fid in enumerate(tr.firm_id.unique())}
    a=tr.firm_id.map(firms).to_numpy(int);b=te.firm_id.map(firms).fillna(-1).to_numpy(int)
    return te,(x-mu)/sd,(z-mu)/sd,a,b,len(firms),wf.Groups(tr)


def score(prep,ridge,firm_ridge):
    te,x,z,a,b,n,g=prep
    beta,alpha=wf.fit(x,a,n,g,ridge,firm_ridge)
    losses,p=wf.winner_loss(te,z,beta,alpha,b)
    return losses,p,beta,b<0


def build(root):
    out=root/'data/processed/project_experience'
    paths=['data/processed/alias_sensitivity/rebuilt_model_frame.csv','data/processed/alias_sensitivity/predictions.csv','data/processed/project_experience/status_inventory.csv','data/processed/project_experience/scale_inventory.csv','data/processed/project_experience/sources.json']
    frame=wf.load(root/paths[0]);status=pd.read_csv(root/paths[2],keep_default_na=False);scale=pd.read_csv(root/paths[3],keep_default_na=False)
    f,evidence=make_features(frame,status,scale)
    # 90-day availability lag is a conservative assumption, not verified web posting dates.
    meta=dict(date='2026-12-14',status='running',availability='board meeting date + 90 days assumed; exact original posting dates unverified',target_inputs='none: prior-firm portfolio only',scope='Core Program portfolio observations, not comprehensive firm experience or completed work',specs=SPECS,inputs={p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in paths})
    (out/'run_metadata.json').write_text(json.dumps(meta,indent=2)+'\n')
    evidence.to_csv(out/'joined_evidence.csv',index=False)
    extras=list(dict.fromkeys(x for cols in SPECS.values() for x in cols))
    f[['selection_id','selection_date','selection_year','firm_id','original_firm_id','source_projects',*extras]].to_csv(out/'feature_audit.csv',index=False)
    coverage=f.assign(observed=f.source_projects.gt(0)).groupby('selection_year').agg(rankings=('selection_id','nunique'),candidate_rows=('firm_id','size'),rows_with_portfolio=('observed','sum'),rows_with_enrollment=('has_enrollment','sum'),rows_with_area=('has_area','sum'),rows_with_budget=('has_budget','sum')).reset_index()
    coverage.to_csv(out/'coverage.csv',index=False)
    years=sorted(y for y in f.selection_year.unique() if y>=2014)
    folds=sorted(set(y for year in years for y in sorted(f.selection_year.unique()[f.selection_year.unique()<year])[-wf.INNER_YEARS:]))
    grid=list(itertools.product(wf.HALF_LIVES,TAUS,wf.LAMBDAS,wf.FIRM_LAMBDAS));predictions=[];choices=[];coefficients=[]
    for spec in SPECS:
        cache={}
        for fold in folds:
            values=[]
            for h,tau in itertools.product(wf.HALF_LIVES,TAUS):
                prep=prepared(f,fold,h,tau,spec)
                for ridge,firm_ridge in itertools.product(wf.LAMBDAS,wf.FIRM_LAMBDAS):values.append(score(prep,ridge,firm_ridge)[0].sum())
            cache[fold]=np.array(values)
        rows=[]
        for year in years:
            inner=sorted(y for y in f.selection_year.unique() if y<year)[-wf.INNER_YEARS:]
            h,tau,ridge,firm_ridge=grid[int(np.argmin(sum(cache[y] for y in inner)))]
            prep=prepared(f,year,h,tau,spec);_,p,beta,unseen=score(prep,ridge,firm_ridge)
            te=prep[0].copy();te['probability']=p;te['variant']=spec;te['unseen_at_year_fit']=unseen;rows.append(te)
            choices.append(dict(variant=spec,year=int(year),half_life=h,tau=tau,ridge=ridge,firm_ridge=firm_ridge))
            coefficients.extend(dict(variant=spec,year=int(year),feature=name,standardized_weight=weight) for name,weight in zip(['log_wins','log_finals','log_grade_wins','decayed_wins','nearby_wins',*SPECS[spec]],beta))
        predictions.append(pd.concat(rows,ignore_index=True));print(spec,'complete',flush=True)
    p=pd.concat(predictions,ignore_index=True)
    base=p.loc[p.variant.eq('reference')].merge(pd.read_csv(root/paths[1])[['selection_id','original_firm_id','pooled_retuned']],on=['selection_id','original_firm_id'],validate='one_to_one')
    err=float(np.max(np.abs(base.probability-base.pooled_retuned)))
    if err>1e-7:raise ValueError('Baseline replay mismatch')
    metrics={name:ranking_metrics(g,'probability').set_index('selection_id') for name,g in p.groupby('variant',sort=False)}
    summaries=[]
    for start in [2014,2019,2020,2021]:
        b=metrics['reference'].loc[lambda x:x.year.ge(start)]
        idx=np.random.default_rng(wf.SEED).integers(0,len(b),(wf.BOOT_DRAWS,len(b)))
        gains=np.column_stack([b.log_loss.to_numpy()-metrics[name].loc[b.index].log_loss.to_numpy() for name in SPECS if name!='reference'])
        boot=gains[idx].mean(1);radius=float(np.quantile(np.max(np.abs(boot-gains.mean(0)),axis=1),.95))
        for name,d in metrics.items():
            d=d.loc[b.index];gain=b.log_loss.to_numpy()-d.log_loss.to_numpy();lo,hi=np.quantile(gain[idx].mean(1),[.025,.975])
            control='portfolio_count' if name not in ['reference','portfolio_count'] else 'reference'
            contrast=metrics[control].loc[b.index].log_loss.to_numpy()-d.log_loss.to_numpy();cl,ch=np.quantile(contrast[idx].mean(1),[.025,.975])
            summaries.append(dict(window=f'{start}-2026',variant=name,rankings=len(d),log_loss=d.log_loss.mean(),correct_favorites=d.accuracy.sum(),accuracy=d.accuracy.mean(),gain_vs_reference=gain.mean(),gain_lo=lo,gain_hi=hi,simultaneous_lo=gain.mean()-radius if name!='reference' else 0,simultaneous_hi=gain.mean()+radius if name!='reference' else 0,control=control,gain_vs_control=contrast.mean(),control_lo=cl,control_hi=ch))
    summary=pd.DataFrame(summaries);summary.to_csv(out/'summary.csv',index=False)
    p.pivot(index=['selection_id','original_firm_id'],columns='variant',values='probability').reset_index().to_csv(out/'predictions.csv',index=False)
    pd.DataFrame(choices).to_csv(out/'chosen_hyperparameters.csv',index=False);pd.DataFrame(coefficients).to_csv(out/'coefficients.csv',index=False)
    m=pd.concat([d.assign(variant=name).reset_index() for name,d in metrics.items()],ignore_index=True)
    m[['selection_id','year','variant','log_loss','accuracy','brier','confidence']].to_csv(out/'per_ranking.csv',index=False)
    m.groupby(['variant','year']).agg(rankings=('selection_id','size'),log_loss=('log_loss','mean'),accuracy=('accuracy','mean')).reset_index().to_csv(out/'yearly.csv',index=False)
    meta.update(status='completed',reference_replay_max_error=err,grid=dict(half_lives=wf.HALF_LIVES,taus=TAUS,ridges=wf.LAMBDAS,firm_ridges=wf.FIRM_LAMBDAS),inner_years=wf.INNER_YEARS,bootstrap_draws=wf.BOOT_DRAWS,seed=wf.SEED)
    (out/'run_metadata.json').write_text(json.dumps(meta,indent=2)+'\n');print(summary.round(5).to_string(index=False))
    return summary
