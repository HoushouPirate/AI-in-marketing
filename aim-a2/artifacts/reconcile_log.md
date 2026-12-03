# Reconcile log

Built 2026-11-29 by `python src/build_orders.py` from raw Kaggle files.

| Step | Rows before | Rows after | Change | Why |
|---|---:|---:|---:|---|
| orders: keep status = delivered | 99,441 | 96,478 | -2,963 | the unit is a delivered order |
| join customers (customer_id) | 96,478 | 96,478 | +0 | 1:1, count must not change |
| items aggregated to one row per order | 112,650 | 98,666 | -13,984 | items has one row per product in an order; summed so joins do not multiply rows |
| join items (order_id) | 96,478 | 96,478 | +0 | 1:1 after aggregation |
| payments aggregated to one row per order | 103,886 | 99,440 | -4,446 | vouchers and split payments |
| join payments (order_id) | 96,478 | 96,478 | +0 | 1:1 after aggregation |
| reviews: keep latest review per order | 99,224 | 98,673 | -551 | rule for orders with >1 review (check 2) |
| join reviews (order_id) | 96,478 | 96,478 | +0 | 1:1 after the rule above |
| slice = ALL | 96,478 | 96,478 | +0 | customer_state in ['AC', 'AL', 'AM', 'AP', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 'MG', 'MS', 'MT', 'PA', 'PB', 'PE', 'PI', 'PR', 'RJ', 'RN', 'RO', 'RR', 'RS', 'SC', 'SE', 'SP', 'TO'] |

Slice total (all dates): **96,478** delivered orders. Train 43,695 · Validation 13,624 · Locked 39,159 (sealed, count only).
Reference from the Week 12 slides: 96,478 delivered orders overall.
