"""Ledger financeiro sintético reconciliável por pedido."""
from __future__ import annotations

import pandas as pd

try:
    from .utils import PROCESSED, save_csv
except ImportError:
    from utils import PROCESSED, save_csv


def build_financial_ledger() -> dict[str, pd.DataFrame]:
    enrollments = pd.read_csv(PROCESSED / "enrollments.csv", parse_dates=["enrollment_date"])
    orders, payments, refunds, chargebacks, ledger = [], [], [], [], []
    for idx, row in enrollments.reset_index(drop=True).iterrows():
        gross = float(row.ticket_value)
        discount = round(gross * float(row.discount_pct), 2)
        billed = round(gross - discount, 2)
        payment_method = str(row.payment_method)
        fee_rate = {"pix": 0.009, "boleto": 0.018, "cartao": 0.039, "parcelado": 0.061}.get(payment_method, 0.04)
        fee = round(billed * fee_rate, 2)
        tax = round(billed * 0.065, 2)
        commission = round(billed * (0.08 if idx % 7 == 0 else 0.05), 2)
        refund = round(billed * (1.0 if idx % 97 == 0 else 0.35 if idx % 41 == 0 else 0), 2)
        chargeback = round(billed * (1.0 if idx % 389 == 0 else 0), 2)
        recognized = round(max(0, billed - refund - chargeback - tax), 2)
        received = round(max(0, billed - refund - chargeback - fee), 2)
        variable_delivery = round(recognized * 0.14, 2)
        contribution = round(recognized - fee - commission - variable_delivery, 2)
        order_date = pd.Timestamp(row.enrollment_date)
        settlement_days = 1 if payment_method == "pix" else 2 if payment_method == "boleto" else 30
        orders.append({
            "order_id": row.enrollment_id, "customer_key": row.lead_id, "order_timestamp": order_date,
            "product_id": row.plan_type, "gross_amount": gross, "discount_amount": discount,
            "billed_amount": billed, "currency": "BRL", "tenant_id": "lumina_br",
        })
        payments.append({
            "payment_id": f"pay_{idx + 1:06d}", "order_id": row.enrollment_id,
            "approved_at": order_date, "settlement_date": order_date + pd.Timedelta(days=settlement_days),
            "paid_amount": billed, "payment_fee": fee, "payment_status": "approved",
            "payment_method": payment_method, "tenant_id": "lumina_br",
        })
        if refund:
            refunds.append({
                "refund_id": f"ref_{idx + 1:06d}", "order_id": row.enrollment_id,
                "refund_date": order_date + pd.Timedelta(days=14), "refund_amount": refund,
                "refund_reason": "solicitação sintética", "tenant_id": "lumina_br",
            })
        if chargeback:
            chargebacks.append({
                "chargeback_id": f"cbk_{idx + 1:06d}", "order_id": row.enrollment_id,
                "chargeback_date": order_date + pd.Timedelta(days=35), "chargeback_amount": chargeback,
                "chargeback_reason": "contestação sintética", "tenant_id": "lumina_br",
            })
        ledger.append({
            "order_id": row.enrollment_id, "recognition_date": order_date.date(),
            "gross_revenue": gross, "discount_amount": discount, "refund_amount": refund,
            "chargeback_amount": chargeback, "tax_amount": tax, "recognized_net_revenue": recognized,
            "cash_received_net": received, "payment_fee": fee, "sales_commission": commission,
            "variable_delivery_cost": variable_delivery, "contribution_margin": contribution,
            "tenant_id": "lumina_br",
        })
    outputs = {
        "orders": pd.DataFrame(orders),
        "payments": pd.DataFrame(payments),
        "refunds": pd.DataFrame(refunds, columns=[
            "refund_id", "order_id", "refund_date", "refund_amount", "refund_reason", "tenant_id"]),
        "chargebacks": pd.DataFrame(chargebacks, columns=[
            "chargeback_id", "order_id", "chargeback_date", "chargeback_amount", "chargeback_reason", "tenant_id"]),
        "financial_ledger": pd.DataFrame(ledger),
    }
    for name, frame in outputs.items():
        save_csv(frame, f"{name}.csv")
    reconciliation = reconcile_ledger(outputs)
    save_csv(pd.DataFrame([reconciliation]), "financial_reconciliation.csv")
    return outputs


def reconcile_ledger(outputs: dict[str, pd.DataFrame] | None = None) -> dict[str, float | str]:
    ledger = outputs["financial_ledger"] if outputs else pd.read_csv(PROCESSED / "financial_ledger.csv")
    expected = (
        ledger.gross_revenue - ledger.discount_amount - ledger.refund_amount
        - ledger.chargeback_amount - ledger.tax_amount
    ).clip(lower=0).round(2)
    recognition_difference = round(float((expected - ledger.recognized_net_revenue).sum()), 2)
    contribution_expected = (
        ledger.recognized_net_revenue - ledger.payment_fee
        - ledger.sales_commission - ledger.variable_delivery_cost
    )
    contribution_difference = round(float((contribution_expected - ledger.contribution_margin).sum()), 2)
    return {
        "orders": int(len(ledger)),
        "gross_revenue": round(float(ledger.gross_revenue.sum()), 2),
        "recognized_net_revenue": round(float(ledger.recognized_net_revenue.sum()), 2),
        "cash_received_net": round(float(ledger.cash_received_net.sum()), 2),
        "contribution_margin": round(float(ledger.contribution_margin.sum()), 2),
        "recognition_difference": recognition_difference,
        "contribution_difference": contribution_difference,
        "status": "reconciled" if recognition_difference == 0 and contribution_difference == 0 else "failed",
    }


if __name__ == "__main__":
    result = build_financial_ledger()
    print(f"Ledger financeiro gerado: {len(result['financial_ledger'])} pedidos")
