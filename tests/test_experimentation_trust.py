import pytest

from src.data_trust import WEIGHTS, calculate_data_trust
from src.experimentation import analyze_binary_experiment, generate_experiment_results


def test_experiment_decision_categories():
    result = generate_experiment_results()
    assert set(result.decision) == {
        "adotar com monitoramento", "inconclusivo",
        "não adotar: efeito economicamente irrelevante",
    }
    assert result.srm_p_value.ge(0.01).all()


def test_known_positive_experiment():
    result = analyze_binary_experiment(5000, 2500, 5000, 2850, 0.04)
    assert result["absolute_effect"] == pytest.approx(0.07)
    assert result["statistically_significant"]
    assert result["economically_relevant"]


def test_data_trust_weights_and_critical_cap():
    assert sum(WEIGHTS.values()) == pytest.approx(1)
    perfect = {name: 100 for name in WEIGHTS}
    assert calculate_data_trust(perfect) == 100
    assert calculate_data_trust(perfect, critical_failure=True) == 39
