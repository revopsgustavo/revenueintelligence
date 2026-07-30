from pathlib import Path

import pandas as pd
import pytest

from src.ingestion import DataContract, ingest_batch, payload_hash


def test_payload_hash_is_order_independent():
    assert payload_hash({"a": 1, "b": 2}) == payload_hash({"b": 2, "a": 1})


def test_contract_rejects_schema_drift(tmp_path, monkeypatch):
    import src.ingestion as module
    monkeypatch.setattr(module, "RAW", tmp_path / "raw")
    monkeypatch.setattr(module, "AUDIT", tmp_path / "audit")
    contract = DataContract("test", "id", "updated_at", ("id", "updated_at", "value"))
    with pytest.raises(ValueError, match="Schema drift"):
        ingest_batch(pd.DataFrame([{"id": "1", "updated_at": "2026-01-01"}]), contract, "batch_1")


def test_ingestion_is_idempotent_and_accepts_late_update(tmp_path, monkeypatch):
    import src.ingestion as module
    monkeypatch.setattr(module, "RAW", tmp_path / "raw")
    monkeypatch.setattr(module, "AUDIT", tmp_path / "audit")
    contract = DataContract("test", "id", "updated_at", ("id", "updated_at", "value"))
    first = pd.DataFrame([{"id": "1", "updated_at": "2026-01-01", "value": 10}])
    ingest_batch(first, contract, "batch_1")
    ingest_batch(first, contract, "batch_1")
    assert len(pd.read_csv(tmp_path / "raw" / "test.csv")) == 1
    late = pd.DataFrame([{"id": "1", "updated_at": "2026-01-02", "value": 20}])
    ingest_batch(late, contract, "batch_2")
    result = pd.read_csv(tmp_path / "raw" / "test.csv")
    assert len(result) == 1
    assert result.iloc[0].value == 20
