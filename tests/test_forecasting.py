import pandas as pd
import pytest

from src.forecasting import backtest_monthly_revenue, generate_forecast, wape


def test_wape_known_example():
    assert wape(pd.Series([100, 200]), pd.Series([90, 220])) == pytest.approx(0.1)


def test_backtest_contains_required_baselines():
    result = backtest_monthly_revenue(pd.Series(range(1, 25)))
    assert set(result.model) == {"last_value", "moving_average_3", "seasonal_naive_12", "seasonal_scaled"}
    assert result.groupby("model").size().eq(12).all()


def test_generated_forecast_has_intervals_and_selected_baseline():
    forecast, metrics = generate_forecast(3)
    assert len(forecast) == 3
    assert (forecast.lower_80 <= forecast.forecast).all()
    assert (forecast.forecast <= forecast.upper_80).all()
    assert metrics.selected.sum() == 1
