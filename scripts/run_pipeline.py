"""Orquestração local completa, determinística e fail-fast."""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT_PATH = ROOT / "data" / "processed" / "pipeline_audit.json"
STEPS = [
    "src/generate_data.py",
    "src/ingestion.py",
    "src/financial_model.py",
    "src/identity_resolution.py",
    "src/attribution.py",
    "src/lead_scoring.py",
    "src/monthly_closing.py",
    "src/revenue_decomposition.py",
    "src/cohort_survival.py",
    "src/forecasting.py",
    "src/experimentation.py",
    "src/ml_models.py",
    "src/consultant_gap_finder.py",
    "src/action_tracker.py",
    "src/experiment_recommendations.py",
    "src/ai_consultant.py",
    "src/data_quality.py",
    "src/data_trust.py",
    "src/reports.py",
]


def main() -> int:
    executions = []
    pipeline_started = time.perf_counter()
    for position, relative_path in enumerate(STEPS, start=1):
        started = time.perf_counter()
        result = subprocess.run(
            [sys.executable, relative_path],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=180,
            check=False,
        )
        item = {
            "batch_id": "batch_20260630_full",
            "step": position,
            "component": relative_path,
            "duration_seconds": round(time.perf_counter() - started, 3),
            "status": "success" if result.returncode == 0 else "failed",
            "return_code": result.returncode,
            "stdout": result.stdout.strip()[-1000:],
            "stderr": result.stderr.strip()[-1000:],
        }
        executions.append(item)
        print(f"[{item['status']}] {relative_path} ({item['duration_seconds']}s)")
        if result.returncode != 0:
            AUDIT_PATH.parent.mkdir(parents=True, exist_ok=True)
            AUDIT_PATH.write_text(json.dumps(executions, ensure_ascii=False, indent=2), encoding="utf-8")
            return result.returncode
    executions.append({
        "batch_id": "batch_20260630_full",
        "status": "success",
        "total_duration_seconds": round(time.perf_counter() - pipeline_started, 3),
        "steps_completed": len(STEPS),
    })
    AUDIT_PATH.write_text(json.dumps(executions, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
