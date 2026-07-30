"""Forecast estatístico simples com baselines e backtest temporal."""
from __future__ import annotations

import numpy as np
import pandas as pd

try:
    from .utils import PROCESSED, save_csv
except ImportError:
    from utils import PROCESSED, save_csv


def wape(actual: pd.Series, predicted: pd.Series) -> float:
    denominator = actual.abs().sum()
    return float((actual - predicted).abs().sum() / denominator) if denominator else 0.0


def backtest_monthly_revenue(series: pd.Series) -> pd.DataFrame:
    values = pd.Series(series, dtype=float).reset_index(drop=True)
    rows = []
    for idx in range(12, len(values)):
        history = values.iloc[:idx]
        actual = values.iloc[idx]
        predictions = {
            "last_value": history.iloc[-1],
            "moving_average_3": history.tail(3).mean(),
            "seasonal_naive_12": history.iloc[-12],
            "seasonal_scaled": history.iloc[-12] * (
                (history.tail(6).mean() / history.iloc[-12:-6].mean())
                if len(history) >= 18 and history.iloc[-12:-6].mean() else 1.0
            ),
        }
        for model, predicted in predictions.items():
            rows.append({"step": idx, "model": model, "actual": actual, "predicted": float(predicted),
                         "error": float(actual - predicted)})
    return pd.DataFrame(rows)


def generate_forecast(horizon: int = 6) -> tuple[pd.DataFrame, pd.DataFrame]:
    enrollments = pd.read_csv(PROCESSED / "enrollments.csv", parse_dates=["enrollment_date"])
    cutoff = pd.Timestamp("2026-06-30")
    frame = enrollments[enrollments.enrollment_date <= cutoff].copy()
    monthly = frame.set_index("enrollment_date").net_revenue.resample("MS").sum()
    backtest = backtest_monthly_revenue(monthly)
    metrics = backtest.groupby("model").apply(
        lambda group: pd.Series({
            "mae": (group.actual - group.predicted).abs().mean(),
            "rmse": np.sqrt(((group.actual - group.predicted) ** 2).mean()),
            "wape": wape(group.actual, group.predicted),
            "bias": (group.predicted - group.actual).mean(),
        }),
        include_groups=False,
    ).reset_index()
    selected = metrics.sort_values(["wape", "mae"]).iloc[0].model
    residuals = backtest[backtest.model == selected].error
    interval_margin = float(residuals.abs().quantile(0.80))
    history = monthly.copy()
    rows = []
    for step in range(1, horizon + 1):
        if selected == "last_value":
            prediction = history.iloc[-1]
        elif selected == "seasonal_naive_12" and len(history) >= 12:
            prediction = history.iloc[-12]
        elif selected == "seasonal_scaled" and len(history) >= 12:
            scale = history.tail(6).mean() / history.iloc[-12:-6].mean() if len(history) >= 18 else 1.0
            prediction = history.iloc[-12] * max(0.7, min(1.3, scale))
        else:
            prediction = history.tail(3).mean()
        forecast_month = history.index[-1] + pd.DateOffset(months=1)
        rows.append({"month": forecast_month.date(), "forecast": round(prediction, 2),
                     "lower_80": round(max(0, prediction - interval_margin), 2),
                     "upper_80": round(prediction + interval_margin, 2),
                     "selected_model": selected, "horizon_step": step,
                     "assumption": "Padrão histórico sem mudança estrutural."})
        history.loc[forecast_month] = prediction
    forecast = pd.DataFrame(rows)
    metrics["selected"] = metrics.model.eq(selected)
    save_csv(backtest, "forecast_backtest.csv")
    save_csv(metrics, "forecast_metrics.csv")
    save_csv(forecast, "revenue_forecast.csv")
    return forecast, metrics


if __name__ == "__main__":
    generated, evaluation = generate_forecast()
    selected_model = evaluation[evaluation.selected].iloc[0].model
    print(f"Forecast gerado: {len(generated)} meses; modelo selecionado: {selected_model}")
