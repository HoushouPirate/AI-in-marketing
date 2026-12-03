# M1 six checks

Slice: ALL. Built by `python src/checks.py`.

## 1. Customer identifiers

**PASS**

customer_id values: 99,441. Distinct customer_unique_id: 96,096. In the slice (Train+Validation): 55,525 people, 1,623 with more than one delivered order (2.9%).

*Decision:* customer_id is created fresh for every order, so it is an order key, not a person. customer_unique_id is the person; all repeat-buyer counts use it.

## 2. Orders with more than one review

**NOTE**

Reviews: 99,224. Orders with >1 review: 547. review_id values shared by >1 order: 789.

*Decision:* Keep the latest review per order (by creation date, then answer time). A shared review_id stays on each of its orders; quotes cite review_id plus order_id.

## 3. Missing delivery dates by order status

**NOTE**

| order_status   |   missing |   orders | share   |
|:---------------|----------:|---------:|:--------|
| approved       |         2 |        2 | 100.0%  |
| canceled       |       619 |      625 | 99.0%   |
| created        |         5 |        5 | 100.0%  |
| delivered      |         8 |    96478 | 0.0%    |
| invoiced       |       314 |      314 | 100.0%  |
| processing     |       301 |      301 | 100.0%  |
| shipped        |      1107 |     1107 | 100.0%  |
| unavailable    |       609 |      609 | 100.0%  |

*Decision:* Only 'delivered' orders are kept. Delivered orders with no delivery date have no lateness; they stay in the table with is_late empty and are left out of any late-share calculation.

## 4. Share of orders with review text

**PASS**

Slice (Train+Validation): 41.0% of 57,319 orders have a comment (reference about 40%). With a review score: 99.2%.

*Decision:* Text analysis (M4) uses only orders with a non-empty comment.

## 5. Outliers in price and freight

**NOTE**

|         |   min |   50% |    99% |   99.9% |      max |
|:--------|------:|------:|-------:|--------:|---------:|
| price   |  2.29 | 84.99 | 968.82 | 2117.09 | 13440    |
| freight |  0    | 16.54 |  95.67 |  206.55 |  1002.29 |

Orders with freight > price: 3.1%. Orders with zero freight: 10.

*Decision:* Kept all rows (high prices look like real expensive items, not errors). Models use log(price) and log(freight) so a few large values do not dominate.

## 6. Time coverage and thin months

**NOTE**

Train+Validation run from 15 Sep 2016 to 28 Feb 2018.

| order_purchase_timestamp   |   orders |
|:---------------------------|---------:|
| 2016-09                    |        1 |
| 2016-10                    |      265 |
| 2016-12                    |        1 |
| 2017-01                    |      750 |
| 2017-02                    |     1653 |
| 2017-03                    |     2546 |
| 2017-04                    |     2303 |
| 2017-05                    |     3546 |
| 2017-06                    |     3135 |
| 2017-07                    |     3872 |
| 2017-08                    |     4193 |
| 2017-09                    |     4150 |
| 2017-10                    |     4478 |
| 2017-11                    |     7289 |
| 2017-12                    |     5513 |
| 2018-01                    |     7069 |
| 2018-02                    |     6555 |

Months under 500 orders: 2016-09, 2016-10, 2016-12.

*Decision:* Months under 500 orders (the 2016 start-up months) are dropped from Train for modelling; the Locked period is sealed and not counted here.
