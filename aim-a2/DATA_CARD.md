# Data Card

| Field | Value |
|---|---|
| Dataset | Brazilian E-Commerce Public Dataset by Olist |
| URL | https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce |
| Licence (as shown on the Kaggle page) | CC BY-NC-SA 4.0 (Attribution-NonCommercial-ShareAlike 4.0), shown under 'License' on the Kaggle page, checked 2026-11-27 |
| Version | Version 2 (126.19 MB); page says 'Updated 5 years ago', update frequency 'Never' |
| Download date | 2026-11-27 |
| Period | Purchases Sep 2016 – Oct 2018 |
| Unit of our table | One delivered order (order_id) |
| Slice | ALL |
| Split | Train < 2018-01-01 · Validation to 2018-03-01 · Locked after (sealed) |

## Files used (SHA-256)

| File | Rows | SHA-256 |
|---|---:|---|
| olist_customers_dataset.csv | 99,441 | `983a422239e1712ded753b3bf9ecf47dc73f144d306029dcfa99e70a226883d2` |
| olist_geolocation_dataset.csv | — | `b514f6fc991b9566aeba02aa5d67e2c3630f034b60a0e05aa0d082a3b66d88d6` |
| olist_order_items_dataset.csv | 112,650 | `0bc4d068c4fe38cbb01bd90e8746e3c613fe7b4baef75fab7b0e329701c3e279` |
| olist_order_payments_dataset.csv | 103,886 | `4f713964f2815dbbaa40b9488268c55aac3627bfce5aa96cf58d1f3616de3cc0` |
| olist_order_reviews_dataset.csv | 99,224 | `012b61c7593e34f51fa614efdf802b9c7056ce6aae5307ddb93236e7cfc797d7` |
| olist_orders_dataset.csv | 99,441 | `8df58ef3d2d7e9944010f7beecd9b75367f5588ec6e3c91cec19ae3345ef9ecf` |
| olist_products_dataset.csv | 32,951 | `3e6569628a17fbc75fd206ee357b59e20364b9afa90f5b6cd5b4d624c58aa9cc` |
| olist_sellers_dataset.csv | 3,095 | `1f643d2b950373b85735e7794b20986f528d7a000432e7c6f9bcbb44d0846a0e` |
| product_category_name_translation.csv | 71 | `a81f0d1f27b27e7293f761bc79e3ce8f348ee39c4b3ed3e49bde38f478586278` |

## Known problems
See `artifacts/checks.md` (six checks) and `artifacts/reconcile_log.md`.
- customer_id is per order; customer_unique_id is the person.
- Some orders have more than one review; we keep the latest.
- A few delivered orders have no delivery date.
- Review text is Portuguese; about 40% of reviews have a comment.

## Licence and anonymity
Attribution to Olist; non-commercial (coursework); adaptations shared under the same terms.
Olist states the data is anonymised and that company/partner names in review text were replaced with Game of Thrones house names.
The raw files are not committed or shared. We do not try to identify customers or sellers.
