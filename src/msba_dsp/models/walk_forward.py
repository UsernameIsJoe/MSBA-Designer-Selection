"""Improved rank-1 forecast for MSBA Designer Selection Panel rankings.

Reads the repo's leakage-checked model frame (data/processed/model_frame.csv)
and compares, on a rolling walk-forward test (fit on all years before Y,
score year Y):

  equal        equal probability within each list
  shrunk_rate  repo baseline: softmax of log((wins+0.5)/(finals+1))
  repo_logit   repo's 7-feature conditional logit, refit each year (penalty 1e-6)
  repo_fe      repo's firm-effects logit, refit each year (4 raw covariates, penalty 4)
  M0           ridge conditional logit on log1p(prior_wins) only
  M1           ridge conditional logit on log1p wins / finals / grade wins
               + recency-decayed wins (half-life tuned)
  M2           M1 + partially pooled firm effects (ridge on firm effects)

Hyperparameters of M0-M2 are chosen for each test year by an inner
walk-forward over the 4 preceding years, using only data before the test year.

Usage: python scripts/build_walk_forward.py [model_frame.csv] [output_dir]
"""
from __future__ import annotations

import argparse
import itertools
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize

SEED = 20261020
OUTER_START = 2014          # first test year (inner tuning needs 2010-2013)
INNER_YEARS = 4
LAMBDAS = [0.1, 0.3, 1.0, 3.0, 10.0, 30.0, 100.0]
HALF_LIVES = [2.0, 5.0, 10.0]
FIRM_LAMBDAS = [1.0, 3.0, 10.0, 30.0]
BOOT_DRAWS = 2000


# ---------------------------------------------------------------- data prep
def load(path: str) -> pd.DataFrame:
    f = pd.read_csv(path)
    f["selection_date"] = pd.to_datetime(f["selection_date"])
    f = f.sort_values(["selection_date", "selection_id", "published_rank"]).reset_index(drop=True)
    return f


def add_decayed_wins(f: pd.DataFrame, half_lives) -> pd.DataFrame:
    """Sum of 0.5**(age/half_life) over the firm's rank-1 results on strictly earlier dates."""
    wins = f.loc[f["winner"] == 1, ["firm_id", "selection_date"]]
    by_firm = {k: g["selection_date"].to_numpy() for k, g in wins.groupby("firm_id")}
    for h in half_lives:
        out = np.zeros(len(f))
        for i, (firm, when) in enumerate(zip(f["firm_id"], f["selection_date"])):
            dates = by_firm.get(firm)
            if dates is None:
                continue
            earlier = dates[dates < np.datetime64(when)]
            if len(earlier):
                age = (np.datetime64(when) - earlier).astype("timedelta64[D]").astype(float) / 365.25
                out[i] = np.sum(0.5 ** (age / h))
        f[f"decay_wins_h{h:g}"] = out
    return f


def repo_design(f: pd.DataFrame) -> np.ndarray:
    wins = f["prior_wins"].to_numpy(float)
    return np.column_stack([
        wins,
        f["prior_grade_wins"].to_numpy(float),
        f["prior_finals"].to_numpy(float),
        f["newcomer"].to_numpy(float),
        wins * (f["n_finalists"].to_numpy(float) - 3.0),
        wins * ((f["selection_year"].to_numpy(float) - 2016.0) / 10.0),
        wins * f["school_category"].eq("high").to_numpy(float),
    ])


def m0_design(f, h=None):
    return np.column_stack([np.log1p(f["prior_wins"].to_numpy(float))])


def m1_design(f, h):
    return np.column_stack([
        np.log1p(f["prior_wins"].to_numpy(float)),
        np.log1p(f["prior_finals"].to_numpy(float)),
        np.log1p(f["prior_grade_wins"].to_numpy(float)),
        f[f"decay_wins_h{h:g}"].to_numpy(float),
    ])


# ---------------------------------------------------------- choice model fit
class Groups:
    """Row bookkeeping for contiguous choice sets."""

    def __init__(self, f: pd.DataFrame):
        if f.empty:
            raise ValueError("Choice sets must not be empty")
        sid = f["selection_id"].to_numpy()
        change = np.r_[True, sid[1:] != sid[:-1]]
        self.starts = np.flatnonzero(change)
        self.gid = np.cumsum(change) - 1
        self.y = f["winner"].to_numpy(float)
        self.n = len(self.starts)
        if self.n != f["selection_id"].nunique():
            raise ValueError("Rows for each selection must be contiguous")
        if not np.isin(self.y, [0, 1]).all() or not np.all(np.add.reduceat(self.y, self.starts) == 1):
            raise ValueError("Each selection must have exactly one winner")

    def lse(self, u):
        m = np.maximum.reduceat(u, self.starts)
        e = np.exp(u - m[self.gid])
        s = np.add.reduceat(e, self.starts)
        return m, e, s

    def probs(self, u):
        m, e, s = self.lse(u)
        return e / s[self.gid]


def fit(X, firm_idx, n_firms, g: Groups, lam, lam_f=None, maxiter=500):
    k = X.shape[1]
    use_fe = lam_f is not None

    def obj(theta):
        beta = theta[:k]
        u = X @ beta
        if use_fe:
            alpha = theta[k:]
            u = u + alpha[firm_idx]
        m, e, s = g.lse(u)
        loss = float(np.sum(m + np.log(s)) - np.dot(g.y, u)) + 0.5 * lam * float(beta @ beta)
        gu = e / s[g.gid] - g.y
        grad = [X.T @ gu + lam * beta]
        if use_fe:
            loss += 0.5 * lam_f * float(alpha @ alpha)
            grad.append(np.bincount(firm_idx, weights=gu, minlength=n_firms) + lam_f * alpha)
        return loss, np.concatenate(grad)

    theta0 = np.zeros(k + (n_firms if use_fe else 0))
    res = minimize(obj, theta0, jac=True, method="L-BFGS-B", options={"maxiter": maxiter})
    if not res.success:
        print(f"  warning: optimizer did not converge ({res.message})", file=sys.stderr)
    beta = res.x[:k]
    alpha = res.x[k:] if use_fe else None
    return beta, alpha


def winner_loss(f_test, X_test, beta, alpha, firm_idx_test):
    g = Groups(f_test)
    u = X_test @ beta
    if alpha is not None:
        u = u + np.where(firm_idx_test >= 0, alpha[np.clip(firm_idx_test, 0, None)], 0.0)
    p = g.probs(u)
    pw = np.clip(p[g.y == 1], 1e-12, 1.0)
    return -np.log(pw), p


def run_model(f, train_mask, test_mask, design, h, lam, lam_f, standardize=True):
    tr, te = f.loc[train_mask], f.loc[test_mask]
    Xtr, Xte = design(tr, h), design(te, h)
    if standardize:
        mu, sd = Xtr.mean(0), Xtr.std(0)
        sd[sd == 0] = 1.0
        Xtr, Xte = (Xtr - mu) / sd, (Xte - mu) / sd
    firms = {fid: i for i, fid in enumerate(tr["firm_id"].unique())}
    idx_tr = tr["firm_id"].map(firms).to_numpy(int)
    idx_te = te["firm_id"].map(firms).fillna(-1).to_numpy(int)   # unseen firm -> effect 0
    beta, alpha = fit(Xtr, idx_tr, len(firms), Groups(tr), lam, lam_f)
    return winner_loss(te, Xte, beta, alpha, idx_te)


# ------------------------------------------------------------- tuning + eval
def tune(f, year, design, grid):
    years = sorted(y for y in f["selection_year"].unique() if y < year)[-INNER_YEARS:]
    best, best_loss = None, np.inf
    for params in grid:
        total = 0.0
        for y in years:
            loss, _ = run_model(f, f["selection_year"] < y, f["selection_year"] == y, design, *params)
            total += loss.sum()
        if total < best_loss:
            best, best_loss = params, total
    return best


def evaluate(f):
    years = sorted(y for y in f["selection_year"].unique() if y >= OUTER_START)
    grids = {
        "M0": [(None, lam, None) for lam in LAMBDAS],
        "M1": [(h, lam, None) for h, lam in itertools.product(HALF_LIVES, LAMBDAS)],
        "M2": [(h, lam, lf) for h, lam, lf in itertools.product(HALF_LIVES, LAMBDAS, FIRM_LAMBDAS)],
    }
    designs = {"M0": m0_design, "M1": m1_design, "M2": m1_design}
    rows, chosen = [], []
    for year in years:
        train, test = f["selection_year"] < year, f["selection_year"] == year
        te = f.loc[test]
        g = Groups(te)
        sids = te["selection_id"].to_numpy()[g.starts]
        out = {"selection_id": sids, "year": year,
               "n_finalists": te.groupby("selection_id", sort=False).size().to_numpy()}

        # equal
        out["equal"] = -np.log(1.0 / out["n_finalists"])
        # shrunk rate (no fitting)
        score = np.log((te["prior_wins"].to_numpy(float) + 0.5) / (te["prior_finals"].to_numpy(float) + 1.0))
        out["shrunk_rate"] = -np.log(np.clip(g.probs(score)[g.y == 1], 1e-12, 1))
        # repo specs refit with data before the test year
        out["repo_logit"], _ = run_model(f, train, test, lambda d, h: repo_design(d), None, 1e-6, None,
                                         standardize=False)
        out["repo_fe"], _ = run_model(f, train, test, lambda d, h: repo_design(d)[:, :4], None, 0.0, 4.0,
                                      standardize=False)
        # tuned models
        for name in ("M0", "M1", "M2"):
            params = tune(f, year, designs[name], grids[name])
            out[name], _ = run_model(f, train, test, designs[name], *params)
            chosen.append({"year": year, "model": name, "half_life": params[0],
                           "lambda": params[1], "firm_lambda": params[2]})
        rows.append(pd.DataFrame(out))
        print(f"{year}: {len(sids)} rankings scored", file=sys.stderr)
    return pd.concat(rows, ignore_index=True), pd.DataFrame(chosen)


def summarize(per_comp: pd.DataFrame, models, start):
    d = per_comp.loc[per_comp["year"] >= start]
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, len(d), size=(BOOT_DRAWS, len(d)))
    out = []
    for m in models:
        row = {"window": f"{start}-{int(d['year'].max())}", "model": m, "rankings": len(d),
               "log_loss": d[m].mean()}
        for base in ("equal", "shrunk_rate"):
            diff = (d[base] - d[m]).to_numpy()          # positive = model better than base
            boots = diff[idx].mean(1)
            row[f"gain_vs_{base}"] = diff.mean()
            row[f"gain_vs_{base}_lo"] = np.quantile(boots, 0.025)
            row[f"gain_vs_{base}_hi"] = np.quantile(boots, 0.975)
        out.append(row)
    return pd.DataFrame(out)


def main():
    root = Path(__file__).resolve().parents[3]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frame", nargs="?", type=Path, default=root / "data/processed/model_frame.csv")
    parser.add_argument("output", nargs="?", type=Path, default=root / "data/processed/walk_forward")
    args = parser.parse_args()
    path, out_dir = args.frame, args.output
    out_dir.mkdir(parents=True, exist_ok=True)
    f = add_decayed_wins(load(path), HALF_LIVES)
    per_comp, chosen = evaluate(f)
    models = ["equal", "shrunk_rate", "repo_logit", "repo_fe", "M0", "M1", "M2"]
    summary = pd.concat([summarize(per_comp, models, OUTER_START), summarize(per_comp, models, 2019)])
    per_comp.to_csv(out_dir / "walk_forward_losses.csv", index=False)
    chosen.to_csv(out_dir / "chosen_hyperparameters.csv", index=False)
    summary.to_csv(out_dir / "summary.csv", index=False)
    metadata = {
        "input_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "rows": len(f), "rankings": f["selection_id"].nunique(),
        "seed": SEED, "bootstrap_draws": BOOT_DRAWS,
        "outer_start": OUTER_START, "inner_years": INNER_YEARS,
        "lambdas": LAMBDAS, "half_lives": HALF_LIVES, "firm_lambdas": FIRM_LAMBDAS,
    }
    (out_dir / "run_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    pd.set_option("display.width", 200)
    print(summary.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
