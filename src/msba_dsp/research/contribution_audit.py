"""Retuned ablations on corrected identities, with a predeclared error-analysis gate."""
from __future__ import annotations

import hashlib
import itertools
import json
from pathlib import Path

import numpy as np
import pandas as pd

from msba_dsp.models import walk_forward as wf
from msba_dsp.research.budget_location import TAUS, m2_design
from msba_dsp.research.model_diagnostics import ranking_metrics, paired_mean_interval, replay_fit

FEATURES = ("log_wins", "log_finals", "log_grade_wins", "decayed_wins", "nearby_wins")
VARIANTS = ("simple", "no_firm_effects", *("without_" + f for f in FEATURES))


def design(frame, params):
    h, tau, variant = params
    X = m2_design(frame, (h, None, tau))
    if variant == "simple":
        return X[:, [0, 4]]
    if variant.startswith("without_"):
        return X[:, [j for j, name in enumerate(FEATURES) if name != variant[8:]]]
    return X


def grid_for(variant):
    hs = (5.,) if variant in ("simple", "without_decayed_wins") else wf.HALF_LIVES
    taus = (25.,) if variant == "without_nearby_wins" else TAUS
    firms = (None,) if variant in ("simple", "no_firm_effects") else wf.FIRM_LAMBDAS
    return list(itertools.product(hs, taus, wf.LAMBDAS, firms))


def evaluate(frame):
    cache, rows, chosen = {}, [], []
    for year in sorted(y for y in frame.selection_year.unique() if y >= wf.OUTER_START):
        inner = sorted(y for y in frame.selection_year.unique() if y < year)[-wf.INNER_YEARS:]
        tr, te = frame.loc[frame.selection_year.lt(year)], frame.loc[frame.selection_year.eq(year)].copy()
        for variant in VARIANTS:
            grid = grid_for(variant)
            totals = []
            for h, tau, ridge, firm_ridge in grid:
                total = 0.
                for fold in inner:
                    key = (variant, fold, h, tau, ridge, firm_ridge)
                    if key not in cache:
                        loss, _ = wf.run_model(frame, frame.selection_year.lt(fold), frame.selection_year.eq(fold),
                                               design, (h, tau, variant), ridge, firm_ridge)
                        cache[key] = loss.sum()
                    total += cache[key]
                totals.append(total)
            h, tau, ridge, firm_ridge = grid[int(np.argmin(totals))]
            _, p, _, unseen, _ = replay_fit(tr, te, design, (h, tau, variant), ridge, firm_ridge)
            te[variant] = p
            te["unseen_at_year_fit"] = unseen
            chosen.append(dict(year=int(year), variant=variant, half_life=h, tau=tau,
                               ridge=ridge, firm_ridge=firm_ridge))
        rows.append(te)
        print(f"{year}: {te.selection_id.nunique()} rankings scored", flush=True)
    return pd.concat(rows, ignore_index=True), pd.DataFrame(chosen)


def summarize(metrics):
    rows = []
    for start in (2014, 2019):
        base = metrics["full"].loc[metrics["full"].year.ge(start)].set_index("selection_id")
        candidates = [metrics[v].set_index("selection_id").loc[base.index] for v in VARIANTS]
        gains = np.column_stack([base.log_loss.to_numpy() - d.log_loss.to_numpy() for d in candidates])
        idx = np.random.default_rng(wf.SEED).integers(0, len(base), size=(wf.BOOT_DRAWS, len(base)))
        boots = gains[idx].mean(1)
        means = gains.mean(0)
        radius = np.quantile(np.max(np.abs(boots - means), axis=1), .95)
        for j, (name, d) in enumerate([("full", base), *zip(VARIANTS, candidates)]):
            if name == "full":
                gain = lo = hi = slo = shi = 0.
            else:
                k = j - 1
                gain = means[k]
                lo, hi = np.quantile(boots[:, k], [.025, .975])
                slo, shi = gain - radius, gain + radius
            ag, al, ah = paired_mean_interval(d.accuracy.to_numpy() - base.accuracy.to_numpy())
            rows.append(dict(window=f"{start}-{int(base.year.max())}", variant=name, rankings=len(d),
                             log_loss=d.log_loss.mean(), accuracy=d.accuracy.mean(), brier=d.brier.mean(),
                             gain_vs_full=gain, gain_lo=lo, gain_hi=hi, simultaneous_lo=slo, simultaneous_hi=shi,
                             accuracy_gain=ag, accuracy_gain_lo=al, accuracy_gain_hi=ah))
    return pd.DataFrame(rows)


def decision_gate(summary):
    recent = summary.loc[summary.window.eq("2019-2026") & summary.variant.ne("full")]
    longer = summary.loc[summary.window.eq("2014-2026")].set_index("variant")
    clear = [r.variant for r in recent.itertuples()
             if r.simultaneous_lo > 0 and longer.loc[r.variant, "gain_vs_full"] >= 0]
    return dict(proceed_to_error_analysis=not bool(clear), clear_complexity_warnings=clear,
                rule="Stop for discussion only if a simpler variant has positive simultaneous 95% loss-gain lower bound on the recent window and nonnegative gain over the full window; otherwise proceed.")


def build(root: Path):
    inputs = ["data/processed/alias_sensitivity/rebuilt_model_frame.csv",
              "data/processed/alias_sensitivity/predictions.csv",
              "data/processed/alias_sensitivity/run_metadata.json"]
    frame = wf.load(root / inputs[0])
    saved = pd.read_csv(root / inputs[1])
    # Reference is the already evaluated, independently retuned corrected model.
    predictions, choices = evaluate(frame)
    reference = saved[["selection_id", "original_firm_id", "pooled_retuned"]]
    predictions = predictions.merge(reference, on=["selection_id", "original_firm_id"],
                                    validate="one_to_one", how="left")
    if predictions.pooled_retuned.isna().any() or len(predictions) != len(reference):
        raise ValueError("Reference and ablation choice sets do not match")
    metrics = {"full": ranking_metrics(predictions, "pooled_retuned")}
    metrics.update({v: ranking_metrics(predictions, v) for v in VARIANTS})
    summary = summarize(metrics)
    gate = decision_gate(summary)
    out = root / "data/processed/contribution_audit"
    out.mkdir(exist_ok=True)
    columns = ["selection_id", "selection_year", "original_firm_id", "firm_id", "firm_raw", "winner",
               "project_label", "school_category", "n_finalists", "prior_wins", "prior_finals",
               "prior_grade_wins", "unseen_at_year_fit", "pooled_retuned", *VARIANTS]
    predictions[columns].to_csv(out / "predictions.csv", index=False)
    choices.to_csv(out / "chosen_hyperparameters.csv", index=False)
    summary.to_csv(out / "summary.csv", index=False)
    pd.concat([d.assign(variant=name) for name, d in metrics.items()], ignore_index=True).to_csv(out / "per_ranking.csv", index=False)
    (out / "decision_gate.json").write_text(json.dumps(gate, indent=2) + "\n")
    meta = dict(date="2026-12-14", reference="corrected M2 + location, retuned",
                features=FEATURES, variants=VARIANTS, outer_start=wf.OUTER_START, inner_years=wf.INNER_YEARS,
                seed=wf.SEED, bootstrap_draws=wf.BOOT_DRAWS,
                inputs={p: hashlib.sha256((root / p).read_bytes()).hexdigest() for p in inputs},
                decision_rule=gate["rule"])
    (out / "run_metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(summary.round(4).to_string(index=False))
    print(json.dumps(gate))
    return predictions, metrics, summary, gate
