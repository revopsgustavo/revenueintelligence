import pandas as pd
import pytest

from src.financial_model import build_financial_ledger, reconcile_ledger


def test_financial_ledger_reconciles_exactly():
    outputs = build_financial_ledger()
    result = reconcile_ledger(outputs)
    assert result["status"] == "reconciled"
    assert result["recognition_difference"] == 0
    assert result["contribution_difference"] == 0


def test_order_payment_cardinality_and_financial_bounds():
    outputs = build_financial_ledger()
    orders, payments, ledger = outputs["orders"], outputs["payments"], outputs["financial_ledger"]
    assert orders.order_id.is_unique
    assert payments.payment_id.is_unique
    assert payments.order_id.is_unique
    assert len(orders) == len(payments) == len(ledger)
    assert (ledger.gross_revenue >= ledger.recognized_net_revenue).all()
    assert (ledger.recognized_net_revenue >= ledger.contribution_margin).all()


def test_manual_financial_equation():
    gross, discount, refund, chargeback, tax = 1000, 100, 50, 25, 65
    assert gross - discount - refund - chargeback - tax == 760
