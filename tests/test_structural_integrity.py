from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"


def test_synthetic_window_and_critical_dates():
    leads = pd.read_csv(DATA / "leads.csv", parse_dates=["created_at"])
    enrollments = pd.read_csv(DATA / "enrollments.csv", parse_dates=["enrollment_date"])
    assert (leads.created_at.max() - leads.created_at.min()).days >= 700
    assert enrollments.enrollment_date.notna().all()


def test_revenue_is_not_duplicated_by_core_joins():
    enrollments = pd.read_csv(DATA / "enrollments.csv")
    students = pd.read_csv(DATA / "students.csv")
    leads = pd.read_csv(DATA / "leads.csv")
    assert enrollments.enrollment_id.is_unique
    assert students.student_id.is_unique
    assert students.lead_id.is_unique
    joined = enrollments.merge(students[["lead_id", "student_id"]], on="lead_id", validate="one_to_one")
    joined = joined.merge(leads[["lead_id", "channel"]], on="lead_id", validate="many_to_one")
    assert joined.net_revenue.sum() == pytest.approx(enrollments.net_revenue.sum())


def test_customer_success_references_and_tenant():
    accounts = pd.read_csv(DATA / "customer_accounts.csv")
    onboarding = pd.read_csv(DATA / "onboarding.csv")
    health = pd.read_csv(DATA / "health_score_history.csv")
    assert set(onboarding.customer_id).issubset(set(accounts.customer_id))
    assert set(health.customer_id).issubset(set(accounts.customer_id))
    assert accounts.tenant_id.eq("lumina_br").all()


def test_health_score_bounds_and_categories():
    health = pd.read_csv(DATA / "health_score_history.csv")
    assert health.overall_health_score.between(0, 100).all()
    assert set(health.health_category) <= {"saudável", "atenção", "risco", "risco crítico"}
