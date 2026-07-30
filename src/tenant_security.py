"""Primitivas de isolamento para serviços e testes multi-tenant."""
from __future__ import annotations

import pandas as pd

ALLOWED_TENANTS = frozenset({"lumina_br"})


def require_tenant(tenant_id: str) -> str:
    if tenant_id not in ALLOWED_TENANTS:
        raise PermissionError("Tenant não autorizado")
    return tenant_id


def filter_tenant(frame: pd.DataFrame, tenant_id: str) -> pd.DataFrame:
    require_tenant(tenant_id)
    if "tenant_id" not in frame.columns:
        raise ValueError("Contrato sem tenant_id; acesso bloqueado por padrão")
    return frame[frame.tenant_id.eq(tenant_id)].copy()
