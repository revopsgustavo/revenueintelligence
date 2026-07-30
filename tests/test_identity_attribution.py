import pandas as pd
import pytest

from src.attribution import MODELS, _weights, calculate_attribution
from src.identity_resolution import normalize_email, normalize_phone, resolve_identities


def test_identity_normalization_and_conflict_handling():
    assert normalize_email(" User@Example.COM ") == "user@example.com"
    assert normalize_phone("+55 (11) 99999-8888") == "11999998888"
    frame = pd.DataFrame([
        {"source_system": "a", "source_record_id": "1", "email": "same@example.com", "phone": "111",
         "truth_person_id": "p1"},
        {"source_system": "b", "source_record_id": "2", "email": "SAME@example.com", "phone": "222",
         "truth_person_id": "p2"},
    ])
    resolved, metrics = resolve_identities(frame, persist=False)
    assert resolved.match_method.eq("exact_phone").all()
    assert metrics.iloc[0].false_match_clusters == 0


def test_attribution_weights_sum_to_one():
    group = pd.DataFrame({
        "channel": ["Organic", "Direct", "Remarketing"],
        "touchpoint_timestamp": pd.to_datetime(["2026-01-01", "2026-01-05", "2026-01-08"]),
        "conversion_timestamp": pd.to_datetime(["2026-01-10"] * 3),
    })
    for model in MODELS:
        assert sum(_weights(group, model)) == pytest.approx(1)


def test_attribution_reconciles_all_models():
    _, reconciliation = calculate_attribution()
    assert set(reconciliation.model) == set(MODELS)
    assert reconciliation.status.eq("pass").all()
    assert reconciliation.difference.abs().max() <= 0.05
