"""Capacity proxy experiments. Current staff is explicitly retrospective, never historical."""
from __future__ import annotations
import hashlib
import itertools
import json
from pathlib import Path
import numpy as np
import pandas as pd
from msba_dsp.models import walk_forward as wf
from msba_dsp.research.budget_location import TAUS, m2_design
from msba_dsp.research.firm_characteristics import staff_band, COLLAPSED
from msba_dsp.research.model_diagnostics import ranking_metrics

SPECS = {
    'reference': (),
    'recent_wins': ('recent_wins_log',),
    'recent_finals': ('recent_finals_log',),
    'size': ('size_mid', 'size_large', 'size_unknown'),
    'wins_size_main': ('recent_wins_log', 'size_mid', 'size_large', 'size_unknown'),
    'wins_size_interaction': ('recent_wins_log', 'size_mid', 'size_large', 'size_unknown', 'wins_x_mid', 'wins_x_large', 'wins_x_unknown'),
    'finals_size_main': ('recent_finals_log', 'size_mid', 'size_large', 'size_unknown'),
    'finals_size_interaction': ('recent_finals_log', 'size_mid', 'size_large', 'size_unknown', 'finals_x_mid', 'finals_x_large', 'finals_x_unknown'),
    'both_size_main': ('recent_wins_log', 'recent_finals_log', 'size_mid', 'size_large', 'size_unknown'),
    'both_size_interaction': ('recent_wins_log', 'recent_finals_log', 'size_mid', 'size_large', 'size_unknown', 'wins_x_mid', 'wins_x_large', 'wins_x_unknown', 'finals_x_mid', 'finals_x_large', 'finals_x_unknown'),
}
INTERACTION_CONTROLS = {'wins_size_interaction': 'wins_size_main', 'finals_size_interaction': 'finals_size_main', 'both_size_interaction': 'both_size_main'}


def features(frame, profiles):
    f = frame.copy()
    # Map by original identity and reconcile only the reviewed pooled identities.
    p = profiles.copy().fillna('')
    p['band'] = [COLLAPSED.get(staff_band(v), '') if str(s).startswith('Verified') else ''
                 for v, s in zip(p.staff_size, p.verification_status)]
    mapping = f[['original_firm_id', 'firm_id']].drop_duplicates()
    p = p.merge(mapping, left_on='firm_id', right_on='original_firm_id', suffixes=('_profile', ''))
    by_firm = {}
    for fid, group in p.groupby('firm_id'):
        bands = set(group.band) - {''}
        if len(bands) > 1:
            raise ValueError('Conflicting bands for pooled firm: ' + str(fid))
        by_firm[fid] = next(iter(bands)) if bands else ''
    f['retrospective_staff_band'] = f.firm_id.map(by_firm).fillna('')
    for name, band in [('mid','51-200'), ('large','201+'), ('unknown','')]:
        f['size_' + name] = f.retrospective_staff_band.eq(band).astype(float)
    f['complete_staff_list'] = f.groupby('selection_id').retrospective_staff_band.transform(lambda s: s.ne('').all())
    for col in ['recent_wins_log','recent_finals_log']:
        f[col] = 0.
    for fid, group in f.groupby('firm_id', sort=False):
        dates = group.selection_date.to_numpy(dtype='datetime64[ns]')
        winners = group.winner.to_numpy()
        for idx, when in zip(group.index, dates):
            prior = (dates < when) & (dates >= when - np.timedelta64(int(3 * 365.25 * 86400), 's'))
            f.loc[idx, 'recent_wins_log'] = np.log1p(winners[prior].sum())
            f.loc[idx, 'recent_finals_log'] = np.log1p(prior.sum())
    for prefix, activity in [('wins','recent_wins_log'), ('finals','recent_finals_log')]:
        for size in ['mid','large','unknown']:
            f[prefix + '_x_' + size] = f[activity] * f['size_' + size]
    return f


def design(f, params):
    h, tau, spec = params
    return np.column_stack([m2_design(f, (h, None, tau)), f[list(SPECS[spec])].to_numpy(float)])


def prepare(frame, fold, h, tau, spec):
    tr, te = frame.loc[frame.selection_year.lt(fold)], frame.loc[frame.selection_year.eq(fold)]
    x, z = design(tr,(h,tau,spec)), design(te,(h,tau,spec))
    mu, sd = x.mean(0), x.std(0)
    sd[sd == 0] = 1.
    x, z = (x-mu)/sd, (z-mu)/sd
    firms = {f:i for i,f in enumerate(tr.firm_id.unique())}
    a = tr.firm_id.map(firms).to_numpy(int)
    b = te.firm_id.map(firms).fillna(-1).to_numpy(int)
    return tr, te, x, z, a, b, len(firms), wf.Groups(tr)


def score(prepared, ridge, firm_ridge):
    tr, te, x, z, a, b, n, g = prepared
    beta, alpha = wf.fit(x, a, n, g, ridge, firm_ridge)
    losses, probabilities = wf.winner_loss(te,z,beta,alpha,b)
    return losses, probabilities, beta, b < 0


def evaluate(frame, out):
    years = sorted(y for y in frame.selection_year.unique() if y >= wf.OUTER_START)
    folds = sorted(set(y for year in years for y in sorted(frame.selection_year.unique()[frame.selection_year.unique()<year])[-wf.INNER_YEARS:]))
    grid = list(itertools.product(wf.HALF_LIVES, TAUS, wf.LAMBDAS, wf.FIRM_LAMBDAS))
    all_predictions, choices, coefficients = [], [], []
    for spec in SPECS:
        cached = {}
        for fold in folds:
            values = []
            for h,tau in itertools.product(wf.HALF_LIVES, TAUS):
                prepared = prepare(frame,fold,h,tau,spec)
                for ridge,firm_ridge in itertools.product(wf.LAMBDAS,wf.FIRM_LAMBDAS):
                    losses,_,_,_ = score(prepared,ridge,firm_ridge)
                    values.append(losses.sum())
            cached[fold] = np.asarray(values)
        for year in years:
            inner = sorted(y for y in frame.selection_year.unique() if y < year)[-wf.INNER_YEARS:]
            h,tau,ridge,firm_ridge = grid[int(np.argmin(sum(cached[y] for y in inner)))]
            prepared = prepare(frame,year,h,tau,spec)
            losses,p,beta,unseen = score(prepared,ridge,firm_ridge)
            te = prepared[1].copy();te['probability']=p;te['variant']=spec;te['unseen_at_year_fit']=unseen
            all_predictions.append(te)
            choices.append(dict(variant=spec,year=int(year),half_life=h,tau=tau,ridge=ridge,firm_ridge=firm_ridge,inner_loss=float(sum(cached[y] for y in inner).min())))
            names=['log_wins','log_finals','log_grade_wins','decayed_wins','nearby_wins',*SPECS[spec]]
            coefficients.extend(dict(variant=spec,year=int(year),feature=name,standardized_weight=float(weight)) for name,weight in zip(names,beta))
        # Checkpoint once a whole variant is evaluated.
        pd.concat(all_predictions,ignore_index=True).to_csv(out/'predictions.csv',index=False)
        print(f'{spec}: all {len(years)} outer years completed',flush=True)
    return pd.concat(all_predictions,ignore_index=True),pd.DataFrame(choices),pd.DataFrame(coefficients)


def summarize(predictions):
    tables={name:ranking_metrics(g,'probability').set_index('selection_id') for name,g in predictions.groupby('variant',sort=False)}
    complete=predictions.loc[predictions.variant.eq('reference')].groupby('selection_id').complete_staff_list.first()
    rows=[]
    for start in (2014,2019):
        for cohort in ('all_lists','complete_staff_lists'):
            base=tables['reference'].loc[lambda d:d.year.ge(start)]
            if cohort=='complete_staff_lists':base=base.loc[complete.reindex(base.index).to_numpy(bool)]
            if base.empty:continue
            idx=np.random.default_rng(wf.SEED).integers(0,len(base),size=(wf.BOOT_DRAWS,len(base)))
            names=[x for x in SPECS if x!='reference']
            gains=np.column_stack([base.log_loss.to_numpy()-tables[name].loc[base.index].log_loss.to_numpy() for name in names])
            boot=gains[idx].mean(1);means=gains.mean(0)
            radius=float(np.quantile(np.max(np.abs(boot-means),axis=1),.95))
            for name,table in tables.items():
                d=table.loc[base.index];delta=base.log_loss.to_numpy()-d.log_loss.to_numpy()
                lo,hi=np.quantile(delta[idx].mean(1),[.025,.975]);mean=delta.mean()
                accuracy_delta=d.accuracy.to_numpy()-base.accuracy.to_numpy()
                accuracy_lo,accuracy_hi=np.quantile(accuracy_delta[idx].mean(1),[.025,.975])
                control=INTERACTION_CONTROLS.get(name,'reference')
                cd=tables[control].loc[base.index].log_loss.to_numpy()-d.log_loss.to_numpy()
                cl,ch=np.quantile(cd[idx].mean(1),[.025,.975])
                rows.append(dict(window=f'{start}-2026',cohort=cohort,variant=name,rankings=len(d),log_loss=d.log_loss.mean(),accuracy=d.accuracy.mean(),accuracy_gain=accuracy_delta.mean(),accuracy_gain_lo=accuracy_lo,accuracy_gain_hi=accuracy_hi,correct_favorites=d.accuracy.sum(),brier=d.brier.mean(),gain_vs_reference=mean,gain_lo=lo,gain_hi=hi,simultaneous_lo=mean-radius if name!='reference' else 0.,simultaneous_hi=mean+radius if name!='reference' else 0.,control=control,gain_vs_control=cd.mean(),control_gain_lo=cl,control_gain_hi=ch))
    return pd.DataFrame(rows)


def build(root):
    out=root/'data/processed/capacity_proxy';out.mkdir(exist_ok=True)
    paths=['data/processed/alias_sensitivity/rebuilt_model_frame.csv','data/processed/alias_sensitivity/predictions.csv','data/reference/firm_company.csv']
    f=features(wf.load(root/paths[0]),pd.read_csv(root/paths[2],keep_default_na=False))
    # Written before fitting: current staff must never be represented as historical knowledge.
    meta=dict(date='2026-12-14',status='running',staff_status='RETROSPECTIVE 2026 profiles applied to earlier selections; not deployable historical evidence',activity_status='strictly earlier three-year corrected-identity histories',specs=SPECS,grid=dict(half_lives=wf.HALF_LIVES,taus=TAUS,ridges=wf.LAMBDAS,firm_ridges=wf.FIRM_LAMBDAS),outer_start=wf.OUTER_START,inner_years=wf.INNER_YEARS,inputs={p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in paths},uncertainty='paired ranking bootstrap, fixed predictions; simultaneous loss bands over nine challengers; no refitting; not a future-data holdout')
    (out/'run_metadata.json').write_text(json.dumps(meta,indent=2)+'\n')
    feature_cols = ['selection_id','selection_date','selection_year','firm_id','original_firm_id','winner','n_finalists','complete_staff_list','retrospective_staff_band', 'recent_wins_log','recent_finals_log','size_mid','size_large','size_unknown','wins_x_mid','wins_x_large','wins_x_unknown','finals_x_mid','finals_x_large','finals_x_unknown']
    f[feature_cols].to_csv(out/'feature_frame.csv',index=False)
    f.groupby(['selection_year','retrospective_staff_band'],dropna=False).agg(candidate_rows=('firm_id','size'),firms=('firm_id','nunique')).reset_index().to_csv(out/'coverage.csv',index=False)
    p,c,b=evaluate(f,out)
    # A matched baseline must reproduce the saved corrected reference.
    reference=p.loc[p.variant.eq('reference')].merge(pd.read_csv(root/paths[1])[['selection_id','original_firm_id','pooled_retuned']],on=['selection_id','original_firm_id'],validate='one_to_one')
    err=float(np.max(np.abs(reference.probability-reference.pooled_retuned)))
    if err>1e-7:raise ValueError(f'Reference replay mismatch {err}')
    s=summarize(p);s.to_csv(out/'summary.csv',index=False);c.to_csv(out/'chosen_hyperparameters.csv',index=False);b.to_csv(out/'coefficients.csv',index=False)
    metric_tables=[]
    for name,g in p.groupby('variant',sort=False):
        metric=ranking_metrics(g,'probability');metric['variant']=name
        metric_tables.append(metric)
    metrics=pd.concat(metric_tables,ignore_index=True)
    metrics[['selection_id','year','variant','log_loss','accuracy','brier','confidence']].to_csv(out/'per_ranking.csv',index=False)
    metrics.groupby(['variant','year']).agg(rankings=('selection_id','size'),log_loss=('log_loss','mean'),accuracy=('accuracy','mean'),correct_favorites=('accuracy','sum')).reset_index().to_csv(out/'yearly.csv',index=False)
    p.pivot(index=['selection_id','original_firm_id'], columns='variant', values='probability').reset_index().to_csv(out/'predictions.csv',index=False)
    meta.update(status='completed',reference_replay_max_error=err,rankings=int(f.selection_id.nunique()),firms=int(f.firm_id.nunique()),numeric_coefficients={k:5+len(v) for k,v in SPECS.items()},penalties='two independently tuned ridge strengths; no separate interaction penalty')
    (out/'run_metadata.json').write_text(json.dumps(meta,indent=2)+'\n')
    print(s.loc[(s.window=='2019-2026')&(s.cohort=='all_lists')].round(5).to_string(index=False),flush=True)
    return s
