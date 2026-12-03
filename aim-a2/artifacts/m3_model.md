# M3 Model against a simple rule (D2: will this order arrive late?)

All numbers regenerate with `python src/m3_model.py` (also in `metrics.json`). Fit on Train
(purchases before 2018-01-01, months under 500 orders dropped), compared on Validation
(Jan–Feb 2018). The Locked period is never read.

## M3a Rule and model

**Rule (the "dumb" baseline):** rank orders by how often orders to the *customer's state* were late in Train
(e.g. RJ high, SP low); ties broken by longer promised delivery. One lookup table, no fitting beyond averages.

**Model:** three candidates fitted on Train, the best picked by Validation AUC.

|             |   auc_train |   auc_valid |
|:------------|------------:|------------:|
| logistic    |      0.7274 |      0.7189 |
| gbm_shallow |      0.8009 |      0.722  |
| gbm_deeper  |      0.8402 |      0.7289 |

Chosen: **gbm_deeper**.

**Features (all known at the moment of purchase):** price, freight, weight (logged), items, sellers, promised days,
seller–customer distance (from zip-code centroids), same-state flag, freight share, weekday, platform orders in the
previous 7 days, customer state, seller state, category (top 20).

**Leakage check:** no delivery dates, lateness, review score or review text are used: they exist only after
delivery. The "orders in previous 7 days" feature uses only days *before* the purchase (shift by one day).
Train and Validation are split by purchase date, so no order sits on both sides. A gap between Train AUC
(0.8402) and Validation AUC (0.7289) is expected and reported under drift.

## M3b Equal-budget comparison (Validation, n = 13,624, late = 9.8%)

Both rule and model contact exactly the same number of orders. Accuracy is *not* the headline: predicting
"nobody is late" would already score 90.2% accuracy and catch nobody.

| budget              |   contacts | who   |   precision | precision_95ci   |   recall |   lift |   net_per_1000_brl |
|:--------------------|-----------:|:------|------------:|:-----------------|---------:|-------:|-------------------:|
| top 5%              |        681 | rule  |      0.1542 | [0.1278, 0.1806] |   0.079  |   1.58 |               -958 |
| top 5%              |        681 | model |      0.3568 | [0.3193, 0.3914] |   0.1828 |   3.66 |               1068 |
| top 10%             |       1362 | rule  |      0.1674 | [0.1446, 0.1891] |   0.1716 |   1.72 |               -826 |
| top 10%             |       1362 | model |      0.2878 | [0.261, 0.3161]  |   0.295  |   2.95 |                378 |
| top 20%             |       2724 | rule  |      0.2004 | [0.1847, 0.2157] |   0.4108 |   2.05 |               -496 |
| top 20%             |       2724 | model |      0.2327 | [0.2177, 0.2478] |   0.4771 |   2.39 |               -173 |
| model above p*=0.25 |       1182 | rule  |      0.1574 | [0.1362, 0.1756] |   0.14   |   1.61 |               -926 |
| model above p*=0.25 |       1182 | model |      0.3003 | [0.2728, 0.3266] |   0.2671 |   3.08 |                503 |

Confusion matrices at the top-10% budget (1,362 contacts):

| who   |   TP |   FP |   FN |    TN |
|:------|-----:|-----:|-----:|------:|
| rule  |  228 | 1134 | 1101 | 11161 |
| model |  392 |  970 |  937 | 11325 |

AUC on Validation: rule 0.661 (95% CI [0.6427, 0.6777]), model 0.729 (95% CI [0.7143, 0.7422]).
Slides' reference for D2: about 0.65–0.67.

## M3c Cost threshold and net value

p* = c / (e·m) = 2.5 / (0.25 × 40.0) = **0.250**. Orders on Validation the model scores above p*: **1,182**.

Net value per 1,000 contacts on Validation (BRL; value = precision × e × m − c):

| Policy | Net per 1,000 contacts |
|---|---:|
| Contact everyone | -1,525 |
| Rule, top 10% | -826 |
| Model, top 10% | 378 |
| Contact nobody | 0 |

Sensitivity to the assumed effect e (c and m fixed):

|    e |   p_star |   model_top10_net_per_1000 |   everyone_net_per_1000 |   orders_above_p_star_valid |
|-----:|---------:|---------------------------:|------------------------:|----------------------------:|
| 0.1  |    0.625 |                      -1349 |                   -2110 |                           2 |
| 0.15 |    0.417 |                       -773 |                   -1915 |                         224 |
| 0.2  |    0.312 |                       -198 |                   -1720 |                         792 |
| 0.25 |    0.25  |                        378 |                   -1525 |                        1182 |
| 0.35 |    0.179 |                       1529 |                   -1134 |                        1852 |
| 0.5  |    0.125 |                       3256 |                    -549 |                        2844 |

## M3d Calibration and drift

Calibration by decile of the model score (Validation):

|   decile |   orders |   mean_predicted |   actual_late |
|---------:|---------:|-----------------:|--------------:|
|        1 |     1363 |           0.0194 |        0.022  |
|        2 |     1362 |           0.0281 |        0.0257 |
|        3 |     1362 |           0.035  |        0.0441 |
|        4 |     1363 |           0.0427 |        0.0602 |
|        5 |     1362 |           0.0516 |        0.0661 |
|        6 |     1362 |           0.0626 |        0.0837 |
|        7 |     1363 |           0.0792 |        0.0836 |
|        8 |     1362 |           0.1087 |        0.1248 |
|        9 |     1362 |           0.1695 |        0.1777 |
|       10 |     1363 |           0.3374 |        0.2876 |

Late share by month — Train vs Validation:

Train: 2017-01: 2.9%, 2017-02: 3.0%, 2017-03: 4.6%, 2017-04: 6.6%, 2017-05: 3.0%, 2017-06: 3.0%, 2017-07: 2.8%, 2017-08: 2.9%, 2017-09: 4.4%, 2017-10: 4.2%, 2017-11: 12.4%, 2017-12: 7.5%

Validation: 2018-01: 5.7%, 2018-02: 14.1%

**Did results hold?** Partly.

- *Base rate moved:* late share 5.6% in Train → 9.8% in Validation, driven by February 2018
  (14.1%). Train itself has a spike in Nov 2017 (Black Friday). The data does not say why
  February 2018 was bad; we record it as a surprise, not explain it away.
- *Ranking:* the chosen model fell from AUC 0.8402 on Train to 0.7289 on
  Validation. Most of that gap is the deeper model fitting Train too closely: the simple logistic model barely moved
  (0.7274 → 0.7189). The model still beats the rule on Validation
  at every budget, with non-overlapping precision intervals at 5% and 10%.
- *Calibration:* in deciles 3–8 the model predicts too low (it learned 2017's calmer months); in the top decile,
  which is exactly who we would contact, it predicts 33.7% against an actual
  28.8%. So the threshold rule "contact if p > p*" is only roughly right.
- *Consequence for the decision:* use a fixed contact budget (top 5–10% of daily orders) rather than trusting the raw
  probability, and re-check calibration monthly. At e = 0.25 the model's top 10% pays
  (378 BRL per 1,000 contacts) while the rule loses money; below e ≈ 0.22 neither pays.
