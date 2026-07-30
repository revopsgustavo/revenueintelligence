from src.revenue_intelligence import cac, contribution_margin, grr, ltv_cac, nrr, payback_months


def test_official_metric_formulas():
    assert contribution_margin(1000, 300) == 700
    assert cac(1000, 10) == 100
    assert ltv_cac(600, 200) == 3
    assert payback_months(600, 100) == 6
    assert nrr(1000, 100, 50, 50) == 1
    assert grr(1000, 50, 50) == 0.9


def test_zero_denominators_are_safe():
    assert cac(100, 0) == 0
    assert nrr(0, 1, 1, 1) == 0
