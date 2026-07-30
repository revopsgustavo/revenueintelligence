from pathlib import Path

import pandas as pd
import pytest

from src.tenant_security import filter_tenant, require_tenant


def test_two_tenant_fixture_cannot_leak():
    fixture = pd.DataFrame([
        {"tenant_id": "lumina_br", "value": 100},
        {"tenant_id": "competitor_br", "value": 999},
    ])
    result = filter_tenant(fixture, "lumina_br")
    assert result.value.tolist() == [100]
    with pytest.raises(PermissionError):
        filter_tenant(fixture, "competitor_br")


def test_missing_tenant_column_fails_closed():
    with pytest.raises(ValueError):
        filter_tenant(pd.DataFrame([{"value": 100}]), "lumina_br")


def test_rls_migration_contains_tenant_policies():
    root = Path(__file__).resolve().parents[1]
    sql = (root / "dbt" / "migrations" / "001_row_level_security.sql").read_text(encoding="utf-8").lower()
    assert "enable row level security" in sql
    assert "current_setting('app.tenant_id'" in sql
