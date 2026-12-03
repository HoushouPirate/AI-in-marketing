# M4 Text and semantics

## M4a Gold set
100 reviews (Train + Validation only), stratified by stars (40 from 1–2★, 20 from 3★, 40 from 4–5★), labelled by
hand by Raven with codebook `labels/CODEBOOK.md`; frozen in `labels/gold_set.csv` before any model output
(hash in `labels/GOLD_FROZEN.txt`). Labels: {'A': 37, 'L': 22, 'P': 16, 'O': 15, 'N': 10}.
**Agreement before resolution:** 85% of items, Cohen's κ = 0.799 (A's first pass: κ = 0.786), n = 100. Second labeller worked independently with the same codebook; disagreements explained in `labels/DISAGREEMENTS.md`.
Two of A's labels were revised before B's labels were seen (items 9 and 79; first pass kept in `label_A_first_pass`).

## M4b Baselines and two methods
Scored on held-out gold items: repeated stratified 5-fold cross-validation (10 repeats, 50 test folds).

| Method | Macro-F1 | 95% range over folds | Recall L | P | O | A | N |
|---|---:|---|---:|---:|---:|---:|---:|
| majority | 0.108 | [0.104, 0.114] | 0.00 | 0.00 | 0.00 | 1.00 | 0.00 |
| word_list | 0.538 | [0.378, 0.745] | 0.64 | 0.38 | 0.33 | 0.78 | 0.80 |
| tfidf | 0.537 | [0.409, 0.749] | 0.55 | 0.44 | 0.33 | 0.86 | 0.60 |
| lsa | 0.554 | [0.372, 0.755] | 0.59 | 0.44 | 0.47 | 0.70 | 0.70 |

Confusion matrix of the best learned method (lsa), first CV repeat:

|        |   pred L |   pred P |   pred O |   pred A |   pred N |
|:-------|---------:|---------:|---------:|---------:|---------:|
| true L |       13 |        1 |        3 |        1 |        4 |
| true P |        1 |        7 |        7 |        1 |        0 |
| true O |        2 |        6 |        7 |        0 |        0 |
| true A |        3 |        3 |        2 |       26 |        3 |
| true N |        2 |        1 |        0 |        0 |        7 |

**Verdict:** lsa does not clearly beat the Portuguese word list (macro-F1 0.55 vs 0.54). With only 100 labels, a careful word list is as good; more labels would be needed before a learned model is worth it.

Limits: only 100 labels (two labellers, resolved by A); the word list was written after the gold texts had been seen (may flatter it); small classes (N, O) have very wide intervals; translation was used only
for reading. The semantic method is LSA, not a neural embedding, because the build must work offline.
