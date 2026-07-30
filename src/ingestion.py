"""Framework local de ingestão idempotente com contrato, watermark e auditoria."""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
AUDIT = ROOT / "data" / "audit"


@dataclass(frozen=True)
class DataContract:
    source_system: str
    primary_key: str
    updated_at_column: str
    required_columns: tuple[str, ...]
    schema_version: str = "1.0"


def payload_hash(record: dict, excluded: Iterable[str] = ()) -> str:
    clean = {key: record[key] for key in sorted(record) if key not in set(excluded)}
    payload = json.dumps(clean, default=str, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def validate_contract(frame: pd.DataFrame, contract: DataContract) -> None:
    missing = set(contract.required_columns) - set(frame.columns)
    if missing:
        raise ValueError(f"Schema drift incompatível em {contract.source_system}: {sorted(missing)}")
    if frame[contract.primary_key].isna().any():
        raise ValueError(f"Chave nula em {contract.source_system}")
    if frame[contract.primary_key].duplicated().any():
        raise ValueError(f"Chave duplicada no lote de {contract.source_system}")


def ingest_batch(frame: pd.DataFrame, contract: DataContract, batch_id: str,
                 ingestion_timestamp: str = "2026-06-30T23:59:59Z") -> dict:
    validate_contract(frame, contract)
    RAW.mkdir(parents=True, exist_ok=True)
    AUDIT.mkdir(parents=True, exist_ok=True)
    target = RAW / f"{contract.source_system}.csv"
    incoming = frame.copy()
    incoming[contract.primary_key] = incoming[contract.primary_key].astype(str)
    incoming["source_system"] = contract.source_system
    incoming["source_record_id"] = incoming[contract.primary_key].astype(str)
    incoming["ingested_at"] = ingestion_timestamp
    incoming["batch_id"] = batch_id
    incoming["schema_version"] = contract.schema_version
    incoming["payload_hash"] = [
        payload_hash(record, {"ingested_at", "batch_id", "payload_hash"})
        for record in incoming.to_dict("records")
    ]
    previous = pd.read_csv(target) if target.exists() else pd.DataFrame(columns=incoming.columns)
    if not previous.empty:
        previous[contract.primary_key] = previous[contract.primary_key].astype(str)
    read_count = len(incoming)
    combined = pd.concat([previous, incoming], ignore_index=True)
    combined[contract.updated_at_column] = pd.to_datetime(combined[contract.updated_at_column], errors="coerce")
    combined = combined.sort_values(
        [contract.primary_key, contract.updated_at_column, "ingested_at"]
    ).drop_duplicates(contract.primary_key, keep="last")
    combined[contract.updated_at_column] = combined[contract.updated_at_column].astype(str)
    combined.to_csv(target, index=False, encoding="utf-8")
    rejected = read_count - incoming[contract.primary_key].nunique()
    try:
        target_label = str(target.relative_to(ROOT))
    except ValueError:
        target_label = str(target)
    audit_item = {
        "batch_id": batch_id,
        "source": contract.source_system,
        "schema_version": contract.schema_version,
        "records_read": read_count,
        "records_written": len(combined),
        "records_rejected": rejected,
        "watermark": str(incoming[contract.updated_at_column].max()),
        "status": "success",
        "target": target_label,
    }
    audit_path = AUDIT / "ingestion_runs.jsonl"
    existing_lines = audit_path.read_text(encoding="utf-8").splitlines() if audit_path.exists() else []
    existing_items = [json.loads(line) for line in existing_lines if line.strip()]
    existing_items = [item for item in existing_items if item.get("batch_id") != batch_id or item.get("source") != contract.source_system]
    existing_items.append(audit_item)
    audit_path.write_text("\n".join(json.dumps(item, ensure_ascii=False) for item in existing_items) + "\n", encoding="utf-8")
    return audit_item


CONTRACTS = {
    "crm_leads": DataContract("crm_leads", "lead_id", "created_at", ("lead_id", "created_at", "channel")),
    "checkout_orders": DataContract("checkout_orders", "enrollment_id", "enrollment_date",
                                    ("enrollment_id", "lead_id", "enrollment_date", "net_revenue")),
    "product_students": DataContract("product_students", "student_id", "enrollment_date",
                                     ("student_id", "lead_id", "enrollment_date")),
    "support_tickets": DataContract("support_tickets", "ticket_id", "opened_at",
                                    ("ticket_id", "customer_id", "opened_at", "category")),
}


def run_ingestion() -> list[dict]:
    processed = ROOT / "data" / "processed"
    sources = {
        "crm_leads": pd.read_csv(processed / "leads.csv"),
        "checkout_orders": pd.read_csv(processed / "enrollments.csv"),
        "product_students": pd.read_csv(processed / "students.csv"),
        "support_tickets": pd.read_csv(processed / "support_events.csv"),
    }
    return [
        ingest_batch(frame, CONTRACTS[name], f"batch_20260630_{name}")
        for name, frame in sources.items()
    ]


if __name__ == "__main__":
    result = run_ingestion()
    print(f"Ingestão concluída: {len(result)} fontes")
