"""Small listwise MLP benchmark with predeclared fixed history/location scales."""
from __future__ import annotations

import hashlib
import itertools
import json
import platform
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
from scipy.optimize import minimize

from msba_dsp.models import walk_forward as wf

WIDTHS = (4, 8)
RIDGES = (1.0, 10.0, 100.0)
SEEDS = (20261020, 20261021, 20261022)
FIRM_RIDGE = 4.0
HALF_LIFE = 5.0
TAU = 25.0


def design(frame, unused=None):
    return np.column_stack([wf.m1_design(frame, HALF_LIFE), frame[f"nearby_{TAU:g}"].to_numpy(float)])


def unpack(theta, n_features, width):
    end = n_features * width
    W = theta[:end].reshape(n_features, width)
    bias = theta[end:end + width]
    v = theta[end + width:end + 2 * width]
    return W, bias, v, theta[end + 2 * width:]


def objective(theta, X, codes, n_firms, groups, width, ridge):
    W, bias, v, alpha = unpack(theta, X.shape[1], width)
    hidden = np.tanh(X @ W + bias)
    utilities = hidden @ v + alpha[codes]
    top, exponentials, total = groups.lse(utilities)
    residual = exponentials / total[groups.gid] - groups.y
    network_end = X.shape[1] * width + 2 * width
    network = theta[:network_end]
    loss = (np.sum(top + np.log(total)) - groups.y @ utilities
            + .5 * ridge * (network @ network) + .5 * FIRM_RIDGE * (alpha @ alpha))
    hidden_grad = residual[:, None] * v * (1 - hidden ** 2)
    grad = np.concatenate([
        (X.T @ hidden_grad + ridge * W).ravel(),
        hidden_grad.sum(0) + ridge * bias,
        hidden.T @ residual + ridge * v,
        np.bincount(codes, weights=residual, minlength=n_firms) + FIRM_RIDGE * alpha,
    ])
    return float(loss), grad


def fit_predict(train, test, width, ridge, diagnostics, label):
    Xtr, Xte = design(train), design(test)
    mu, sd = Xtr.mean(0), Xtr.std(0)
    sd[sd == 0] = 1.
    Xtr, Xte = (Xtr - mu) / sd, (Xte - mu) / sd
    firms = {firm: i for i, firm in enumerate(train.firm_id.unique())}
    codes = train.firm_id.map(firms).to_numpy(int)
    test_codes = test.firm_id.map(firms).fillna(-1).to_numpy(int)
    tr_groups, te_groups = wf.Groups(train), wf.Groups(test)
    probabilities = []
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        initial = np.r_[
            rng.normal(0, 1 / np.sqrt(Xtr.shape[1]), (Xtr.shape[1], width)).ravel(),
            np.zeros(width), rng.normal(0, 1 / np.sqrt(width), width), np.zeros(len(firms)),
        ]
        args = (Xtr, codes, len(firms), tr_groups, width, ridge)
        result = minimize(objective, initial, args=args, method="L-BFGS-B", jac=True,
                          options={"maxiter": 1000, "ftol": 1e-10, "gtol": 1e-6})
        retried = not result.success
        if retried:
            result = minimize(objective, result.x, args=args, method="L-BFGS-B", jac=True,
                              options={"maxiter": 2000, "ftol": 1e-10, "gtol": 1e-6})
        diagnostics.append(dict(fold=label, width=width, ridge=ridge, seed=seed,
                                success=bool(result.success), retried=retried,
                                iterations=int(result.nit), message=str(result.message)))
        if not result.success or not np.isfinite(result.fun):
            raise RuntimeError(f"MLP optimization failed: {label}, {width}, {ridge}, {seed}")
        W, bias, v, alpha = unpack(result.x, Xtr.shape[1], width)
        effects = np.zeros(len(test))
        known = test_codes >= 0
        effects[known] = alpha[test_codes[known]]
        utilities = np.tanh(Xte @ W + bias) @ v + effects
        probabilities.append(te_groups.probs(utilities))
    ensemble = np.mean(probabilities, axis=0)
    return -np.log(np.clip(ensemble[te_groups.y == 1], 1e-12, 1)), ensemble


def evaluate(frame):
    grid = list(itertools.product(WIDTHS, RIDGES))
    neural_cache, linear_cache = {}, {}
    rows, chosen, diagnostics, probability_rows = [], [], [], []
    for year in sorted(y for y in frame.selection_year.unique() if y >= wf.OUTER_START):
        inner = sorted(y for y in frame.selection_year.unique() if y < year)[-wf.INNER_YEARS:]
        neural_scores, linear_scores = [], []
        for width, ridge in grid:
            total = 0.
            for fold in inner:
                key = (fold, width, ridge)
                if key not in neural_cache:
                    tr = frame.loc[frame.selection_year.lt(fold)]
                    te = frame.loc[frame.selection_year.eq(fold)]
                    neural_cache[key] = fit_predict(tr, te, width, ridge, diagnostics, f"inner_{fold}")[0].sum()
                total += neural_cache[key]
            neural_scores.append(total)
        for ridge in RIDGES:
            total = 0.
            for fold in inner:
                key = (fold, ridge)
                if key not in linear_cache:
                    losses, _ = wf.run_model(frame, frame.selection_year.lt(fold), frame.selection_year.eq(fold),
                                             design, None, ridge, FIRM_RIDGE)
                    linear_cache[key] = losses.sum()
                total += linear_cache[key]
            linear_scores.append(total)
        width, ridge = grid[int(np.argmin(neural_scores))]
        linear_ridge = RIDGES[int(np.argmin(linear_scores))]
        train_mask, test_mask = frame.selection_year.lt(year), frame.selection_year.eq(year)
        tr, te = frame.loc[train_mask], frame.loc[test_mask]
        neural_loss, probabilities = fit_predict(tr, te, width, ridge, diagnostics, f"outer_{year}")
        linear_loss, _ = wf.run_model(frame, train_mask, test_mask, design, None, linear_ridge, FIRM_RIDGE)
        first = te.iloc[wf.Groups(te).starts]
        rows.append(pd.DataFrame(dict(selection_id=first.selection_id.to_numpy(), year=year,
                                      MLP=neural_loss, matched_linear=linear_loss)))
        probability_rows.append(te[["selection_id", "firm_id", "winner"]].assign(probability=probabilities, year=year))
        chosen.append(dict(year=int(year), width=width, ridge=ridge, linear_ridge=linear_ridge))
        print(f"{year}: {len(first)} rankings scored; width={width}, ridge={ridge:g}", flush=True)
    return (pd.concat(rows, ignore_index=True), pd.DataFrame(chosen),
            pd.DataFrame(diagnostics), pd.concat(probability_rows, ignore_index=True))


def summarize(losses):
    rows = []
    for start in (2014, 2019):
        d = losses.loc[losses.year.ge(start)]
        idx = np.random.default_rng(wf.SEED).integers(0, len(d), size=(wf.BOOT_DRAWS, len(d)))
        for model in ("M2_location", "matched_linear", "MLP"):
            record = dict(window=f"{start}-{int(d.year.max())}", model=model,
                          rankings=len(d), log_loss=d[model].mean())
            for baseline in ("M2_location", "matched_linear"):
                delta = (d[baseline] - d[model]).to_numpy()
                lo, hi = np.quantile(delta[idx].mean(1), [.025, .975])
                record.update({f"gain_vs_{baseline}": delta.mean(),
                               f"gain_vs_{baseline}_lo": lo, f"gain_vs_{baseline}_hi": hi})
            rows.append(record)
    return pd.DataFrame(rows)


def build(root: Path):
    paths = ["data/processed/model_frame.csv", "data/processed/budget_location/feature_audit.csv",
             "data/processed/m2_budget_location/walk_forward_losses.csv"]
    prior_meta = json.loads((root / "data/processed/budget_location/run_metadata.json").read_text())
    if hashlib.sha256((root / paths[0]).read_bytes()).hexdigest() != prior_meta["inputs"][paths[0]]:
        raise ValueError("Model frame changed since the location-feature audit")
    f = wf.load(root / paths[0])
    location = pd.read_csv(root / paths[1], usecols=["selection_id", "firm_id", f"nearby_{TAU:g}"])
    f = f.merge(location, on=["selection_id", "firm_id"], validate="one_to_one", how="left")
    if f[f"nearby_{TAU:g}"].isna().any():
        raise ValueError("Missing audited location history")
    f = wf.add_decayed_wins(f, [HALF_LIFE])
    losses, chosen, diagnostics, probabilities = evaluate(f)
    benchmark = pd.read_csv(root / paths[2], usecols=["selection_id", "M2_location"])
    losses = losses.merge(benchmark, on="selection_id", validate="one_to_one", how="left")
    if losses.M2_location.isna().any() or len(losses) != len(benchmark):
        raise ValueError("Benchmark rankings do not align")
    summary = summarize(losses)
    out = root / "data/processed/mlp_benchmark"
    out.mkdir(exist_ok=True)
    for name, table in [("walk_forward_losses", losses), ("chosen_hyperparameters", chosen),
                        ("optimizer_diagnostics", diagnostics), ("predictions", probabilities),
                        ("summary", summary)]:
        table.to_csv(out / f"{name}.csv", index=False)
    metadata = dict(widths=list(WIDTHS), ridges=list(RIDGES), seeds=list(SEEDS), activation="tanh",
                    half_life=HALF_LIFE, tau_miles=TAU, firm_ridge=FIRM_RIDGE,
                    seed_aggregation="mean probabilities", outer_start=wf.OUTER_START,
                    inner_years=wf.INNER_YEARS, bootstrap_draws=wf.BOOT_DRAWS, bootstrap_seed=wf.SEED,
                    inputs={p: hashlib.sha256((root / p).read_bytes()).hexdigest() for p in paths},
                    python=platform.python_version(), numpy=np.__version__,
                    pandas=pd.__version__, scipy=scipy.__version__)
    (out / "run_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(summary.round(4).to_string(index=False))
    return summary
