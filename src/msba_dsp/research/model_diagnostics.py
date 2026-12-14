"""Evaluate the frozen M2 + location choices without retuning the model."""
from __future__ import annotations

from contextlib import redirect_stderr
import hashlib
import io
import json
from pathlib import Path
import platform

import numpy as np
import pandas as pd
import scipy

from msba_dsp.models import walk_forward as wf
from msba_dsp.evaluation.metrics import wilson_interval
from msba_dsp.research.budget_location import m2_design

PROBABILITIES = {
    "equal": "p_equal",
    "shrunk_rate": "p_shrunk_rate",
    "M0": "p_M0",
    "M2": "p_M2",
    "M2_location": "p_model",
}
FAVORITE_BINS = (0., .4, .5, .6, .7, .8, 1.)
CANDIDATE_BINS = (0., .2, .4, .6, .8, 1.)


def replay_fit(train, test, design, feature_params, ridge, firm_ridge):
    Xtr, Xte = design(train, feature_params), design(test, feature_params)
    mu, sd = Xtr.mean(0), Xtr.std(0)
    sd[sd == 0] = 1.
    Xtr, Xte = (Xtr - mu) / sd, (Xte - mu) / sd
    firms = {firm: i for i, firm in enumerate(train.firm_id.unique())}
    codes = train.firm_id.map(firms).to_numpy(int)
    test_codes = test.firm_id.map(firms).fillna(-1).to_numpy(int)
    messages = io.StringIO()
    with redirect_stderr(messages):
        beta, alpha = wf.fit(Xtr, codes, len(firms), wf.Groups(train), ridge, firm_ridge)
    if messages.getvalue():
        raise RuntimeError(f"Frozen replay optimizer warning: {messages.getvalue()}")
    losses, p = wf.winner_loss(test, Xte, beta, alpha, test_codes)
    train_loss, _ = wf.winner_loss(train, Xtr, beta, alpha, codes)
    return losses, p, train_loss.mean(), test_codes < 0, beta


def replay(frame, original_choices, location_choices):
    outputs, training, coefficients = [], [], []
    choices = location_choices.loc[location_choices.model.eq("M2_location")].set_index("year")
    for year, choice in choices.iterrows():
        tr, te = frame.loc[frame.selection_year.lt(year)], frame.loc[frame.selection_year.eq(year)]
        te = te.copy()
        group = wf.Groups(te)
        te["p_equal"] = 1 / te.n_finalists
        score = np.log((te.prior_wins.to_numpy(float) + .5) / (te.prior_finals.to_numpy(float) + 1))
        te["p_shrunk_rate"] = group.probs(score)
        for model in ("M0", "M2", "M2_location"):
            if model == "M2_location":
                design, params, ridge, firm_ridge = m2_design, (choice.half_life, None, choice.tau), choice.ridge, choice.firm_ridge
            else:
                selected = original_choices.loc[original_choices.year.eq(year) & original_choices.model.eq(model)].iloc[0]
                design = wf.m0_design if model == "M0" else wf.m1_design
                params, ridge = selected.half_life, selected["lambda"]
                firm_ridge = None if model == "M0" else selected.firm_lambda
            losses, p, train_loss, unseen, beta = replay_fit(tr, te, design, params, ridge, firm_ridge)
            te[PROBABILITIES[model]] = p
            training.append(dict(year=int(year), model=model, train_rankings=tr.selection_id.nunique(),
                                 train_firms=tr.firm_id.nunique(), train_loss=train_loss,
                                 train_equal_loss=tr.groupby("selection_id").n_finalists.first().map(np.log).mean(),
                                 test_rankings=len(losses), test_loss=losses.mean()))
            if model == "M2_location":
                te["unseen_at_year_fit"] = unseen
                for feature, weight in zip(["log_wins", "log_finals", "log_grade_wins", "decayed_wins", "nearby_wins"], beta):
                    coefficients.append(dict(year=int(year), feature=feature, standardized_weight=weight))
        outputs.append(te)
    return pd.concat(outputs, ignore_index=True), pd.DataFrame(training), pd.DataFrame(coefficients)


def ranking_metrics(predictions, column):
    rows = []
    for sid, group in predictions.groupby("selection_id", sort=False):
        p = group[column].to_numpy(float)
        y = group.winner.to_numpy(int)
        if not np.isfinite(p).all() or (p < 0).any() or not np.isclose(p.sum(), 1., atol=1e-10, rtol=0):
            raise ValueError("Invalid within-list probabilities")
        if y.sum() != 1:
            raise ValueError("Exactly one winner required")
        leaders = np.isclose(p, p.max(), rtol=1e-10, atol=1e-12)
        credit = float(y[leaders].sum() / leaders.sum())
        winner = group.loc[group.winner.eq(1)].iloc[0]
        favorite_names = " | ".join(sorted(group.loc[leaders, "firm_raw"].astype(str)))
        rows.append(dict(selection_id=sid, year=int(group.selection_year.iloc[0]), n_finalists=len(group),
                         log_loss=float(-np.log(np.clip(p[y == 1][0], 1e-12, 1))),
                         brier=float(np.sum((p - y) ** 2)), accuracy=credit,
                         confidence=float(p.max()), unique_favorite=bool(leaders.sum() == 1),
                         winner_probability=float(p[y == 1][0]), favorite=favorite_names,
                         winner=winner.firm_raw, project=group.project_label.iloc[0],
                         school_category=group.school_category.iloc[0],
                         any_unseen_at_fit=bool(group.unseen_at_year_fit.any()),
                         contains_no_prior_win_firm=bool(group.prior_wins.eq(0).any()),
                         contains_archive_newcomer=bool(group.prior_finals.eq(0).any())))
    return pd.DataFrame(rows)


def paired_mean_interval(delta):
    delta = np.asarray(delta, dtype=float)
    idx = np.random.default_rng(wf.SEED).integers(0, len(delta), size=(wf.BOOT_DRAWS, len(delta)))
    lo, hi = np.quantile(delta[idx].mean(1), [.025, .975])
    return float(delta.mean()), float(lo), float(hi)


def summaries(metrics):
    rows = []
    base = metrics["equal"].set_index("selection_id")
    for start in (2014, 2019):
        for model, table in metrics.items():
            d = table.loc[table.year.ge(start)].set_index("selection_id")
            equal = base.loc[d.index]
            gain, lo, hi = paired_mean_interval(equal.log_loss.to_numpy() - d.log_loss.to_numpy())
            accuracy_gain, alo, ahi = paired_mean_interval(d.accuracy.to_numpy() - equal.accuracy.to_numpy())
            _, accuracy_lo, accuracy_hi = paired_mean_interval(d.accuracy)
            record = dict(window=f"{start}-{int(d.year.max())}", model=model, rankings=len(d),
                          log_loss=d.log_loss.mean(), brier=d.brier.mean(),
                          brier_skill_vs_equal=1 - d.brier.mean() / equal.brier.mean(),
                          accuracy=d.accuracy.mean(), accuracy_lo=accuracy_lo, accuracy_hi=accuracy_hi,
                          mean_favorite_confidence=d.confidence.mean(),
                          favorite_calibration_gap=d.accuracy.mean() - d.confidence.mean(),
                          unique_favorites=int(d.unique_favorite.sum()),
                          loss_gain_vs_equal=gain, loss_gain_lo=lo, loss_gain_hi=hi,
                          accuracy_gain_vs_equal=accuracy_gain, accuracy_gain_lo=alo, accuracy_gain_hi=ahi)
            for comparator in ("shrunk_rate", "M0", "M2"):
                other = metrics[comparator].set_index("selection_id").loc[d.index]
                g, l, h = paired_mean_interval(other.log_loss.to_numpy() - d.log_loss.to_numpy())
                record.update({f"gain_vs_{comparator}": g, f"gain_vs_{comparator}_lo": l, f"gain_vs_{comparator}_hi": h})
            rows.append(record)
    return pd.DataFrame(rows)


def calibration_rows(data, probability, outcome, edges, start, view):
    codes, sids = pd.factorize(data.selection_id, sort=False)
    probability = np.asarray(probability, dtype=float)
    outcome = np.asarray(outcome, dtype=float)
    bins = np.clip(np.searchsorted(edges, probability, side="right") - 1, 0, len(edges) - 2)
    rng = np.random.default_rng(wf.SEED)
    draws = rng.integers(0, len(sids), size=(wf.BOOT_DRAWS, len(sids)))
    rows = []
    for j in range(len(edges) - 1):
        mask = bins == j
        if not mask.any():
            continue
        counts = np.bincount(codes[mask], minlength=len(sids))
        successes = np.bincount(codes[mask], weights=outcome[mask], minlength=len(sids))
        expected = np.bincount(codes[mask], weights=probability[mask], minlength=len(sids))
        sampled_count = counts[draws].sum(1)
        valid = sampled_count > 0
        sampled_rate = successes[draws].sum(1)[valid] / sampled_count[valid]
        sampled_gap = (successes[draws].sum(1)[valid] - expected[draws].sum(1)[valid]) / sampled_count[valid]
        rate_lo, rate_hi = np.quantile(sampled_rate, [.025, .975])
        gap_lo, gap_hi = np.quantile(sampled_gap, [.025, .975])
        interval_method = "ranking-cluster percentile bootstrap"
        # A tiny all-success bin cannot justify a [1, 1] calibration interval.
        if view == "favorites" and np.isin(outcome[mask], [0, 1]).all():
            rate_lo, rate_hi = wilson_interval(int(outcome[mask].sum()), int(mask.sum()))
            gap_lo = rate_lo - probability[mask].mean()
            gap_hi = rate_hi - probability[mask].mean()
            interval_method = "Wilson rate interval; gap subtracts fixed mean forecast"
        elif np.ptp(outcome[mask]) == 0:
            rate_lo = rate_hi = gap_lo = gap_hi = float("nan")
            interval_method = "not estimated: boundary-only outcomes"
        rows.append(dict(start=start, view=view, bin_lo=edges[j], bin_hi=edges[j + 1],
                         observations=int(mask.sum()), rankings=int((counts > 0).sum()),
                         mean_probability=probability[mask].mean(), observed_rate=outcome[mask].mean(),
                         gap=outcome[mask].mean() - probability[mask].mean(),
                         rate_lo=rate_lo, rate_hi=rate_hi, gap_lo=gap_lo, gap_hi=gap_hi,
                         interval_method=interval_method,
                         empty_bootstrap_draws=int((~valid).sum())))
    return pd.DataFrame(rows)


def calibration(predictions, metrics):
    pieces = []
    for start in (2014, 2019):
        p = predictions.loc[predictions.selection_year.ge(start)]
        m = metrics.loc[metrics.year.ge(start)]
        pieces.append(calibration_rows(p, p.p_model, p.winner, CANDIDATE_BINS, start, "all_finalists"))
        pieces.append(calibration_rows(m, m.confidence, m.accuracy, FAVORITE_BINS, start, "favorites"))
    return pd.concat(pieces, ignore_index=True)


def stability(metrics):
    primary = metrics["M2_location"]
    equal = metrics["equal"].set_index("selection_id")
    rate = metrics["shrunk_rate"].set_index("selection_id")
    rows = []
    for start in (2014, 2019):
        pool = primary.loc[primary.year.ge(start)]
        for dimension in ("year", "n_finalists", "school_category", "any_unseen_at_fit",
                          "contains_no_prior_win_firm", "contains_archive_newcomer"):
            for value, d in pool.groupby(dimension, dropna=False, sort=True):
                e, r = equal.loc[d.selection_id], rate.loc[d.selection_id]
                gain, lo, hi = paired_mean_interval(e.log_loss.to_numpy() - d.log_loss.to_numpy())
                rows.append(dict(start=start, dimension=dimension, value=str(value), rankings=len(d),
                                 model_loss=d.log_loss.mean(), equal_loss=e.log_loss.mean(),
                                 shrunk_rate_loss=r.log_loss.mean(), gain_vs_equal=gain,
                                 gain_lo=lo, gain_hi=hi, gain_vs_shrunk_rate=r.log_loss.mean() - d.log_loss.mean(),
                                 accuracy=d.accuracy.mean(), equal_accuracy=e.accuracy.mean(),
                                 favorite_confidence=d.confidence.mean(), small_group=len(d) < 10))
    return pd.DataFrame(rows)



def alias_history_audit(frame, predictions, resolutions):
    """Expose missing earlier histories under existing unambiguous spelling pairs.

    This is diagnostic only: no IDs, features or predictions are modified.
    """
    parent = {firm: firm for firm in frame.firm_id.unique()}

    def root(firm):
        while parent.get(firm, firm) != firm:
            firm = parent[firm]
        return firm

    pairs = resolutions.loc[resolutions.in_spelling_pool.eq(1) & resolutions.status.eq("resolved")]
    for pair in pairs.itertuples():
        parent.setdefault(pair.firm_a_id, pair.firm_a_id)
        parent.setdefault(pair.firm_b_id, pair.firm_b_id)
        parent[root(pair.firm_b_id)] = root(pair.firm_a_id)
    clusters = {}
    for firm in parent:
        clusters.setdefault(root(firm), set()).add(firm)
    rows = []
    for row in predictions.itertuples():
        siblings = clusters.get(root(row.firm_id), {row.firm_id}) - {row.firm_id}
        if not siblings:
            continue
        prior = frame.loc[frame.firm_id.isin(siblings) & frame.selection_date.lt(row.selection_date)]
        if prior.empty:
            continue
        rows.append(dict(selection_id=row.selection_id, year=int(row.selection_year),
                         firm_id=row.firm_id, firm_raw=row.firm_raw, winner=row.winner,
                         p_model=row.p_model, stored_prior_wins=row.prior_wins,
                         stored_prior_finals=row.prior_finals,
                         additional_earlier_model_appearances=len(prior),
                         additional_earlier_model_wins=int(prior.winner.sum()),
                         sibling_ids=" | ".join(sorted(siblings)),
                         source="existing near_duplicate_resolution.csv; spelling pool only"))
    return pd.DataFrame(rows)


def build(root: Path):
    inputs = [
        "data/processed/model_frame.csv", "data/processed/budget_location/feature_audit.csv",
        "data/processed/walk_forward/chosen_hyperparameters.csv",
        "data/processed/walk_forward/walk_forward_losses.csv",
        "data/processed/m2_budget_location/chosen_hyperparameters.csv",
        "data/processed/m2_budget_location/walk_forward_losses.csv",
        "data/processed/near_duplicate_resolution.csv",
    ]
    metadata = json.loads((root / "data/processed/m2_budget_location/run_metadata.json").read_text())
    if hashlib.sha256((root / inputs[0]).read_bytes()).hexdigest() != metadata["inputs"][inputs[0]]:
        raise ValueError("Model frame differs from frozen experiment")
    f = wf.load(root / inputs[0])
    audit = pd.read_csv(root / inputs[1], usecols=["selection_id", "firm_id", "nearby_10", "nearby_25", "nearby_50"])
    f = f.merge(audit, on=["selection_id", "firm_id"], how="left", validate="one_to_one")
    if f[["nearby_10", "nearby_25", "nearby_50"]].isna().any().any():
        raise ValueError("Missing frozen location history")
    f = wf.add_decayed_wins(f, wf.HALF_LIVES)
    predictions, training, coefficients = replay(f, pd.read_csv(root / inputs[2]), pd.read_csv(root / inputs[4]))
    metrics = {model: ranking_metrics(predictions, column) for model, column in PROBABILITIES.items()}
    expected = pd.read_csv(root / inputs[3]).merge(
        pd.read_csv(root / inputs[5])[["selection_id", "M2_location"]], on="selection_id", validate="one_to_one")
    for model in PROBABILITIES:
        actual = metrics[model][["selection_id", "log_loss"]].merge(
            expected[["selection_id", model]], on="selection_id", validate="one_to_one")
        if len(actual) != len(expected) or not np.allclose(actual.log_loss, actual[model], rtol=0, atol=1e-10):
            raise ValueError(f"Frozen predictions do not reproduce {model}")
    aliases = alias_history_audit(f, predictions, pd.read_csv(root / inputs[6]))
    summary = summaries(metrics)
    reliability = calibration(predictions, metrics["M2_location"])
    groups = stability(metrics)
    per_ranking = metrics["M2_location"].copy()
    for model in ("equal", "shrunk_rate", "M0", "M2"):
        other = metrics[model].set_index("selection_id")
        per_ranking[f"{model}_loss"] = per_ranking.selection_id.map(other.log_loss)
        per_ranking[f"gain_vs_{model}"] = per_ranking[f"{model}_loss"] - per_ranking.log_loss
    errors = per_ranking.loc[per_ranking.accuracy.lt(1)].sort_values("log_loss", ascending=False)
    out = root / "data/processed/model_diagnostics"
    out.mkdir(exist_ok=True)
    keep = ["selection_id", "selection_year", "selection_date", "firm_id", "firm_raw", "winner", "published_rank",
            "project_label", "district", "school_name", "school_category", "n_finalists",
            "prior_wins", "prior_finals", "prior_grade_wins", "newcomer", "unseen_at_year_fit",
            *PROBABILITIES.values()]
    for name, table in [
        ("predictions", predictions[keep]), ("summary", summary), ("calibration", reliability),
        ("stability", groups), ("per_ranking", per_ranking), ("largest_errors", errors),
        ("training_comparison", training), ("coefficients_by_year", coefficients),
        ("alias_history_audit", aliases),
    ]:
        table.to_csv(out / f"{name}.csv", index=False)
    run = dict(date="2026-12-14", model="frozen M2 + location", retuned=False,
               all_stored_losses_reproduced_per_ranking=True, seed=wf.SEED, bootstrap_draws=wf.BOOT_DRAWS,
               favorite_bins=FAVORITE_BINS, candidate_bins=CANDIDATE_BINS,
               accuracy_tie_rule="uniform random choice among tied leaders; fractional expected credit",
               brier="sum of squared errors within each ranking, then mean across rankings",
               calibration_resampling="candidate ranking-cluster bootstrap; unique-favorite Wilson rates; boundary candidate intervals suppressed",
               inputs={p: hashlib.sha256((root / p).read_bytes()).hexdigest() for p in inputs},
               python=platform.python_version(), numpy=np.__version__, pandas=pd.__version__, scipy=scipy.__version__)
    (out / "run_metadata.json").write_text(json.dumps(run, indent=2) + "\n")
    print(summary.round(4).to_string(index=False))
    print("\nFavorite calibration:")
    print(reliability.loc[reliability.view.eq("favorites")].round(4).to_string(index=False))
    return summary
