"""Retest M2 + location after pooling only the pre-existing reviewed spelling pairs."""
from __future__ import annotations

import hashlib
import itertools
import json
from pathlib import Path
import platform

import numpy as np
import pandas as pd
import scipy

from msba_dsp.models import walk_forward as wf
from msba_dsp.processing.build import add_decision_date_features
from msba_dsp.research.budget_location import TAUS, distance_miles, m2_design
from msba_dsp.research.model_diagnostics import ranking_metrics, paired_mean_interval, replay_fit


def mapping_from_pairs(ids, pairs):
    parent = {firm: firm for firm in ids}

    def root(firm):
        while parent.get(firm, firm) != firm:
            firm = parent[firm]
        return firm

    selected = pairs.loc[pairs.status.eq("resolved") & pairs.in_spelling_pool.eq(1) & pairs.joint_venture_line.eq(0)]
    for pair in selected.itertuples():
        if pair.firm_a_id not in parent or pair.firm_b_id not in parent:
            raise ValueError("A reviewed ID is missing from source competitors")
        parent[root(pair.firm_b_id)] = root(pair.firm_a_id)
    return {firm: root(firm) for firm in parent}, selected.copy()


def rebuild(competitors, events, mapping):
    c = competitors.copy()
    c["original_firm_id"] = c.firm_id
    c["firm_id"] = c.firm_id.map(mapping)
    if c.firm_id.isna().any():
        raise ValueError("Incomplete ID mapping")
    sample = c.loc[c.in_model_sample]
    collisions = sample.loc[sample.duplicated(["selection_id", "firm_id"], keep=False)]
    if not collisions.empty:
        raise ValueError("Pooling creates duplicate alternatives; review instead of changing choice sets")
    original_keys = competitors.drop_duplicates("firm_id").set_index("firm_id").canonical_key
    c["canonical_key"] = c.firm_id.map(original_keys)
    frame = add_decision_date_features(c, events)
    provenance = sample[["selection_id", "firm_id", "original_firm_id"]]
    frame = frame.merge(provenance, on=["selection_id", "firm_id"], validate="one_to_one")
    frame["selection_date"] = pd.to_datetime(frame.selection_date)
    return frame.sort_values(["selection_date", "selection_id", "published_rank"]).reset_index(drop=True)


def histories(frame, locations):
    f = frame.merge(locations[["selection_id", "latitude", "longitude"]], on="selection_id", how="left", validate="many_to_one")
    if f[["latitude", "longitude"]].isna().any().any():
        raise ValueError("Missing reviewed town locations")
    wins = f.loc[f.winner.eq(1)]
    for tau in TAUS:
        f[f"nearby_{tau:g}"] = 0.
    for i, row in f.iterrows():
        earlier = wins.loc[wins.firm_id.eq(row.firm_id) & wins.selection_date.lt(row.selection_date)]
        distances = distance_miles(row.latitude, row.longitude, earlier.latitude.to_numpy(), earlier.longitude.to_numpy())
        for tau in TAUS:
            f.loc[i, f"nearby_{tau:g}"] = np.exp(-distances / tau).sum()
    return wf.add_decayed_wins(f, wf.HALF_LIVES)


def verify_source_rebuild(frame, original):
    cols = ["prior_wins", "prior_finals", "prior_grade_wins", "newcomer",
            "wins_previous_3y", "winner", "published_rank", "n_finalists",
            "selection_date", "selection_year", "school_category"]
    joined = frame[["selection_id", "firm_id", *cols]].merge(
        original[["selection_id", "firm_id", *cols]], on=["selection_id", "firm_id"],
        suffixes=("_rebuilt", "_stored"), validate="one_to_one")
    if len(joined) != len(original):
        raise ValueError("Source rebuild changes the reference sample")
    for name in cols:
        if not np.array_equal(joined[name + "_rebuilt"], joined[name + "_stored"]):
            raise ValueError(f"Source rebuild fails to reproduce {name}")


def evaluate(frame, fixed_choices):
    grid = list(itertools.product(wf.HALF_LIVES, TAUS, wf.LAMBDAS, wf.FIRM_LAMBDAS))
    choices = fixed_choices.loc[fixed_choices.model.eq("M2_location")].set_index("year")
    cache, predictions, chosen = {}, [], []
    for year, frozen in choices.iterrows():
        inner = sorted(y for y in frame.selection_year.unique() if y < year)[-wf.INNER_YEARS:]
        scores = []
        for params in grid:
            h, tau, ridge, firm_ridge = params
            total = 0.
            for fold in inner:
                key = (fold, params)
                if key not in cache:
                    loss, _ = wf.run_model(frame, frame.selection_year.lt(fold), frame.selection_year.eq(fold),
                                           m2_design, (h, None, tau), ridge, firm_ridge)
                    cache[key] = loss.sum()
                total += cache[key]
            scores.append(total)
        best = grid[int(np.argmin(scores))]
        tr, te = frame.loc[frame.selection_year.lt(year)], frame.loc[frame.selection_year.eq(year)].copy()
        original_params = (frozen.half_life, frozen.tau, frozen.ridge, frozen.firm_ridge)
        for name, params in (("pooled_fixed", original_params), ("pooled_retuned", best)):
            h, tau, ridge, firm_ridge = params
            _, probabilities, _, unseen, _ = replay_fit(tr, te, m2_design, (h, None, tau), ridge, firm_ridge)
            te[name] = probabilities
            if name == "pooled_retuned":
                te["unseen_at_year_fit"] = unseen
            chosen.append(dict(year=int(year), model=name, half_life=h, tau=tau,
                               ridge=ridge, firm_ridge=firm_ridge, train_firms=tr.firm_id.nunique()))
        predictions.append(te)
        print(f"{year}: {te.selection_id.nunique()} rankings scored", flush=True)
    return pd.concat(predictions, ignore_index=True), pd.DataFrame(chosen)


def summarize(metrics, affected):
    rows = []
    base = metrics["reference"].set_index("selection_id")
    for start in (2014, 2019):
        for cohort in ("all", "directly_changed", "unchanged_predictors_and_id"):
            for model, table in metrics.items():
                d = table.loc[table.year.ge(start)].set_index("selection_id")
                if cohort != "all":
                    flag = d.index.to_series().map(affected).astype(bool).to_numpy()
                    d = d.loc[flag if cohort == "directly_changed" else ~flag]
                if d.empty:
                    continue
                original = base.loc[d.index]
                gain, lo, hi = paired_mean_interval(original.log_loss.to_numpy() - d.log_loss.to_numpy())
                ag, al, ah = paired_mean_interval(d.accuracy.to_numpy() - original.accuracy.to_numpy())
                rows.append(dict(window=f"{start}-{int(d.year.max())}", cohort=cohort, model=model,
                                 rankings=len(d), log_loss=d.log_loss.mean(), brier=d.brier.mean(),
                                 accuracy=d.accuracy.mean(), mean_favorite_confidence=d.confidence.mean(),
                                 loss_gain=gain, loss_gain_lo=lo, loss_gain_hi=hi,
                                 accuracy_gain=ag, accuracy_gain_lo=al, accuracy_gain_hi=ah))
    return pd.DataFrame(rows)


def build(root: Path):
    paths = ["data/processed/competitors.csv", "data/processed/selection_events.csv",
             "data/processed/model_frame.csv", "data/processed/near_duplicate_resolution.csv",
             "data/reference/selection_locations.csv",
             "data/processed/m2_budget_location/chosen_hyperparameters.csv",
             "data/processed/model_diagnostics/predictions.csv",
             "data/processed/model_diagnostics/run_metadata.json"]
    prior_meta = json.loads((root / paths[7]).read_text())
    for path in (paths[2], paths[3], paths[5]):
        if hashlib.sha256((root / path).read_bytes()).hexdigest() != prior_meta["inputs"][path]:
            raise ValueError(f"Frozen reference input changed: {path}")
    c = pd.read_csv(root / paths[0], keep_default_na=False)
    for column in ("in_model_sample", "joint_venture"):
        c[column] = c[column].astype(str).map({"True": True, "False": False})
        if c[column].isna().any():
            raise ValueError("Invalid source boolean")
    c["rank_num"] = pd.to_numeric(c.rank_num, errors="coerce")
    events = pd.read_csv(root / paths[1], keep_default_na=False)
    original = wf.load(root / paths[2])
    pairs = pd.read_csv(root / paths[3], keep_default_na=False)
    mapping, used_pairs = mapping_from_pairs(c.firm_id.unique(), pairs)
    identity = {firm: firm for firm in c.firm_id.unique()}
    source_original = rebuild(c, events, identity)
    verify_source_rebuild(source_original, original)
    locations = pd.read_csv(root / paths[4])
    before = histories(source_original, locations)
    pooled = histories(rebuild(c, events, mapping), locations)
    if not np.array_equal(before[["selection_id", "original_firm_id", "winner", "published_rank"]].to_numpy(),
                          pooled[["selection_id", "original_firm_id", "winner", "published_rank"]].to_numpy()):
        raise ValueError("Pooling changes alternatives, outcomes, order, or dates")
    fixed = pd.read_csv(root / paths[5])
    reference = pd.read_csv(root / paths[6])
    reference["selection_date"] = pd.to_datetime(reference.selection_date)
    # Replay the identity mapping using source-rebuilt history before any sensitivity.
    for year, choice in fixed.loc[fixed.model.eq("M2_location")].set_index("year").iterrows():
        tr, te = before.loc[before.selection_year.lt(year)], before.loc[before.selection_year.eq(year)]
        _, p, _, _, _ = replay_fit(tr, te, m2_design, (choice.half_life, None, choice.tau), choice.ridge, choice.firm_ridge)
        checks = te[["selection_id", "original_firm_id"]].assign(p_rebuilt=p).merge(
            reference[["selection_id", "firm_id", "p_model"]], left_on=["selection_id", "original_firm_id"],
            right_on=["selection_id", "firm_id"], validate="one_to_one")
        if len(checks) != len(te) or not np.allclose(checks.p_rebuilt, checks.p_model, rtol=0, atol=1e-10):
            raise ValueError("Source rebuilt reference probabilities do not reproduce")
    features = ["prior_wins", "prior_finals", "prior_grade_wins", "newcomer",
                *[f"decay_wins_h{h:g}" for h in wf.HALF_LIVES], *[f"nearby_{tau:g}" for tau in TAUS]]
    change = before[["selection_id", "original_firm_id"]].copy()
    changed = before.firm_id.ne(pooled.firm_id).to_numpy()
    change["pooled_firm_id"] = pooled.firm_id
    for feature in features:
        change["old_" + feature] = before[feature]
        change["new_" + feature] = pooled[feature]
        changed |= ~np.isclose(before[feature], pooled[feature], rtol=0, atol=1e-12)
    change["directly_changed"] = changed
    affected = change.groupby("selection_id").directly_changed.any()
    out = root / "data/processed/alias_sensitivity"
    out.mkdir(exist_ok=True)
    used_pairs.to_csv(out / "pooled_pairs.csv", index=False)
    pooled.to_csv(out / "rebuilt_model_frame.csv", index=False)
    change.to_csv(out / "feature_changes.csv", index=False)
    predictions, choices = evaluate(pooled, fixed)
    joined = predictions.merge(reference[["selection_id", "firm_id", "p_model"]],
                               left_on=["selection_id", "original_firm_id"], right_on=["selection_id", "firm_id"],
                               suffixes=("", "_reference"), validate="one_to_one")
    if joined.p_model.isna().any() or len(joined) != len(reference):
        raise ValueError("Predictions do not align to frozen reference")
    metrics = {"reference": ranking_metrics(joined, "p_model"),
               "pooled_fixed": ranking_metrics(joined, "pooled_fixed"),
               "pooled_retuned": ranking_metrics(joined, "pooled_retuned")}
    summary = summarize(metrics, affected)
    per_ranking = metrics["reference"][["selection_id", "year"]].copy()
    for model, table in metrics.items():
        other = table.set_index("selection_id")
        for metric in ("log_loss", "accuracy", "brier"):
            per_ranking[f"{model}_{metric}"] = per_ranking.selection_id.map(other[metric])
    per_ranking["directly_changed"] = per_ranking.selection_id.map(affected)
    for name, table in [("predictions", joined), ("chosen_hyperparameters", choices),
                        ("per_ranking", per_ranking), ("summary", summary)]:
        table.to_csv(out / f"{name}.csv", index=False)
    metadata = dict(date="2026-12-14", pairs=len(used_pairs), source_rebuild_reproduced=True,
                    frozen_probabilities_reproduced_atol=1e-10, choice_collisions=0,
                    original_firms=int(before.firm_id.nunique()), pooled_firms=int(pooled.firm_id.nunique()),
                    half_lives=wf.HALF_LIVES, taus=list(TAUS), ridges=wf.LAMBDAS, firm_ridges=wf.FIRM_LAMBDAS,
                    outer_start=wf.OUTER_START, inner_years=wf.INNER_YEARS,
                    bootstrap_draws=wf.BOOT_DRAWS, seed=wf.SEED,
                    inputs={p: hashlib.sha256((root / p).read_bytes()).hexdigest() for p in paths},
                    python=platform.python_version(), numpy=np.__version__, pandas=pd.__version__, scipy=scipy.__version__)
    (out / "run_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(summary.round(4).to_string(index=False))
    return summary
