"""Retenção por coorte com censura e estimador Kaplan-Meier local."""
from __future__ import annotations

import pandas as pd

try:
    from .utils import PROCESSED, save_csv
except ImportError:
    from utils import PROCESSED, save_csv

REFERENCE_DATE = pd.Timestamp("2026-06-30")


def kaplan_meier(accounts: pd.DataFrame | None = None, churns: pd.DataFrame | None = None,
                 persist: bool = True) -> pd.DataFrame:
    accounts = accounts if accounts is not None else pd.read_csv(
        PROCESSED / "customer_accounts.csv", parse_dates=["contract_start_date"])
    churns = churns if churns is not None else pd.read_csv(
        PROCESSED / "churn_events.csv", parse_dates=["churn_date"])
    frame = accounts[["customer_id", "contract_start_date"]].merge(
        churns[["customer_id", "churn_date"]], on="customer_id", how="left")
    frame["event"] = frame.churn_date.notna().astype(int)
    end = frame.churn_date.fillna(REFERENCE_DATE).clip(upper=REFERENCE_DATE)
    frame["duration_months"] = ((end - frame.contract_start_date).dt.days / 30.4375).clip(lower=0).astype(int)
    frame["cohort"] = frame.contract_start_date.dt.to_period("Q").astype(str)
    rows = []
    for cohort, group in frame.groupby("cohort"):
        survival = 1.0
        for month in range(0, int(group.duration_months.max()) + 1):
            at_risk = int((group.duration_months >= month).sum())
            events = int(((group.duration_months == month) & (group.event == 1)).sum())
            censored = int(((group.duration_months == month) & (group.event == 0)).sum())
            if at_risk:
                survival *= 1 - events / at_risk
            rows.append({"cohort": cohort, "month": month, "at_risk": at_risk, "events": events,
                         "censored": censored, "survival_probability": round(survival, 6)})
    result = pd.DataFrame(rows)
    if persist:
        save_csv(result, "cohort_survival.csv")
    return result


if __name__ == "__main__":
    output = kaplan_meier()
    print(f"Sobrevivência por coorte concluída: {len(output)} pontos.")
