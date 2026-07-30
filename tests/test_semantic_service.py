from src.semantic_service import (
    acquisition_view, attribution_view, capacity_view, data_quality_view,
    experiments_view, funnel_view, lifecycle_view, unit_economics_view,
)


def test_domain_views_have_explicit_grain_and_nonempty_data():
    for view in [acquisition_view(), attribution_view(), funnel_view(), lifecycle_view(),
                 unit_economics_view(), capacity_view(), experiments_view()]:
        assert view.get("grain")
        assert view.get("rows")


def test_attribution_semantic_view_is_reconciled():
    view = attribution_view()
    assert all(row["status"] == "pass" for row in view["reconciliation"])


def test_data_quality_view_contains_trust_components():
    view = data_quality_view()
    assert view["checks"]
    assert view["trust"]
