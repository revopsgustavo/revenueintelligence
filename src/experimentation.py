"""Experimentos sintéticos executados com SRM, efeito, IC e decisão econômica."""
from __future__ import annotations

import math

import pandas as pd

try:
    from .utils import save_csv
except ImportError:
    from utils import save_csv


def _normal_cdf(value: float) -> float:
    return 0.5 * (1 + math.erf(value / math.sqrt(2)))


def analyze_binary_experiment(control_n: int, control_success: int, treatment_n: int,
                              treatment_success: int, minimum_economic_effect: float) -> dict:
    if min(control_n, treatment_n) <= 0:
        raise ValueError("Amostras devem ser positivas")
    p_control = control_success / control_n
    p_treatment = treatment_success / treatment_n
    effect = p_treatment - p_control
    pooled = (control_success + treatment_success) / (control_n + treatment_n)
    standard_error_null = math.sqrt(pooled * (1 - pooled) * (1 / control_n + 1 / treatment_n))
    z_score = effect / standard_error_null if standard_error_null else 0
    p_value = 2 * (1 - _normal_cdf(abs(z_score)))
    standard_error_effect = math.sqrt(
        p_control * (1 - p_control) / control_n + p_treatment * (1 - p_treatment) / treatment_n
    )
    ci_low, ci_high = effect - 1.96 * standard_error_effect, effect + 1.96 * standard_error_effect
    total = control_n + treatment_n
    expected = total / 2
    srm_chi2 = ((control_n - expected) ** 2 + (treatment_n - expected) ** 2) / expected
    srm_p_value = 1 - _normal_cdf(math.sqrt(srm_chi2))
    statistically_significant = p_value < 0.05
    economically_relevant = effect >= minimum_economic_effect
    if srm_p_value < 0.01:
        decision = "inválido por SRM"
    elif statistically_significant and economically_relevant:
        decision = "adotar com monitoramento"
    elif statistically_significant:
        decision = "não adotar: efeito economicamente irrelevante"
    else:
        decision = "inconclusivo"
    return {
        "control_rate": p_control, "treatment_rate": p_treatment, "absolute_effect": effect,
        "relative_effect": effect / p_control if p_control else 0, "ci_95_low": ci_low,
        "ci_95_high": ci_high, "p_value": p_value, "srm_p_value": srm_p_value,
        "statistically_significant": statistically_significant,
        "economically_relevant": economically_relevant, "decision": decision,
    }


def generate_experiment_results() -> pd.DataFrame:
    definitions = [
        ("exp_positive", "Nudge de onboarding D0-D7", 5000, 2500, 5000, 2850, 0.04, 420.0),
        ("exp_inconclusive", "Régua de win-back", 900, 90, 900, 102, 0.03, 680.0),
        ("exp_irrelevant", "Cor do CTA no checkout", 200000, 40000, 200000, 41000, 0.01, 55.0),
    ]
    rows = []
    for exp_id, name, cn, cs, tn, ts, med, value in definitions:
        analysis = analyze_binary_experiment(cn, cs, tn, ts, med)
        rows.append({
            "experiment_id": exp_id, "experiment_name": name, "unit": "customer",
            "control_n": cn, "control_success": cs, "treatment_n": tn, "treatment_success": ts,
            "minimum_economic_effect": med, "value_per_incremental_success": value,
            "estimated_financial_impact": round((ts / tn - cs / cn) * tn * value, 2),
            "primary_metric": "conversion_rate", "guardrail_metric": "opt_out_or_refund_rate",
            "randomization": "hash determinístico do customer_id", "stopping_rule": "amostra fixa pré-registrada",
            **analysis,
        })
    frame = pd.DataFrame(rows)
    save_csv(frame, "experiment_results.csv")
    return frame


if __name__ == "__main__":
    result = generate_experiment_results()
    print(f"Experimentos analisados: {len(result)}")
