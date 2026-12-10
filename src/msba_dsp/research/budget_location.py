"""Retrospective budget-size and town-proximity ablations against M0.

All dates governing history are strictly earlier than the selection date.
Target budgets are eventual schematic budgets, explicitly retrospective.
"""
from __future__ import annotations

import hashlib
import json
import platform
import scipy
import itertools
from pathlib import Path

import numpy as np
import pandas as pd

from msba_dsp.models import walk_forward as wf

SIGMAS = (0.25, 0.5)
TAUS = (10.0, 25.0, 50.0)


def distance_miles(lat, lon, other_lat, other_lon):
    lat, lon, other_lat, other_lon = map(np.radians, (lat, lon, other_lat, other_lon))
    a = np.sin((other_lat - lat) / 2) ** 2 + np.cos(lat) * np.cos(other_lat) * np.sin((other_lon - lon) / 2) ** 2
    return 3958.7613 * 2 * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


def prepare(frame, locations, matches, budgets):
    accepted = matches.loc[matches.match_status.str.startswith("reviewed"), ["selection_id", "cost_id"]]
    if accepted.selection_id.duplicated().any() or accepted.cost_id.duplicated().any():
        raise ValueError("Reviewed budget joins must be one-to-one")
    b = budgets.copy()
    # Month-end is conservative: a selection during the approval month cannot use it.
    b["board_available"] = pd.to_datetime(b.board_month, format="%b-%y", errors="coerce") + pd.offsets.MonthEnd(0)
    b = b.rename(columns={"firm_id": "cost_firm_id"})
    f = frame.merge(locations[["selection_id", "latitude", "longitude"]], on="selection_id", validate="many_to_one")
    f = f.merge(accepted, on="selection_id", how="left", validate="many_to_one")
    f = f.merge(b[["cost_id", "total_project_budget", "board_available", "cost_firm_id"]], on="cost_id", how="left", validate="many_to_one")
    f = f.sort_values(["selection_date", "selection_id", "published_rank"]).reset_index(drop=True)
    f["budget_available"] = f.total_project_budget.notna()
    # The source names the designer separately from published rank 1. Do not silently
    # credit a budget project to a different designer or conflate a joint venture.
    f["budget_history_eligible"] = f.budget_available & f.board_available.notna() & f.firm_id.eq(f.cost_firm_id)
    wins = f.loc[f.winner.eq(1)]
    for tau in TAUS:
        f[f"nearby_{tau:g}"] = 0.0
    for sigma in SIGMAS:
        f[f"budget_{sigma:g}"] = 0.0
    for i, row in f.iterrows():
        past = wins.loc[wins.firm_id.eq(row.firm_id) & wins.selection_date.lt(row.selection_date)]
        if pd.notna(row.latitude) and pd.notna(row.longitude):
            valid = past.loc[past.latitude.notna() & past.longitude.notna()]
            distances = distance_miles(row.latitude, row.longitude, valid.latitude.to_numpy(), valid.longitude.to_numpy())
            for tau in TAUS:
                f.loc[i, f"nearby_{tau:g}"] = np.exp(-distances / tau).sum()
        if row.budget_available:
            valid = past.loc[past.budget_history_eligible & past.board_available.lt(row.selection_date)]
            delta = np.log(row.total_project_budget) - np.log(valid.total_project_budget.to_numpy())
            for sigma in SIGMAS:
                f.loc[i, f"budget_{sigma:g}"] = np.exp(-(delta ** 2) / (2 * sigma ** 2)).sum()
    return f


def design(frame, params):
    sigma, tau = params
    cols = [np.log1p(frame.prior_wins.to_numpy(float))]
    if sigma is not None:
        cols.append(frame[f"budget_{sigma:g}"].to_numpy(float))
    if tau is not None:
        cols.append(frame[f"nearby_{tau:g}"].to_numpy(float))
    return np.column_stack(cols)


def m2_design(frame, params):
    half_life, sigma, tau = params
    cols = [wf.m1_design(frame, half_life)]
    if sigma is not None:
        cols.append(frame[[f"budget_{sigma:g}"]].to_numpy(float))
    if tau is not None:
        cols.append(frame[[f"nearby_{tau:g}"]].to_numpy(float))
    return np.column_stack(cols)


def evaluate(frame, base="M0"):
    grids = {
        "M0": [((None, None), lam, None) for lam in wf.LAMBDAS],
        "budget": [((s, None), lam, None) for s, lam in itertools.product(SIGMAS, wf.LAMBDAS)],
        "location": [((None, t), lam, None) for t, lam in itertools.product(TAUS, wf.LAMBDAS)],
        "budget_location": [((s, t), lam, None) for s, t, lam in itertools.product(SIGMAS, TAUS, wf.LAMBDAS)],
    }
    design_function = design
    if base == "M2":
        grids = {
            name: [((h, sigma, tau), lam, firm_lam)
                   for h, (sigma, tau), lam, firm_lam in itertools.product(
                       wf.HALF_LIVES, scales, wf.LAMBDAS, wf.FIRM_LAMBDAS)]
            for name, scales in {
                "M2": [(None, None)],
                "M2_budget": [(s, None) for s in SIGMAS],
                "M2_location": [(None, t) for t in TAUS],
                "M2_budget_location": list(itertools.product(SIGMAS, TAUS)),
            }.items()
        }
        design_function = m2_design
    elif base != "M0":
        raise ValueError(f"Unknown base: {base}")
    rows, chosen = [], []
    # Cache inner fold losses: the same fold/grid is reused across outer years.
    cache = {}
    for year in sorted(y for y in frame.selection_year.unique() if y >= wf.OUTER_START):
        train, test = frame.selection_year.lt(year), frame.selection_year.eq(year)
        te = frame.loc[test]
        g = wf.Groups(te)
        first = te.iloc[g.starts]
        out = first[["selection_id", "selection_year", "budget_available"]].rename(columns={"selection_year": "year"}).copy()
        out["equal"] = np.log(first.n_finalists.to_numpy(float))
        inner = sorted(y for y in frame.selection_year.unique() if y < year)[-wf.INNER_YEARS:]
        for name, grid in grids.items():
            scores = []
            for params in grid:
                total = 0.0
                for y in inner:
                    key = (y, params)
                    if key not in cache:
                        losses, _ = wf.run_model(frame, frame.selection_year.lt(y), frame.selection_year.eq(y), design_function, *params)
                        cache[key] = losses.sum()
                    total += cache[key]
                scores.append(total)
            best = grid[int(np.argmin(scores))]
            out[name], _ = wf.run_model(frame, train, test, design_function, *best)
            record = dict(year=year, model=name, sigma=best[0][-2], tau=best[0][-1], ridge=best[1])
            if base == "M2":
                record.update(half_life=best[0][0], firm_ridge=best[2])
            chosen.append(record)
        rows.append(out)
        print(f"{year}: {len(out)} rankings scored", flush=True)
    return pd.concat(rows, ignore_index=True), pd.DataFrame(chosen)


def summarize(losses, base="M0"):
    rows = []
    for start in (2014, 2019):
        for coverage in ("all", "matched_budget"):
            d = losses.loc[losses.year.ge(start)]
            if coverage == "matched_budget":
                d = d.loc[d.budget_available]
            if d.empty:
                continue
            idx = np.random.default_rng(wf.SEED).integers(0, len(d), size=(wf.BOOT_DRAWS, len(d)))
            models = ("M0", "budget", "location", "budget_location") if base == "M0" else (
                "M2", "M2_budget", "M2_location", "M2_budget_location")
            for model in models:
                gain = (d[base] - d[model]).to_numpy()
                boots = gain[idx].mean(1)
                lo, hi = np.quantile(boots, [0.025, 0.975])
                rows.append(dict(window=f"{start}-{int(d.year.max())}", coverage=coverage, model=model,
                                 rankings=len(d), log_loss=d[model].mean(), **{f"gain_vs_{base}": gain.mean()}, gain_lo=lo, gain_hi=hi))
    return pd.DataFrame(rows)


def build(root: Path):
    frame = wf.load(root / "data/processed/model_frame.csv")
    locations = pd.read_csv(root / "data/reference/selection_locations.csv")
    matches = pd.read_csv(root / "data/reference/selection_budget_matches.csv")
    budgets = pd.read_csv(root / "data/processed/schematic_project_budgets.csv")
    f = prepare(frame, locations, matches, budgets)
    out = root / "data/processed/budget_location"
    out.mkdir(exist_ok=True)
    f[["selection_id", "firm_id", "selection_date", "winner", "latitude", "longitude", "cost_id",
       "total_project_budget", "board_available", "cost_firm_id", "budget_available", "budget_history_eligible",
       *[f"budget_{s:g}" for s in SIGMAS], *[f"nearby_{t:g}" for t in TAUS]]].to_csv(out / "feature_audit.csv", index=False)
    losses, chosen = evaluate(f)
    losses.to_csv(out / "walk_forward_losses.csv", index=False)
    chosen.to_csv(out / "chosen_hyperparameters.csv", index=False)
    summary = summarize(losses)
    summary.to_csv(out / "summary.csv", index=False)
    winners = f.loc[f.winner.eq(1)]
    coverage = winners.groupby("selection_year").agg(
        rankings=("selection_id", "size"), matched_budgets=("budget_available", "sum"),
        dated_same_designer_history=("budget_history_eligible", "sum")).reset_index()
    coverage.to_csv(out / "coverage_by_year.csv", index=False)
    conflicts = winners.loc[winners.budget_available & ~winners.firm_id.eq(winners.cost_firm_id)]
    conflicts[["selection_id", "firm_raw", "cost_id", "cost_firm_id"]].to_csv(out / "designer_conflicts.csv", index=False)
    incremental = []
    for start in (2014, 2019):
        d = losses.loc[losses.year.ge(start)]
        delta = (d.location - d.budget_location).to_numpy()
        idx = np.random.default_rng(wf.SEED).integers(0, len(d), size=(wf.BOOT_DRAWS, len(d)))
        lo, hi = np.quantile(delta[idx].mean(1), [0.025, 0.975])
        incremental.append(dict(start=start, rankings=len(d),
                                gain_budget_location_vs_location=delta.mean(), lo=lo, hi=hi))
    pd.DataFrame(incremental).to_csv(out / "incremental_budget.csv", index=False)
    inputs = ["data/processed/model_frame.csv", "data/processed/schematic_project_budgets.csv",
              "data/reference/selection_locations.csv", "data/reference/selection_budget_matches.csv",
              "data/reference/cost_designer_aliases.csv"]
    metadata = dict(seed=wf.SEED, bootstrap_draws=wf.BOOT_DRAWS, outer_start=wf.OUTER_START,
                    inner_years=wf.INNER_YEARS, lambdas=wf.LAMBDAS, sigmas=list(SIGMAS),
                    taus_miles=list(TAUS),
                    inputs={p: hashlib.sha256((root / p).read_bytes()).hexdigest() for p in inputs},
                    python=platform.python_version(), numpy=np.__version__,
                    pandas=pd.__version__, scipy=scipy.__version__)
    (out / "run_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(summary.round(4).to_string(index=False))
    return f, summary


def build_m2(root: Path):
    frame = wf.load(root / "data/processed/model_frame.csv")
    f = prepare(
        frame,
        pd.read_csv(root / "data/reference/selection_locations.csv"),
        pd.read_csv(root / "data/reference/selection_budget_matches.csv"),
        pd.read_csv(root / "data/processed/schematic_project_budgets.csv"),
    )
    f = wf.add_decayed_wins(f, wf.HALF_LIVES)
    losses, chosen = evaluate(f, base="M2")
    # The expanded runner must reproduce the original M2 on every ranking.
    previous = pd.read_csv(root / "data/processed/walk_forward/walk_forward_losses.csv")
    check = losses.merge(previous[["selection_id", "M2"]], on="selection_id",
                         suffixes=("", "_original"), validate="one_to_one")
    if len(check) != len(previous) or not np.allclose(check.M2, check.M2_original, rtol=0, atol=1e-10):
        raise ValueError("M2 baseline does not reproduce the original experiment")
    out = root / "data/processed/m2_budget_location"
    out.mkdir(exist_ok=True)
    losses.to_csv(out / "walk_forward_losses.csv", index=False)
    chosen.to_csv(out / "chosen_hyperparameters.csv", index=False)
    summary = summarize(losses, base="M2")
    summary.to_csv(out / "summary.csv", index=False)
    # Direct paired comparisons also show whether added budget improves location.
    comparisons = []
    for start in (2014, 2019):
        d = losses.loc[losses.year.ge(start)]
        idx = np.random.default_rng(wf.SEED).integers(0, len(d), size=(wf.BOOT_DRAWS, len(d)))
        for candidate, baseline in (("M2_budget_location", "M2_location"),):
            gain = (d[baseline] - d[candidate]).to_numpy()
            lo, hi = np.quantile(gain[idx].mean(1), [0.025, 0.975])
            comparisons.append(dict(start=start, rankings=len(d), model=candidate, baseline=baseline,
                                    gain=gain.mean(), gain_lo=lo, gain_hi=hi))
    pd.DataFrame(comparisons).to_csv(out / "incremental_budget.csv", index=False)
    inputs = ["data/processed/model_frame.csv", "data/processed/schematic_project_budgets.csv",
              "data/reference/selection_locations.csv", "data/reference/selection_budget_matches.csv",
              "data/reference/cost_designer_aliases.csv"]
    metadata = dict(base="M2", baseline_reproduced_per_ranking=True, seed=wf.SEED,
                    bootstrap_draws=wf.BOOT_DRAWS, outer_start=wf.OUTER_START,
                    inner_years=wf.INNER_YEARS, lambdas=wf.LAMBDAS,
                    firm_lambdas=wf.FIRM_LAMBDAS, half_lives=wf.HALF_LIVES,
                    sigmas=list(SIGMAS), taus_miles=list(TAUS),
                    inputs={p: hashlib.sha256((root / p).read_bytes()).hexdigest() for p in inputs},
                    python=platform.python_version(), numpy=np.__version__,
                    pandas=pd.__version__, scipy=scipy.__version__)
    (out / "run_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(summary.round(4).to_string(index=False))
    return losses, summary
