"""Outcome-aware error diagnostics after the contribution-study decision gate."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from msba_dsp.models import walk_forward as wf
from msba_dsp.research.budget_location import m2_design
from msba_dsp.research.contribution_audit import FEATURES
from msba_dsp.research.model_diagnostics import replay_fit

CLOSE_MARGIN = .10
HIGH_CONFIDENCE = .60


def top_credit(group, column):
    p = group[column].to_numpy(float)
    top = np.isclose(p, p.max(), rtol=1e-10, atol=1e-12)
    return float(group.winner.to_numpy()[top].sum() / top.sum())


def cases(predictions):
    records = []
    for sid, g in predictions.groupby("selection_id", sort=False):
        ordered = g.sort_values(["pooled_retuned", "firm_id"], ascending=[False, True])
        favorite, runner = ordered.iloc[0], ordered.iloc[1]
        winner = g.loc[g.winner.eq(1)].iloc[0]
        probability = g.pooled_retuned.to_numpy(float)
        credit = top_credit(g, "pooled_retuned")
        simple, no_firm = top_credit(g, "simple"), top_credit(g, "no_firm_effects")
        margin = float(favorite.pooled_retuned - runner.pooled_retuned)
        tied_with_winner = np.isclose(probability, winner.pooled_retuned, rtol=1e-10, atol=1e-12)
        greater = int(((probability > winner.pooled_retuned) & ~tied_with_winner).sum())
        winner_rank = 1 + greater
        top_two_credit = float(np.clip((2 - greater) / tied_with_winner.sum(), 0, 1))
        records.append(dict(
            selection_id=sid, year=int(g.selection_year.iloc[0]), project=g.project_label.iloc[0],
            school_category=g.school_category.iloc[0], n_finalists=len(g),
            source_url=g.source_url.iloc[0] if "source_url" in g else "",
            favorite=favorite.firm_raw, favorite_original_id=favorite.original_firm_id,
            winner=winner.firm_raw, winner_original_id=winner.original_firm_id,
            runner_up=runner.firm_raw, confidence=favorite.pooled_retuned,
            winner_probability=winner.pooled_retuned, runner_probability=runner.pooled_retuned,
            top_two_margin=margin, close_top_two=margin <= CLOSE_MARGIN,
            high_confidence=favorite.pooled_retuned >= HIGH_CONFIDENCE,
            favorite_credit=credit, error=1 - credit,
            wrong=credit < 1, winner_probability_rank=winner_rank,
            top_two_credit=top_two_credit, chance_top_two=min(2, len(g)) / len(g),
            log_loss=-np.log(max(winner.pooled_retuned, 1e-12)),
            equal_loss=np.log(len(g)),
            simple_credit=simple, no_firm_credit=no_firm,
            all_three_wrong=credit < 1 and simple < 1 and no_firm < 1,
            repaired_by_simple=credit < 1 and simple == 1,
            repaired_by_no_firm=credit < 1 and no_firm == 1,
            any_unseen_at_fit=bool(g.unseen_at_year_fit.any()),
            winner_unseen_at_fit=bool(winner.unseen_at_year_fit),
            winner_prior_wins=winner.prior_wins, favorite_prior_wins=favorite.prior_wins,
            winner_prior_finals=winner.prior_finals, favorite_prior_finals=favorite.prior_finals,
        ))
    return pd.DataFrame(records)


def score_contrasts(frame, predictions, choices, case_table):
    records, largest_replay_error = [], 0.
    for year, choice in choices.loc[choices.model.eq("pooled_retuned")].set_index("year").iterrows():
        train = frame.loc[frame.selection_year.lt(year)]
        test = frame.loc[frame.selection_year.eq(year)]
        params = (choice.half_life, None, choice.tau)
        _, replay, _, _, beta = replay_fit(train, test, m2_design, params, choice.ridge, choice.firm_ridge)
        check = test[["selection_id", "original_firm_id"]].assign(replay=replay).merge(
            predictions[["selection_id", "original_firm_id", "pooled_retuned"]],
            on=["selection_id", "original_firm_id"], validate="one_to_one")
        error = float(np.max(np.abs(check.replay - check.pooled_retuned)))
        largest_replay_error = max(largest_replay_error, error)
        if error > 1e-7:
            raise ValueError("Corrected full-model replay differs beyond numeric tolerance")
        sd = m2_design(train, params).std(0)
        sd[sd == 0] = 1.
        year_cases = case_table.loc[case_table.year.eq(year) & case_table.wrong]
        for row in year_cases.itertuples():
            group = test.loc[test.selection_id.eq(row.selection_id)].set_index("original_firm_id", drop=False)
            favored = group.loc[row.favorite_original_id]
            actual = group.loc[row.winner_original_id]
            delta = (m2_design(favored.to_frame().T, params)[0] - m2_design(actual.to_frame().T, params)[0]) / sd
            contributions = beta * delta
            total = float(np.log(row.confidence / row.winner_probability))
            firm_difference = total - contributions.sum()
            values = dict(zip(FEATURES, contributions))
            values["firm_effect_difference"] = float(firm_difference)
            largest = max(values, key=values.get)
            records.append(dict(selection_id=row.selection_id, year=int(year), total_log_odds=total,
                                **values, largest_favorite_advantage=largest))
    return pd.DataFrame(records), largest_replay_error


def grouped_summary(case_table):
    rows = []
    for start in (2014, 2019):
        data = case_table.loc[case_table.year.ge(start)]
        for dimension in ("all", "close_top_two", "high_confidence", "any_unseen_at_fit",
                          "n_finalists", "school_category"):
            groups = [("all", data)] if dimension == "all" else data.groupby(dimension, sort=True, dropna=False)
            for value, g in groups:
                rows.append(dict(start=start, dimension=dimension, value=str(value),
                                 rankings=len(g), errors=float(g.error.sum()), accuracy=g.favorite_credit.mean(),
                                 mean_confidence=g.confidence.mean(), expected_errors=float((1 - g.confidence).sum()),
                                 log_loss=g.log_loss.mean(), equal_loss=g.equal_loss.mean(),
                                 small_group=len(g) < 10))
    return pd.DataFrame(rows)


def build(root: Path):
    files = ["data/processed/contribution_audit/decision_gate.json",
             "data/processed/contribution_audit/predictions.csv",
             "data/processed/alias_sensitivity/rebuilt_model_frame.csv",
             "data/processed/alias_sensitivity/chosen_hyperparameters.csv"]
    gate = json.loads((root / files[0]).read_text())
    if not gate["proceed_to_error_analysis"]:
        raise ValueError("Contribution gate requires discussion; error analysis was not authorized for this branch")
    predictions = pd.read_csv(root / files[1])
    frame = wf.load(root / files[2])
    choices = pd.read_csv(root / files[3])
    source = frame[["selection_id", "source_url"]].drop_duplicates()
    predictions = predictions.merge(source, on="selection_id", validate="many_to_one", how="left")
    case_table = cases(predictions)
    contrasts, error = score_contrasts(frame, predictions, choices, case_table)
    errors = case_table.loc[case_table.wrong].merge(contrasts, on=["selection_id", "year"], validate="one_to_one")
    errors = errors.sort_values(["log_loss", "selection_id"], ascending=[False, True])
    summary = grouped_summary(case_table)
    out = root / "data/processed/error_audit"
    out.mkdir(exist_ok=True)
    for name, table in (("cases", case_table), ("errors", errors), ("cohort_summary", summary)):
        table.to_csv(out / f"{name}.csv", index=False)
    meta = dict(date="2026-12-14", close_margin=CLOSE_MARGIN, high_confidence=HIGH_CONFIDENCE,
                gate_passed=True, largest_probability_replay_error=error, replay_tolerance=1e-7,
                contrast_definition="standardized feature contribution to log odds of favorite versus actual winner; firm difference is residual",
                inputs={p: hashlib.sha256((root / p).read_bytes()).hexdigest() for p in files},
                post_outcome_descriptive=True, additional_model_tuning=False)
    (out / "run_metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(summary.round(4).to_string(index=False))
    return case_table, errors, summary
