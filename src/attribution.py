"""Modelos de atribuição descritivos com reconciliação integral de receita."""
from __future__ import annotations

import math

import pandas as pd

try:
    from .utils import PROCESSED, save_csv
except ImportError:
    from utils import PROCESSED, save_csv

MODELS = ("first_touch", "last_touch", "last_non_direct", "linear", "position_based", "time_decay")


def build_touchpoints() -> pd.DataFrame:
    leads = pd.read_csv(PROCESSED / "leads.csv", parse_dates=["created_at"])
    ledger = pd.read_csv(PROCESSED / "financial_ledger.csv", parse_dates=["recognition_date"])
    enrollments = pd.read_csv(PROCESSED / "enrollments.csv")
    converted = enrollments[["enrollment_id", "lead_id"]].merge(
        ledger[["order_id", "recognition_date", "recognized_net_revenue"]],
        left_on="enrollment_id", right_on="order_id", validate="one_to_one",
    ).merge(leads[["lead_id", "created_at", "channel"]], on="lead_id", validate="many_to_one")
    rows = []
    for idx, row in converted.iterrows():
        conversion = pd.Timestamp(row.recognition_date)
        first_channel = "Organic Search" if idx % 3 == 0 else "Referral" if idx % 5 == 0 else row.channel
        journey = [(first_channel, pd.Timestamp(row.created_at) - pd.Timedelta(days=7))]
        if idx % 2 == 0:
            journey.append(("Direct", conversion - pd.Timedelta(days=3)))
        if idx % 4 == 0:
            journey.append(("Remarketing", conversion - pd.Timedelta(days=1)))
        journey.append((row.channel, conversion - pd.Timedelta(hours=2)))
        for position, (channel, timestamp) in enumerate(sorted(set(journey), key=lambda item: item[1]), start=1):
            if timestamp <= conversion and timestamp >= conversion - pd.Timedelta(days=90):
                rows.append({
                    "touchpoint_id": f"tp_{idx + 1:06d}_{position}", "order_id": row.order_id,
                    "lead_id": row.lead_id, "touchpoint_timestamp": timestamp,
                    "conversion_timestamp": conversion, "channel": channel,
                    "position": position, "tenant_id": "lumina_br",
                })
    frame = pd.DataFrame(rows)
    save_csv(frame, "marketing_touchpoints.csv")
    return frame


def _weights(group: pd.DataFrame, model: str) -> list[float]:
    count = len(group)
    if model == "first_touch":
        return [1.0] + [0.0] * (count - 1)
    if model == "last_touch":
        return [0.0] * (count - 1) + [1.0]
    if model == "last_non_direct":
        eligible = [idx for idx, channel in enumerate(group.channel) if channel != "Direct"]
        target = eligible[-1] if eligible else count - 1
        return [1.0 if idx == target else 0.0 for idx in range(count)]
    if model == "linear":
        return [1 / count] * count
    if model == "position_based":
        if count == 1:
            return [1.0]
        if count == 2:
            return [0.5, 0.5]
        return [0.4] + [0.2 / (count - 2)] * (count - 2) + [0.4]
    raw = [math.exp(-0.35 * days) for days in (group.conversion_timestamp - group.touchpoint_timestamp).dt.days]
    total = sum(raw)
    return [value / total for value in raw]


def calculate_attribution(touchpoints: pd.DataFrame | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    touches = touchpoints.copy() if touchpoints is not None else pd.read_csv(
        PROCESSED / "marketing_touchpoints.csv", parse_dates=["touchpoint_timestamp", "conversion_timestamp"])
    if not pd.api.types.is_datetime64_any_dtype(touches.touchpoint_timestamp):
        touches["touchpoint_timestamp"] = pd.to_datetime(touches.touchpoint_timestamp)
        touches["conversion_timestamp"] = pd.to_datetime(touches.conversion_timestamp)
    ledger = pd.read_csv(PROCESSED / "financial_ledger.csv")[["order_id", "recognized_net_revenue"]]
    touches = touches.merge(ledger, on="order_id", validate="many_to_one")
    rows = []
    for order_id, group in touches.sort_values("touchpoint_timestamp").groupby("order_id"):
        revenue = float(group.recognized_net_revenue.iloc[0])
        for model in MODELS:
            weights = _weights(group, model)
            credits = [round(revenue * weight, 2) for weight in weights]
            credits[-1] = round(credits[-1] + revenue - sum(credits), 2)
            for (_, touch), weight, credit in zip(group.iterrows(), weights, credits):
                rows.append({"model": model, "order_id": order_id, "touchpoint_id": touch.touchpoint_id,
                             "channel": touch.channel, "weight": weight, "attributed_revenue": credit,
                             "tenant_id": touch.tenant_id})
    attribution = pd.DataFrame(rows)
    eligible_revenue = float(ledger[ledger.order_id.isin(touches.order_id.unique())].recognized_net_revenue.sum())
    checks = []
    for model in MODELS:
        attributed = float(attribution[attribution.model == model].attributed_revenue.sum())
        checks.append({"model": model, "eligible_revenue": round(eligible_revenue, 2),
                       "attributed_revenue": round(attributed, 2),
                       "difference": round(attributed - eligible_revenue, 2),
                       "status": "pass" if abs(attributed - eligible_revenue) <= 0.05 else "fail"})
    reconciliation = pd.DataFrame(checks)
    save_csv(attribution, "revenue_attribution.csv")
    save_csv(reconciliation, "attribution_reconciliation.csv")
    return attribution, reconciliation


def main() -> None:
    touches = build_touchpoints()
    _, checks = calculate_attribution(touches)
    print(f"Atribuição gerada: {len(touches)} touchpoints; {checks.status.eq('pass').sum()}/{len(checks)} modelos reconciliados")


if __name__ == "__main__":
    main()
