# Decision records

**DR1 (2026-11-29) Decision D2.** No Case Card received yet (solo). Chose D2 late warning: lateness is predictable at
purchase (reference AUC ~0.65), and it continues Assignment 1's "apologise before the complaint" idea. D1 rejected:
2.8% repeat buyers → too few positives.

**DR2 (2026-11-27) One review per order: keep the latest.** 547 orders have more than one review. Latest = customer's
final opinion. Alternative (first review) changes <1% of rows.

**DR3 (2026-11-29) Drop 2016 months from Train.** Sep, Oct, Dec 2016 have <500 orders (check 6); platform was starting up.

**DR4 (2026-11-29) Rule = customer state's Train late rate.** Simplest sensible rule from the Week 12 slide ("remote
state"); no fitting beyond averages.

**DR5 (2026-11-29) Model chosen by Validation AUC** among logistic, shallow and deeper gradient boosting. Deeper GBM
won (0.729) but overfits Train (0.840); logistic is close (0.719) and more stable — kept as the fallback.

**DR6 (2026-11-29) Contact by budget (top 5–10%), not by raw p > p\*.** Calibration drifted between Train and Validation.

**DR7 (2026-11-29) Skip per-item reasons for 80 clear items.** Raven's choice: the codebook carries the reason;
reasons written for the 20 borderline items. Known cost: M4a "one-line reason each" may score half.

**DR8 (2026-11-29) Semantic method = LSA, not neural embeddings.** Hugging Face is blocked from the build machine and the
brief requires an offline rebuild. LSA (TF-IDF → 100 latent topics learned from 23,380 unlabelled Train/Validation reviews).

**DR9 (2026-11-29) Evaluate on held-out gold items via repeated stratified 5-fold CV** (100 items is too few for a single split).

**DR10 (2026-11-30) Second labeller added.** Labeller B returned all 100 labels with reasons on 2026-11-30.
Labeller A's labels were frozen on 2026-11-29 before any text-model output. B's sheet came back after the first
M4 model run; B had no access to model output (only the blank sheet and codebook). Disclosed here.
κ = 0.80 before resolution (85% agreement).
