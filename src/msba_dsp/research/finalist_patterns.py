"""Predeclared finalist-history additions to M2 + location."""
from __future__ import annotations

import hashlib
import itertools
import json
import platform
import re
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
from scipy.optimize import minimize

from msba_dsp.models import walk_forward as wf
from msba_dsp.research.budget_location import TAUS, distance_miles, m2_design

NEW_RIDGE_MULTIPLIER = 3.0
RECENT_YEARS = 5.0
CLUSTER_DAYS = 183
CLUSTER_MIN = 3
KNOWN_GRADES = ("elementary", "middle", "high")

BLOCKS = {
    "district": ("same_district_finals",),
    "recent_conversion": ("recent_conversion",),
    "win_spacing": ("win_gap_cv", "has_win_spacing"),
    "nearby_same_grade": ("nearby_same_grade",),
    "finalist_timing": (
        "final_gap_cv", "has_final_spacing", "final_age_log", "has_prior_final",
        "final_cv_x_age", "cluster_age_log", "has_prior_cluster",
    ),
}
MODELS = ("baseline", *BLOCKS, "all_features")


def normalize(value):
    return re.sub(r"[^a-z0-9]+", " ", str(value).lower()).strip()


def district_key(row):
    """Keep regional clients separate from the municipality containing the site."""
    label = normalize(row.project_label)
    patterns = {
        "berlin boylston": "berlin boylston",
        "nashoba": "nashoba",
        "ashburnham westminster": "ashburnham westminster",
        "adams cheshire": "adams cheshire",
        "narragansett": "narragansett",
        "norfolk county agricultural": "norfolk county agricultural",
        "southwick tolland": "southwick tolland",
        "bay path regional": "southern worcester county",
        "southern worcester county": "southern worcester county",
        "whitman hanson": "whitman hanson",
        "berkshire hills": "berkshire hills",
        "spencer east brookfield": "spencer east brookfield",
        "wachusett regional": "wachusett",
        "athol royalston": "athol royalston",
        "blue hills": "blue hills",
        "tri county": "tri county",
        "south shore rsd": "south shore",
        "south shore regional vocational": "south shore",
        "hamilton wenham": "hamilton wenham",
        "martha s vineyard": "martha s vineyard",
        "old colony": "old colony",
        "franklin county regional": "franklin county technical",
        "blackstone millville": "blackstone millville",
        "manchester essex": "manchester essex",
        "dighton rehoboth": "dighton rehoboth",
        "minuteman regional": "minuteman",
        "greater new bedford regional": "greater new bedford vocational",
        "greater lowell technical": "greater lowell technical",
        "assabet valley": "assabet valley",
        "southeastern regional vocational": "southeastern vocational",
        "essex north shore": "essex north shore",
        "concord carlisle": "concord carlisle",
        "bristol county agricultural": "bristol county agricultural",
        "northeast metropolitan": "northeast metropolitan",
        "whittier regional vocational": "whittier vocational",
        "north middlesex regional": "north middlesex",
        "ayer shirley": "ayer shirley",
        "mount greylock": "mount greylock",
        "cape cod regional technical": "cape cod regional technical",
        "dyrsd": "dennis yarmouth",
        "pentucket regional": "pentucket",
        "central berkshire": "central berkshire",
        "wahconah regional": "central berkshire",
        "bridgewater raynham": "bridgewater raynham",
        "acton boxborough": "acton boxborough",
        "nauset regional": "nauset",
        "gdrsd": "groton dunstable",
        "bristol plymouth regional": "bristol plymouth",
        "diman regional": "diman regional",
    }
    for pattern, canonical in patterns.items():
        if pattern in label:
            return "regional:" + canonical
    return "municipal:" + normalize(row.town)


def gap_cv(dates):
    """CV of inter-appearance gaps; coincident events count as zero-day gaps."""
    dates = np.sort(np.asarray(dates, dtype="datetime64[ns]"))
    if len(dates) < 3:
        return 0., 0.
    gaps = np.diff(dates).astype("timedelta64[ns]").astype(float) / (86400 * 1e9)
    if gaps.mean() <= 0:
        return 0., 0.
    return float(gaps.std(ddof=0) / gaps.mean()), 1.


def last_cluster_end(dates):
    dates = np.sort(np.asarray(dates, dtype="datetime64[ns]"))
    latest, left = None, 0
    for right, date in enumerate(dates):
        while date - dates[left] > np.timedelta64(CLUSTER_DAYS, "D"):
            left += 1
        if right - left + 1 >= CLUSTER_MIN:
            latest = date
    return latest


def add_features(frame):
    f = frame.sort_values(["selection_date", "selection_id", "published_rank"]).reset_index(drop=True).copy()
    f["district_key"] = [district_key(row) for row in f.itertuples()]
    history = {firm: group for firm, group in f.groupby("firm_id", sort=False)}
    rows = []
    for row in f.itertuples():
        past = history[row.firm_id]
        past = past.loc[past.selection_date.lt(row.selection_date)]
        wins = past.loc[past.winner.eq(1)]
        dates = past.selection_date.to_numpy()
        win_cv, has_win = gap_cv(wins.selection_date.to_numpy())
        final_cv, has_final_spacing = gap_cv(dates)
        when = np.datetime64(row.selection_date)
        age = float((when - dates.max()) / np.timedelta64(1, "D") / 365.25) if len(dates) else 0.
        final_age_log = np.log1p(age)
        cluster_end = last_cluster_end(dates)
        cluster_age = float((when - cluster_end) / np.timedelta64(1, "D") / 365.25) if cluster_end is not None else 0.
        recent = past.loc[past.selection_date.ge(row.selection_date - pd.Timedelta(days=RECENT_YEARS * 365.25))]
        record = {
            "same_district_finals": np.log1p(past.district_key.eq(row.district_key).sum()),
            "recent_conversion": np.log((recent.winner.sum() + .5) / (len(recent) + 1.)),
            "win_gap_cv": win_cv, "has_win_spacing": has_win,
            "final_gap_cv": final_cv, "has_final_spacing": has_final_spacing,
            "final_age_log": final_age_log, "has_prior_final": float(len(past) > 0),
            "final_cv_x_age": final_cv * final_age_log,
            "cluster_age_log": np.log1p(cluster_age),
            "has_prior_cluster": float(cluster_end is not None),
            "prior_final_count_check": len(past),
            "cluster_end": pd.Timestamp(cluster_end) if cluster_end is not None else pd.NaT,
        }
        same_grade = wins.loc[wins.school_category.eq(row.school_category)] if row.school_category in KNOWN_GRADES else wins.iloc[:0]
        distances = distance_miles(row.latitude, row.longitude, same_grade.latitude.to_numpy(), same_grade.longitude.to_numpy())
        for tau in TAUS:
            record[f"nearby_same_grade_{tau:g}"] = np.exp(-distances / tau).sum()
        rows.append(record)
    return pd.concat([f, pd.DataFrame(rows)], axis=1)


def extra_columns(model, tau):
    names = tuple(itertools.chain.from_iterable(BLOCKS.values())) if model == "all_features" else BLOCKS.get(model, ())
    return tuple(f"nearby_same_grade_{tau:g}" if name == "nearby_same_grade" else name for name in names)


def objective(theta, X, codes, n_firms, groups, penalties, firm_ridge):
    k = X.shape[1]
    beta, alpha = theta[:k], theta[k:]
    u = X @ beta + alpha[codes]
    top, exponentials, total = groups.lse(u)
    residual = exponentials / total[groups.gid] - groups.y
    loss = (np.sum(top + np.log(total)) - groups.y @ u
            + .5 * np.dot(penalties, beta * beta) + .5 * firm_ridge * (alpha @ alpha))
    gradient = np.r_[X.T @ residual + penalties * beta,
                     np.bincount(codes, weights=residual, minlength=n_firms) + firm_ridge * alpha]
    return float(loss), gradient


def score(frame, year, model, params, diagnostics):
    h, tau, ridge, firm_ridge = params
    train, test = frame.selection_year.lt(year), frame.selection_year.eq(year)
    if model == "baseline":
        return wf.run_model(frame, train, test, m2_design, (h, None, tau), ridge, firm_ridge)[0]
    tr, te = frame.loc[train], frame.loc[test]
    cols = extra_columns(model, tau)
    Xtr = np.column_stack([m2_design(tr, (h, None, tau)), tr[list(cols)].to_numpy(float)])
    Xte = np.column_stack([m2_design(te, (h, None, tau)), te[list(cols)].to_numpy(float)])
    mu, sd = Xtr.mean(0), Xtr.std(0)
    sd[sd == 0] = 1.
    Xtr, Xte = (Xtr - mu) / sd, (Xte - mu) / sd
    firms = {firm: i for i, firm in enumerate(tr.firm_id.unique())}
    codes = tr.firm_id.map(firms).to_numpy(int)
    test_codes = te.firm_id.map(firms).fillna(-1).to_numpy(int)
    penalties = np.r_[np.full(5, ridge), np.full(len(cols), NEW_RIDGE_MULTIPLIER * ridge)]
    args = (Xtr, codes, len(firms), wf.Groups(tr), penalties, firm_ridge)
    result = minimize(objective, np.zeros(Xtr.shape[1] + len(firms)), args=args, jac=True, method="L-BFGS-B",
                      options={"maxiter": 1000})
    retried = not result.success
    if retried:
        result = minimize(objective, result.x, args=args, jac=True, method="L-BFGS-B", options={"maxiter": 2000})
    diagnostics.append(dict(year=int(year), model=model, half_life=h, tau=tau, ridge=ridge,
                            firm_ridge=firm_ridge, success=bool(result.success), retried=retried,
                            iterations=int(result.nit), message=str(result.message)))
    if not result.success or not np.isfinite(result.fun):
        raise RuntimeError(f"Fit did not converge: {year}, {model}, {params}")
    return wf.winner_loss(te, Xte, result.x[:Xtr.shape[1]], result.x[Xtr.shape[1]:], test_codes)[0]


def evaluate(frame):
    grid = list(itertools.product(wf.HALF_LIVES, TAUS, wf.LAMBDAS, wf.FIRM_LAMBDAS))
    cache, diagnostics, chosen, rows = {}, [], [], []
    for year in sorted(y for y in frame.selection_year.unique() if y >= wf.OUTER_START):
        test = frame.loc[frame.selection_year.eq(year)]
        first = test.iloc[wf.Groups(test).starts]
        out = dict(selection_id=first.selection_id.to_numpy(), year=year)
        inner = sorted(y for y in frame.selection_year.unique() if y < year)[-wf.INNER_YEARS:]
        for model in MODELS:
            losses = []
            for params in grid:
                total = 0.
                for fold in inner:
                    key = (fold, model, params)
                    if key not in cache:
                        cache[key] = score(frame, fold, model, params, diagnostics).sum()
                    total += cache[key]
                losses.append(total)
            best = grid[int(np.argmin(losses))]
            out[model] = score(frame, year, model, best, diagnostics)
            chosen.append(dict(year=int(year), model=model, half_life=best[0], tau=best[1],
                               ridge=best[2], firm_ridge=best[3], new_ridge=NEW_RIDGE_MULTIPLIER * best[2]))
        rows.append(pd.DataFrame(out))
        print(f"{year}: {len(first)} rankings scored", flush=True)
    return pd.concat(rows, ignore_index=True), pd.DataFrame(chosen), pd.DataFrame(diagnostics)


def summarize(losses):
    rows = []
    for start in (2014, 2019):
        d = losses.loc[losses.year.ge(start)]
        idx = np.random.default_rng(wf.SEED).integers(0, len(d), size=(wf.BOOT_DRAWS, len(d)))
        candidates = MODELS[1:]
        gains = np.column_stack([(d.baseline - d[model]).to_numpy() for model in candidates])
        boots = gains[idx].mean(1)
        means = gains.mean(0)
        # Simultaneous centered-bootstrap bands for these six comparisons only.
        radius = np.quantile(np.max(np.abs(boots - means), axis=1), .95)
        rows.append(dict(window=f"{start}-{int(d.year.max())}", model="baseline", rankings=len(d),
                         log_loss=d.baseline.mean(), gain=0., gain_lo=0., gain_hi=0.,
                         simultaneous_lo=0., simultaneous_hi=0.))
        for j, model in enumerate(candidates):
            lo, hi = np.quantile(boots[:, j], [.025, .975])
            rows.append(dict(window=f"{start}-{int(d.year.max())}", model=model, rankings=len(d),
                             log_loss=d[model].mean(), gain=means[j], gain_lo=lo, gain_hi=hi,
                             simultaneous_lo=means[j] - radius, simultaneous_hi=means[j] + radius))
    return pd.DataFrame(rows)


def build(root: Path):
    inputs = ["data/processed/model_frame.csv", "data/reference/selection_locations.csv",
              "data/processed/budget_location/feature_audit.csv",
              "data/processed/m2_budget_location/walk_forward_losses.csv"]
    previous_meta = json.loads((root / "data/processed/budget_location/run_metadata.json").read_text())
    if hashlib.sha256((root / inputs[0]).read_bytes()).hexdigest() != previous_meta["inputs"][inputs[0]]:
        raise ValueError("Model frame changed since the location audit")
    frame = wf.load(root / inputs[0])
    locations = pd.read_csv(root / inputs[1])[["selection_id", "town", "latitude", "longitude"]]
    frame = frame.merge(locations, on="selection_id", how="left", validate="many_to_one")
    if frame[["town", "latitude", "longitude"]].isna().any().any():
        raise ValueError("Missing reviewed location mapping")
    nearby = pd.read_csv(root / inputs[2], usecols=["selection_id", "firm_id", *[f"nearby_{tau:g}" for tau in TAUS]])
    frame = frame.merge(nearby, on=["selection_id", "firm_id"], how="left", validate="one_to_one")
    if frame[[f"nearby_{tau:g}" for tau in TAUS]].isna().any().any():
        raise ValueError("Missing audited nearby histories")
    frame = wf.add_decayed_wins(add_features(frame), wf.HALF_LIVES)
    out = root / "data/processed/finalist_patterns"
    out.mkdir(exist_ok=True)
    feature_cols = list(dict.fromkeys(c for tau in TAUS for model in MODELS[1:] for c in extra_columns(model, tau)))
    frame[["selection_id", "firm_id", "selection_date", "district_key", "winner", "school_category",
           "prior_final_count_check", "cluster_end", *feature_cols]].to_csv(out / "feature_audit.csv", index=False)
    losses, chosen, diagnostics = evaluate(frame)
    previous = pd.read_csv(root / inputs[3])[["selection_id", "M2_location"]]
    check = losses.merge(previous, on="selection_id", validate="one_to_one")
    if len(check) != len(previous) or not np.allclose(check.baseline, check.M2_location, atol=1e-10, rtol=0):
        raise ValueError("M2 + location baseline did not reproduce per ranking")
    summary = summarize(losses)
    for name, table in [("walk_forward_losses", losses), ("chosen_hyperparameters", chosen),
                        ("optimizer_diagnostics", diagnostics), ("summary", summary)]:
        table.to_csv(out / f"{name}.csv", index=False)
    metadata = dict(date="2026-12-11", models=list(MODELS), feature_blocks=BLOCKS,
                    half_lives=wf.HALF_LIVES, taus=list(TAUS), ridges=wf.LAMBDAS,
                    firm_ridges=wf.FIRM_LAMBDAS, new_ridge_multiplier=NEW_RIDGE_MULTIPLIER,
                    recent_years=RECENT_YEARS, cluster_days=CLUSTER_DAYS, cluster_min=CLUSTER_MIN,
                    known_grades=list(KNOWN_GRADES), outer_start=wf.OUTER_START, inner_years=wf.INNER_YEARS,
                    bootstrap_draws=wf.BOOT_DRAWS, seed=wf.SEED,
                    baseline_reproduced_per_ranking=True,
                    inputs={p: hashlib.sha256((root / p).read_bytes()).hexdigest() for p in inputs},
                    python=platform.python_version(), numpy=np.__version__,
                    pandas=pd.__version__, scipy=scipy.__version__)
    (out / "run_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(summary.round(4).to_string(index=False))
    return summary
