{% test financial_reconciliation(model) %}
select *
from {{ model }}
where abs(
    gross_revenue
    - discount_amount
    - refund_amount
    - chargeback_amount
    - tax_amount
    - recognized_net_revenue
) > 0.01
{% endtest %}
