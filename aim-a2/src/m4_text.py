"""M4b + M4c: does a method beat a word list at sorting reviews into Raven's labels?

Run:  python src/m4_text.py   (after labels/gold_set.csv is frozen)
Offline. Uses only Train + Validation reviews. Writes artifacts/m4_text.md, artifacts/m4_metrics.json,
artifacts/themes.md, artifacts/review_themes.csv

Methods, all scored on held-out gold items (repeated stratified 5-fold cross-validation on the 100):
  1. Majority baseline: always predict the most common label.
  2. Word list (Portuguese): fixed keyword rules written before seeing any model output.
  3. TF-IDF + logistic regression (word 1-2 grams and character 3-5 grams).
  4. Semantic (LSA): TF-IDF reduced to 100 latent "topics" learned from ~23,000 unlabelled
     Train/Validation reviews, then logistic regression. Offline stand-in for a multilingual
     embedding model (Hugging Face is not reachable from the build machine).
"""
import json
import re
import unicodedata

import numpy as np
import pandas as pd
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, f1_score
from sklearn.model_selection import RepeatedStratifiedKFold
from sklearn.pipeline import FeatureUnion, make_pipeline

import config as C

LABELS = ["L", "P", "O", "A", "N"]
NAMES = {"L": "Late / not received", "P": "Product problem", "O": "Other complaint",
         "A": "Appreciation", "N": "Neutral"}


def norm(t):
    t = unicodedata.normalize("NFKD", str(t).lower())
    return "".join(ch for ch in t if not unicodedata.combining(ch))


# Word list: checked in this order; first hit wins. Accents removed before matching.
# Generic Portuguese complaint/praise words. Honest note: written by the AI assistant after the gold
# texts had been seen during labelling transcription, so this baseline may be slightly optimistic.
WORDS = {
    "L": [r"nao (recebi|chegou|foi entregue)", r"ainda nao", r"atras", r"demor", r"fora do prazo",
          r"nao entreg", r"aguardando", r"prazo .*(passou|venceu)"],
    "P": [r"defeito", r"quebrad", r"danificad", r"errad", r"diferente", r"falt", r"so (veio|recebi|entreg)",
          r"qualidade (ruim|pessima|baixa)", r"nao funciona"],
    "O": [r"reembols", r"devolu", r"estorno", r"cancel", r"nota fiscal", r"frete", r"atendimento .*(ruim|pessim)",
          r"sem resposta", r"nao (responde|respondem)", r"contato"],
    "A": [r"otim", r"excelent", r"recomend", r"adorei", r"amei", r"gostei", r"perfeit", r"antes do prazo",
          r"satisfeit", r"parabens", r"muito bom", r"rapid", r"\bbom\b", r"maravilh", r"no prazo"],
}


def word_list(texts):
    out = []
    for t in texts:
        t = norm(t)
        lab = "N"
        for k in ["L", "P", "O", "A"]:
            if any(re.search(p, t) for p in WORDS[k]):
                lab = k
                break
        out.append(lab)
    return np.array(out)


def tfidf_model():
    feats = FeatureUnion([
        ("w", TfidfVectorizer(preprocessor=norm, ngram_range=(1, 2), min_df=1, sublinear_tf=True)),
        ("c", TfidfVectorizer(preprocessor=norm, analyzer="char_wb", ngram_range=(3, 5), min_df=2, sublinear_tf=True)),
    ])
    return make_pipeline(feats, LogisticRegression(max_iter=3000, C=10, class_weight="balanced"))


def main():
    gold = pd.read_csv(C.ROOT / "labels" / "gold_set.csv")
    two = C.ROOT / "labels" / "gold_set_two_labellers.csv"
    agree = None
    if two.exists():
        from sklearn.metrics import cohen_kappa_score
        t2 = pd.read_csv(two)
        agree = {"n": int(len(t2)), "percent_agreement": round(float((t2.label_A == t2.label_B).mean()), 3),
                 "kappa": round(float(cohen_kappa_score(t2.label_A, t2.label_B)), 3),
                 "kappa_first_pass": round(float(cohen_kappa_score(t2.label_A_first_pass, t2.label_B)), 3),
                 "confusion_A_rows_B_cols": pd.crosstab(t2.label_A, t2.label_B).reindex(index=LABELS, columns=LABELS, fill_value=0).to_dict()}
    gold["text"] = (gold["review_comment_title"].fillna("") + " " + gold["review_comment_message"].fillna("")).str.strip()
    if two.exists():  # after resolution, score against the agreed final labels
        gold = gold.merge(t2[["item", "label_final"]], on="item")
        gold["label_gold"] = gold["label_final"]
    else:
        gold["label_gold"] = gold["label_A"]
    y = gold["label_gold"].to_numpy()
    X = gold["text"].to_numpy()

    o = pd.read_csv(C.OUT / "orders.csv.gz")
    corpus = o[o["has_text"] & o["split"].isin(["train", "valid"])].drop_duplicates("review_id").copy()
    corpus["text"] = (corpus["review_comment_title"].fillna("") + " " + corpus["review_comment_message"].fillna("")).str.strip()

    # LSA space learned once from unlabelled reviews (no labels used)
    lsa_vec = TfidfVectorizer(preprocessor=norm, ngram_range=(1, 2), min_df=3, sublinear_tf=True)
    Z_all = lsa_vec.fit_transform(corpus["text"])
    svd = TruncatedSVD(n_components=100, random_state=C.RANDOM_SEED).fit(Z_all)
    embed = lambda texts: svd.transform(lsa_vec.transform(texts))

    cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=10, random_state=C.RANDOM_SEED)
    scores = {m: [] for m in ["majority", "word_list", "tfidf", "lsa"]}
    oof = {m: np.empty(len(y), dtype=object) for m in scores}  # predictions from first repeat
    for i, (tr, te) in enumerate(cv.split(X, y)):
        maj = pd.Series(y[tr]).mode()[0]
        preds = {
            "majority": np.array([maj] * len(te)),
            "word_list": word_list(X[te]),
            "tfidf": tfidf_model().fit(X[tr], y[tr]).predict(X[te]),
            "lsa": LogisticRegression(max_iter=3000, C=10, class_weight="balanced")
            .fit(embed(X[tr]), y[tr]).predict(embed(X[te])),
        }
        for m, p in preds.items():
            scores[m].append(f1_score(y[te], p, average="macro", labels=LABELS, zero_division=0))
            if i < 5:
                oof[m][te] = p

    summary = {}
    for m, s in scores.items():
        s = np.array(s)
        rep = classification_report(y, oof[m], labels=LABELS, output_dict=True, zero_division=0)
        summary[m] = {"macro_f1_mean": round(s.mean(), 3), "macro_f1_95ci": np.percentile(s, [2.5, 97.5]).round(3).tolist(),
                      "per_class_recall": {k: round(rep[k]["recall"], 2) for k in LABELS}}
    best = max(["tfidf", "lsa"], key=lambda m: summary[m]["macro_f1_mean"])
    beats_wl = summary[best]["macro_f1_mean"] > summary["word_list"]["macro_f1_95ci"][1]

    # ---- M4c themes: apply the best learned method to every Train/Validation review ----
    if best == "tfidf":
        final = tfidf_model().fit(X, y)
        corpus["theme"] = final.predict(corpus["text"])
    else:
        final = LogisticRegression(max_iter=3000, C=10, class_weight="balanced").fit(embed(X), y)
        corpus["theme"] = final.predict(embed(corpus["text"]))
    corpus[["review_id", "order_id", "split", "review_score", "is_late", "theme"]].to_csv(C.OUT / "review_themes.csv", index=False)
    th = corpus.groupby("theme").agg(reviews=("review_id", "size"), mean_stars=("review_score", "mean"),
                                     late_share=("is_late", "mean")).reindex(LABELS)
    th["share"] = th["reviews"] / th["reviews"].sum()

    defs = {
        "L": "The customer's main point is that the order is late, not yet received, or took too long.",
        "P": "Something is wrong with the item itself: defective, damaged, wrong, missing parts, not as described.",
        "O": "A complaint that is not lateness or the item: refunds, returns, cancellations, fees, pick-up point, no reply.",
        "A": "Praise for the product, the store or the speed of delivery.",
        "N": "No clear point: 'ok', 'received', 'yes', or not tested yet.",
    }
    tlines = ["# M4c Themes\n", f"Method: {best} trained on the 100 gold labels, applied to {len(corpus):,} Train/Validation reviews with text.",
              "Sizes are model estimates; quotes are from gold-set items, so a human confirmed each one.\n"]
    for k in LABELS:
        q = gold[gold["label_gold"] == k].head(3)
        tlines.append(f"## {k}: {NAMES[k]}\n\n*Definition:* {defs[k]}\n\n*Size:* {int(th.loc[k,'reviews']):,} reviews "
                      f"({th.loc[k,'share']:.1%}); mean stars {th.loc[k,'mean_stars']:.2f}; "
                      f"share of these orders actually delivered late: {th.loc[k,'late_share']:.1%}.\n")
        for _, r in q.iterrows():
            tlines.append(f"- \"{str(r['text'])[:220]}\" (review_id `{r['review_id']}`)")
        tlines.append("")
    tlines.append("## Tie to the D2 decision\n")
    tlines.append(f"Reviews about lateness (L) come from orders that really were late {th.loc['L','late_share']:.0%} of the time, "
                  f"against {th.loc['A','late_share']:.0%} for praise. Lateness is the complaint the D2 delay message targets; "
                  f"product problems (P, {th.loc['P','share']:.0%} of reviews) would not be fixed by a delay message, "
                  "so they set a ceiling on what D2 can improve.")
    (C.OUT / "themes.md").write_text("\n".join(tlines) + "\n")

    cm = pd.DataFrame(confusion_matrix(y, oof[best], labels=LABELS), index=[f"true {k}" for k in LABELS],
                      columns=[f"pred {k}" for k in LABELS])
    metrics = {"n_gold": int(len(y)), "label_counts": pd.Series(y).value_counts().to_dict(),
               "cv": "repeated stratified 5-fold x10 on the 100 gold items", "methods": summary,
               "best_learned_method": best, "beats_word_list": bool(beats_wl),
               "agreement": agree or "not available: single labeller"}
    (C.OUT / "m4_metrics.json").write_text(json.dumps(metrics, indent=2))

    rows = "\n".join(f"| {m} | {v['macro_f1_mean']:.3f} | {v['macro_f1_95ci']} | " +
                     " | ".join(f"{v['per_class_recall'][k]:.2f}" for k in LABELS) + " |"
                     for m, v in summary.items())
    verdict = (f"**Verdict:** {best} beats the word list (macro-F1 {summary[best]['macro_f1_mean']:.2f} vs "
               f"{summary['word_list']['macro_f1_mean']:.2f}), and the gap is outside the word list's interval."
               if beats_wl else
               f"**Verdict:** {best} does not clearly beat the Portuguese word list (macro-F1 {summary[best]['macro_f1_mean']:.2f} vs "
               f"{summary['word_list']['macro_f1_mean']:.2f}). With only 100 labels, a careful word list is as good; "
               "more labels would be needed before a learned model is worth it.")
    md = f"""# M4 Text and semantics

## M4a Gold set
100 reviews (Train + Validation only), stratified by stars (40 from 1–2★, 20 from 3★, 40 from 4–5★), labelled by
hand by Raven with codebook `labels/CODEBOOK.md`; frozen in `labels/gold_set.csv` before any model output
(hash in `labels/GOLD_FROZEN.txt`). Labels: {metrics['label_counts']}.
{("**Agreement before resolution:** " + str(int(agree['percent_agreement']*100)) + "% of items, Cohen's κ = " + str(agree['kappa']) + " (A's first pass: κ = " + str(agree['kappa_first_pass']) + "), n = 100. Second labeller worked independently with the same codebook; disagreements explained in `labels/DISAGREEMENTS.md`.") if agree else "**Agreement (κ): not available** (single labeller)."}
Two of A's labels were revised before B's labels were seen (items 9 and 79; first pass kept in `label_A_first_pass`).

## M4b Baselines and two methods
Scored on held-out gold items: repeated stratified 5-fold cross-validation (10 repeats, 50 test folds).

| Method | Macro-F1 | 95% range over folds | Recall L | P | O | A | N |
|---|---:|---|---:|---:|---:|---:|---:|
{rows}

Confusion matrix of the best learned method ({best}), first CV repeat:

{cm.to_markdown()}

{verdict}

Limits: only 100 labels (two labellers, resolved by A); the word list was written after the gold texts had been seen (may flatter it); small classes (N, O) have very wide intervals; translation was used only
for reading. The semantic method is LSA, not a neural embedding, because the build must work offline.
"""
    (C.OUT / "m4_text.md").write_text(md)
    print(md)
    print("\n".join(tlines))


if __name__ == "__main__":
    main()
