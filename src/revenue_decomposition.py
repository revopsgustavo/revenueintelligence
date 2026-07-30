"""Decomposição simétrica de receita que reconcilia exatamente a variação."""
from __future__ import annotations

import pandas as pd

try:
    from .utils import PROCESSED, save_csv
except ImportError:
    from utils import PROCESSED, save_csv


def decompose_revenue(enrollments: pd.DataFrame | None = None, persist: bool = True) -> pd.DataFrame:
    frame = enrollments if enrollments is not None else pd.read_csv(
        PROCESSED / "enrollments.csv", parse_dates=["enrollment_date"])
    frame = frame.copy()
    frame["enrollment_date"] = pd.to_datetime(frame["enrollment_date"])
    start = frame.enrollment_date.min().normalize()
    boundary = start + pd.Timedelta(days=365)
    end = boundary + pd.Timedelta(days=365)
    frame = frame[(frame.enrollment_date >= start) & (frame.enrollment_date < end)].copy()
    frame["period"] = frame.enrollment_date.lt(boundary).map({True: "primeiros_365_dias", False: "ultimos_365_dias"})
    periods = ["primeiros_365_dias", "ultimos_365_dias"]
    summary = frame.groupby("period").agg(
        customers=("lead_id", "nunique"), revenue=("net_revenue", "sum")).reindex(periods)
    summary["ticket"] = summary.revenue / summary.customers
    n0, n1 = summary.customers.iloc[0], summary.customers.iloc[1]
    p0, p1 = summary.ticket.iloc[0], summary.ticket.iloc[1]
    volume = (n1 - n0) * (p0 + p1) / 2
    ticket = (p1 - p0) * (n0 + n1) / 2
    observed = summary.revenue.iloc[1] - summary.revenue.iloc[0]
    rows = [
        {"effect": "volume_clientes", "value": volume},
        {"effect": "ticket_medio", "value": ticket},
        {"effect": "variation_observed", "value": observed},
        {"effect": "reconciliation_residual", "value": observed - volume - ticket},
    ]
    result = pd.DataFrame(rows)
    result["value"] = result.value.round(2)
    result["period_from"] = str(start.date())
    result["period_to"] = str(end.date())
    result["method"] = "shapley_two_factor"
    if persist:
        save_csv(result, "revenue_decomposition.csv")
    return result


if __name__ == "__main__":
    output = decompose_revenue()
    print(f"Decomposição concluída: resíduo R$ {output.loc[output.effect == 'reconciliation_residual', 'value'].iloc[0]:.2f}")
