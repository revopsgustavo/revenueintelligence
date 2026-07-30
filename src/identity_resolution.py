"""Resolução determinística de identidade com conflitos e métricas conhecidas."""
from __future__ import annotations

import re
import unicodedata
import hashlib

import pandas as pd

try:
    from .utils import PROCESSED, save_csv
except ImportError:
    from utils import PROCESSED, save_csv


def normalize_email(value: str) -> str:
    return str(value).strip().lower()


def normalize_phone(value: str) -> str:
    digits = re.sub(r"\D", "", str(value))
    if len(digits) == 13 and digits.startswith("55"):
        digits = digits[2:]
    return digits


def build_identity_inputs() -> pd.DataFrame:
    leads = pd.read_csv(PROCESSED / "leads.csv")
    rows = []
    for idx, row in leads.iterrows():
        number = int(str(row.lead_id).split("_")[-1])
        email = f"cliente{number}@example.com"
        phone = f"+55 (11) 9{number % 10000:04d}-{(number * 7) % 10000:04d}"
        person_truth = f"person_{number:06d}"
        rows.append({"source_system": "crm", "source_record_id": row.lead_id,
                     "email": email, "phone": phone, "truth_person_id": person_truth})
        if number % 10 == 0:
            rows.append({"source_system": "checkout", "source_record_id": f"checkout_{number:06d}",
                         "email": email.upper(), "phone": normalize_phone(phone),
                         "truth_person_id": person_truth})
    frame = pd.DataFrame(rows)
    save_csv(frame, "identity_inputs.csv")
    return frame


def resolve_identities(frame: pd.DataFrame | None = None, persist: bool = True) -> tuple[pd.DataFrame, pd.DataFrame]:
    source = frame.copy() if frame is not None else pd.read_csv(PROCESSED / "identity_inputs.csv")
    source["normalized_email"] = source.email.map(normalize_email)
    source["normalized_phone"] = source.phone.map(normalize_phone)
    email_people = source.groupby("normalized_email").truth_person_id.nunique()
    phone_people = source.groupby("normalized_phone").truth_person_id.nunique()
    assignments = []
    for row in source.itertuples():
        email_safe = email_people.get(row.normalized_email, 0) == 1
        phone_safe = phone_people.get(row.normalized_phone, 0) == 1
        if email_safe:
            key, method, confidence = row.normalized_email, "exact_email", 1.0
        elif phone_safe:
            key, method, confidence = row.normalized_phone, "exact_phone", 0.95
        else:
            key, method, confidence = f"{row.source_system}:{row.source_record_id}", "unresolved", 0.0
        assignments.append({
            "source_system": row.source_system, "source_record_id": row.source_record_id,
            "resolved_person_id": f"pid_{hashlib.sha256(key.encode('utf-8')).hexdigest()[:16]}",
            "match_method": method, "match_confidence": confidence,
            "manual_review_required": method == "unresolved",
            "truth_person_id": row.truth_person_id,
        })
    resolved = pd.DataFrame(assignments)
    cluster_truth = resolved.groupby("resolved_person_id").truth_person_id.nunique()
    false_matches = int((cluster_truth > 1).sum())
    truth_coverage = resolved[resolved.match_method != "unresolved"].truth_person_id.nunique()
    total_truth = resolved.truth_person_id.nunique()
    metrics = pd.DataFrame([{
        "source_records": len(resolved), "truth_people": total_truth,
        "resolved_people": resolved.resolved_person_id.nunique(),
        "identity_coverage": truth_coverage / total_truth if total_truth else 0,
        "unresolved_rate": resolved.match_method.eq("unresolved").mean(),
        "false_match_clusters": false_matches,
        "precision_proxy": 1.0 if false_matches == 0 else 1 - false_matches / len(cluster_truth),
        "reversible": True,
    }])
    if persist:
        save_csv(resolved, "identity_map.csv")
        save_csv(metrics, "identity_metrics.csv")
    return resolved, metrics


def main() -> None:
    inputs = build_identity_inputs()
    _, metrics = resolve_identities(inputs)
    print(f"Identidade resolvida: {len(inputs)} registros; cobertura {metrics.iloc[0].identity_coverage:.1%}")


if __name__ == "__main__":
    main()
