import pandas as pd

from src.cohort_survival import kaplan_meier
from src.ml_models import FEATURES
from src.revenue_decomposition import decompose_revenue
from src.scenario_analysis import simulate_revenue_scenario


def test_revenue_decomposition_reconciles_known_example():
    sample = pd.DataFrame({
        "lead_id": ["a", "b", "c"],
        "enrollment_date": ["2024-01-01", "2025-01-02", "2025-01-03"],
        "net_revenue": [100.0, 80.0, 80.0],
    })
    result = decompose_revenue(sample, persist=False)
    residual = result.loc[result.effect == "reconciliation_residual", "value"].iloc[0]
    assert abs(residual) <= .01


def test_kaplan_meier_handles_censoring_and_is_monotonic():
    accounts = pd.DataFrame({
        "customer_id": ["a", "b"], "contract_start_date": pd.to_datetime(["2025-01-01", "2025-01-01"])
    })
    churns = pd.DataFrame({"customer_id": ["a"], "churn_date": pd.to_datetime(["2025-03-01"])})
    result = kaplan_meier(accounts, churns, persist=False)
    assert result.survival_probability.between(0, 1).all()
    assert result.groupby("cohort").survival_probability.apply(lambda x: x.is_monotonic_decreasing).all()
    assert result.censored.sum() == 1


def test_scenario_is_reproducible_bounded_and_saturating():
    first = simulate_revenue_scenario(1_000_000, 2, 50)
    second = simulate_revenue_scenario(1_000_000, 2, 50)
    assert first == second
    assert first["p10"] < first["estimated_delta"] < first["p90"]
    delta_50 = simulate_revenue_scenario(1_000_000, 0, 50)["estimated_delta"]
    delta_100 = simulate_revenue_scenario(1_000_000, 0, 100)["estimated_delta"]
    assert delta_100 < delta_50 * 2


def test_ml_features_exclude_outcome_conditioned_usage():
    assert not any(name.endswith("_30d") for name in FEATURES)
