# Disagreements between labeller A (Raven) and labeller B

Labelled independently with the same codebook. Before resolution: 85 of 100 agree, Cohen's κ = 0.80
(A's first pass: κ = 0.79). Regenerate with `python src/m4_text.py` (reads `labels/gold_set_two_labellers.csv`).

The 15 disagreements fall into four patterns:

| Pattern | Items | A said | B said | Why they differ |
|---|---|---|---|---|
| Part of the order missing ("paid for 2, got 1") | 45, 46, 51, 52, 57 | P | L | A read it as an incomplete product/order; B read it as "the rest has not arrived". The codebook lists "missing part" under P but "not received" under L, so both rules apply. |
| Damaged or defective on arrival | 9, 48, 49 | O | P | A treated damage as a delivery/platform issue (who fixes it); B labelled what the customer describes (a damaged item). Codebook lists "damaged" under P. |
| Short "it's fine" reviews | 24, 56, 75 | N | A | "tudo ok", "tudo certo", "atende as expectativas": B read mild approval as appreciation; A as no clear point. |
| Missing items, other | 14, 20 | L / O | P | "Kd o rôdo?" ("where's the mop?") and "didn't receive the whole purchase": unclear whether the item is late or missing. |
| Not received but shown as delivered | 12 | O | L | A: a delivery-system error; B: simply not received. |
| Praise with an expensive-shipping remark | 80 | A | O | A: shipping cost is a fact, not a complaint; B: it is a complaint. |

**What this says about the codebook:** most disagreements come from two rules that overlap: "missing part" (P) vs
"not received" (L), and "damaged" (P) vs "who is responsible" (O). A fixed tie-break for each would raise agreement.

**Resolution (decided by labeller A, 2026-12-01, item by item):**

| Item | A | B | Final | Rule |
|---|---|---|---|---|
| 45, 46, 51, 52, 57 | P | L | **L** | incomplete order = not yet received (B's reading adopted) |
| 9, 48, 49 | O | P | **O** | damage on arrival = platform's duty to fix |
| 24, 56, 75 | N | A | **N** | "ok / fine" is not real appreciation |
| 12 | O | L | **O** | shown as delivered but not received: a delivery-system issue |
| 14 | L | P | **L** | "where's the mop?" = never arrived |
| 20 | O | P | **O** | missing part of the purchase amount |
| 80 | A | O | **O** | 3★ with a complaint → the complaint |

Final labels are in `label_final` of `labels/gold_set_two_labellers.csv`; models in M4b are trained and scored on them.
κ above is computed before resolution, as the brief requires.
