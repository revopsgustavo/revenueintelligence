"""Cenários locais com saturação e incerteza explícitas."""
from __future__ import annotations

import numpy as np


def simulate_revenue_scenario(net_revenue: float, churn_reduction_pp: float,
                              media_change_pct: float, simulations: int = 5000) -> dict:
    rng = np.random.default_rng(42)
    media_change = media_change_pct / 100
    # Retorno marginal decresce com expansão; cortes preservam a assimetria de risco.
    saturation = np.sign(media_change) * np.log1p(abs(media_change) * 2.5) / 2.5
    churn_rate = rng.triangular(.30, .45, .60, simulations)
    media_elasticity = rng.triangular(.10, .18, .28, simulations)
    execution = rng.normal(1.0, .08, simulations)
    churn_delta = net_revenue * churn_reduction_pp / 100 * churn_rate
    media_delta = net_revenue * saturation * media_elasticity
    total = (churn_delta + media_delta) * execution
    return {
        "base_net_revenue": round(net_revenue, 2),
        "estimated_delta": round(float(np.median(total)), 2),
        "p10": round(float(np.quantile(total, .10)), 2),
        "p90": round(float(np.quantile(total, .90)), 2),
        "simulations": simulations,
        "seed": 42,
        "assumptions": [
            "Conversão da redução de churn varia triangularmente entre 30% e 60%.",
            "Elasticidade de mídia varia entre 0,10 e 0,28, com saturação logarítmica.",
            "Execução possui incerteza normal de 8%.",
        ],
        "warning": "Cenário probabilístico sintético, não previsão causal nem compromisso financeiro.",
    }
