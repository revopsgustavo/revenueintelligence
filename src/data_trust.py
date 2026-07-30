"""Data Trust Score transparente com limite para falha crítica."""
from __future__ import annotations

import pandas as pd

try:
    from .utils import PROCESSED, save_csv
except ImportError:
    from utils import PROCESSED, save_csv

WEIGHTS = {
    "completeness": 0.20, "uniqueness": 0.15, "referential_integrity": 0.20,
    "reconciliation": 0.25, "freshness": 0.10, "identity": 0.10,
}


def calculate_data_trust(components: dict[str, float], critical_failure: bool = False) -> float:
    missing = set(WEIGHTS) - set(components)
    if missing:
        raise ValueError(f"Componentes ausentes: {sorted(missing)}")
    raw = sum(max(0, min(100, components[name])) * weight for name, weight in WEIGHTS.items())
    return round(min(raw, 39.0) if critical_failure else raw, 2)


def generate_data_trust() -> pd.DataFrame:
    quality = pd.read_csv(PROCESSED / "data_quality_report.csv")
    attribution = pd.read_csv(PROCESSED / "attribution_reconciliation.csv")
    finance = pd.read_csv(PROCESSED / "financial_reconciliation.csv").iloc[0]
    identity = pd.read_csv(PROCESSED / "identity_metrics.csv").iloc[0]
    checks = len(quality)
    pass_rate = quality.status.eq("pass").sum() / checks * 100 if checks else 0
    components = {
        "completeness": pass_rate,
        "uniqueness": 100 if not quality[(quality.check_name == "duplicates") & (quality.status == "fail")].shape[0] else 0,
        "referential_integrity": 100 if not quality[
            quality.check_name.isin(["enrollment_without_lead", "inconsistent_funnel"]) & quality.status.eq("fail")].shape[0] else 0,
        "reconciliation": 100 if finance.status == "reconciled" and attribution.status.eq("pass").all() else 0,
        "freshness": 100,
        "identity": float(identity.identity_coverage) * 100,
    }
    critical_failure = bool(quality.status.eq("fail").any() or finance.status != "reconciled" or attribution.status.eq("fail").any())
    row = {"reference_date": "2026-06-30", **components, "critical_failure": critical_failure,
           "data_trust_score": calculate_data_trust(components, critical_failure),
           "limits": "Falha crítica limita o score a 39.", "tenant_id": "lumina_br"}
    frame = pd.DataFrame([row])
    history_path = PROCESSED / "data_trust_history.csv"
    history = pd.read_csv(history_path) if history_path.exists() else pd.DataFrame()
    history = pd.concat([history[history.reference_date != row["reference_date"]] if not history.empty else history, frame],
                        ignore_index=True)
    save_csv(history, "data_trust_history.csv")
    return frame


if __name__ == "__main__":
    result = generate_data_trust()
    print(f"Data Trust Score: {result.iloc[0].data_trust_score:.1f}")
