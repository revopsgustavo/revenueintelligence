from pathlib import Path

import pandas as pd


def test_production_identity_artifact_has_full_population():
    root = Path(__file__).resolve().parents[1]
    metrics = pd.read_csv(root / "data" / "processed" / "identity_metrics.csv").iloc[0]
    assert metrics.source_records > 100000
    assert metrics.truth_people > 90000
