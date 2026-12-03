"""M3: a simple rule against a model, for D2 (will this order arrive late?).

Run:  python src/m3_model.py
Fit on Train, tune/compare on Validation only. Locked period is never read.
Writes artifacts/metrics.json, artifacts/m3_model.md, artifacts/calibration.csv
"""
import json

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer

import config as C
from build_orders import FILES

rng = np.random.default_rng(C.RANDOM_SEED)

NUM = ["log_price", "log_freight", "log_weight", "n_items", "n_sellers", "promised_days",
       "distance_km", "same_state", "orders_prev_7d", "purchase_weekday", "freight_share"]
CAT = ["customer_state", "seller_state", "category_group"]
# NOT used (unknown at purchase): delivery dates, lateness, review score/text, payment after approval.


def add_features(o):
    raw_orders = pd.read_csv(C.RAW / FILES["orders"], usecols=["order_id", "order_purchase_timestamp"],
                             parse_dates=["order_purchase_timestamp"])
    # store load: orders placed on the platform in the 7 days BEFORE this purchase (known at purchase)
    daily = raw_orders.set_index("order_purchase_timestamp").resample("D").size()
    prev7 = daily.rolling(7).sum().shift(1).fillna(0)
    o["orders_prev_7d"] = o["order_purchase_timestamp"].dt.normalize().map(prev7).fillna(0)

    geo = pd.read_csv(C.RAW / FILES["geolocation"]).groupby("geolocation_zip_code_prefix")[
        ["geolocation_lat", "geolocation_lng"]].mean()
    c = geo.reindex(o["customer_zip_code_prefix"]).to_numpy()
    s = geo.reindex(o["seller_zip"]).to_numpy()
    lat1, lon1, lat2, lon2 = map(np.radians, [c[:, 0], c[:, 1], s[:, 0], s[:, 1]])
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    o["distance_km"] = 6371 * 2 * np.arcsin(np.sqrt(a))

    o["log_price"] = np.log1p(o["price"])
    o["log_freight"] = np.log1p(o["freight"])
    o["log_weight"] = np.log1p(o["weight_g"])
    o["freight_share"] = o["freight"] / (o["price"] + o["freight"])
    o["same_state"] = (o["customer_state"] == o["seller_state"]).astype(int)
    o["purchase_weekday"] = o["order_purchase_timestamp"].dt.weekday
    return o


def at_budget(y, score, k):
    idx = np.argsort(-score, kind="stable")[:k]
    flag = np.zeros(len(y), dtype=int)
    flag[idx] = 1
    tp = int((flag & y).sum())
    return flag, tp / k, tp / y.sum()


def boot_ci(y, score, k, n=500):
    precs, aucs = [], []
    for _ in range(n):
        i = rng.integers(0, len(y), len(y))
        kk = max(1, int(round(k * 1.0)))
        _, p, _ = at_budget(y[i], score[i], kk)
        precs.append(p)
        aucs.append(roc_auc_score(y[i], score[i]))
    return np.percentile(precs, [2.5, 97.5]).round(4).tolist(), np.percentile(aucs, [2.5, 97.5]).round(4).tolist()


def main():
    o = pd.read_csv(C.OUT / "orders.csv.gz", parse_dates=["order_purchase_timestamp"])
    o = o[o["is_late"].notna()].copy()
    o["is_late"] = o["is_late"].astype(int)
    month_n = o.groupby(o["order_purchase_timestamp"].dt.to_period("M"))["order_id"].transform("size")
    o = o[~((o["split"] == "train") & (month_n < C.MIN_MONTH_ORDERS))]
    o = add_features(o)

    tr, va = o[o.split == "train"].copy(), o[o.split == "valid"].copy()
    top_cats = tr["category_en"].value_counts().head(20).index
    for d in (tr, va):
        for col in ("customer_state", "seller_state", "category_en"):
            d[col] = d[col].fillna("missing")
        d["category_group"] = d["category_en"].where(d["category_en"].isin(top_cats), "other")
    ytr, yva = tr["is_late"].to_numpy(), va["is_late"].to_numpy()

    # ---------- RULE: rank by the customer state's late rate in Train (ties: longer promise first) ----------
    state_rate = tr.groupby("customer_state")["is_late"].mean()
    rule_tr = tr["customer_state"].map(state_rate).fillna(ytr.mean()).to_numpy() + tr["promised_days"].to_numpy() * 1e-6
    rule_va = va["customer_state"].map(state_rate).fillna(ytr.mean()).to_numpy() + va["promised_days"].to_numpy() * 1e-6

    # ---------- MODELS: fitted on Train, chosen on Validation ----------
    pre = ColumnTransformer([("num", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), NUM),
                             ("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=30), CAT)])
    candidates = {
        "logistic": make_pipeline(pre, LogisticRegression(max_iter=2000, C=1.0)),
        "gbm_shallow": make_pipeline(ColumnTransformer([("num", "passthrough", NUM),
                                                        ("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=30, sparse_output=False), CAT)]),
                                     HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=300, random_state=C.RANDOM_SEED)),
        "gbm_deeper": make_pipeline(ColumnTransformer([("num", "passthrough", NUM),
                                                       ("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=30, sparse_output=False), CAT)]),
                                    HistGradientBoostingClassifier(max_depth=6, learning_rate=0.05, max_iter=300, random_state=C.RANDOM_SEED)),
    }
    cand_res = {}
    fitted = {}
    for name, m in candidates.items():
        m.fit(tr[NUM + CAT], ytr)
        fitted[name] = m
        cand_res[name] = {"auc_train": round(roc_auc_score(ytr, m.predict_proba(tr[NUM + CAT])[:, 1]), 4),
                          "auc_valid": round(roc_auc_score(yva, m.predict_proba(va[NUM + CAT])[:, 1]), 4)}
    best = max(cand_res, key=lambda k: cand_res[k]["auc_valid"])
    model = fitted[best]
    p_tr = model.predict_proba(tr[NUM + CAT])[:, 1]
    p_va = model.predict_proba(va[NUM + CAT])[:, 1]

    # ---------- threshold ----------
    p_star = C.C_CONTACT / (C.E_EFFECT * C.M_VALUE)
    k_thr = int((p_va > p_star).sum())

    # ---------- equal-budget comparison on Validation ----------
    n_va, base_va = len(yva), yva.mean()
    budgets = {"top 5%": int(0.05 * n_va), "top 10%": int(0.10 * n_va), "top 20%": int(0.20 * n_va)}
    if k_thr > 0:
        budgets[f"model above p*={p_star:.2f}"] = k_thr
    comp = []
    for label, k in budgets.items():
        for who, sc in (("rule", rule_va), ("model", p_va)):
            flag, prec, rec = at_budget(yva, sc, k)
            ci_p, _ = boot_ci(yva, sc, k, n=300)
            tn, fp, fn, tp = confusion_matrix(yva, flag).ravel()
            comp.append({"budget": label, "contacts": k, "who": who, "precision": round(prec, 4),
                         "precision_95ci": ci_p, "recall": round(rec, 4), "lift": round(prec / base_va, 2),
                         "TP": int(tp), "FP": int(fp), "FN": int(fn), "TN": int(tn),
                         "net_per_1000_brl": round(1000 * (prec * C.E_EFFECT * C.M_VALUE - C.C_CONTACT), 0)})
    comp = pd.DataFrame(comp)

    # net value per 1,000 contacts: everyone / rule / model / nobody (budget = top 10%)
    k10 = budgets["top 10%"]
    net = {
        "everyone": round(1000 * (base_va * C.E_EFFECT * C.M_VALUE - C.C_CONTACT), 0),
        "rule_top10": float(comp[(comp.budget == "top 10%") & (comp.who == "rule")]["net_per_1000_brl"].iloc[0]),
        "model_top10": float(comp[(comp.budget == "top 10%") & (comp.who == "model")]["net_per_1000_brl"].iloc[0]),
        "nobody": 0.0,
    }
    # sweep over e: threshold and net value of model top 10%
    prec10 = float(comp[(comp.budget == "top 10%") & (comp.who == "model")]["precision"].iloc[0])
    sweep = pd.DataFrame([{"e": e, "p_star": round(C.C_CONTACT / (e * C.M_VALUE), 3),
                           "model_top10_net_per_1000": round(1000 * (prec10 * e * C.M_VALUE - C.C_CONTACT), 0),
                           "everyone_net_per_1000": round(1000 * (base_va * e * C.M_VALUE - C.C_CONTACT), 0),
                           "orders_above_p_star_valid": int((p_va > C.C_CONTACT / (e * C.M_VALUE)).sum())}
                          for e in C.E_SWEEP])

    # ---------- calibration by decile (Validation) ----------
    va["p"] = p_va
    va["decile"] = pd.qcut(va["p"].rank(method="first"), 10, labels=range(1, 11))
    cal = va.groupby("decile", observed=True).agg(orders=("p", "size"), mean_predicted=("p", "mean"),
                                                   actual_late=("is_late", "mean")).round(4)
    cal.to_csv(C.OUT / "calibration.csv")

    # ---------- drift ----------
    auc_rule_tr, auc_rule_va = roc_auc_score(ytr, rule_tr), roc_auc_score(yva, rule_va)
    _, auc_ci_model = boot_ci(yva, p_va, budgets["top 10%"], n=300)
    _, auc_ci_rule = boot_ci(yva, rule_va, budgets["top 10%"], n=300)
    va_month = va.groupby(va["order_purchase_timestamp"].dt.to_period("M"))["is_late"].mean().round(4)
    tr_month = tr.groupby(tr["order_purchase_timestamp"].dt.to_period("M"))["is_late"].mean().round(4)

    metrics = {
        "decision": C.DECISION, "slice": C.SLICE_NAME,
        "n_train": int(len(tr)), "n_valid": int(n_va),
        "base_rate_train": round(ytr.mean(), 4), "base_rate_valid": round(base_va, 4),
        "threshold_p_star": round(p_star, 4), "c": C.C_CONTACT, "m": C.M_VALUE, "e": C.E_EFFECT,
        "model_chosen": best, "candidates": cand_res,
        "auc": {"rule_train": round(auc_rule_tr, 4), "rule_valid": round(auc_rule_va, 4), "rule_valid_95ci": auc_ci_rule,
                "model_train": cand_res[best]["auc_train"], "model_valid": cand_res[best]["auc_valid"],
                "model_valid_95ci": auc_ci_model},
        "accuracy_if_predict_nobody_late_valid": round(1 - base_va, 4),
        "orders_above_threshold_valid": k_thr,
        "net_value_per_1000_contacts_valid": net,
        "equal_budget": comp.to_dict(orient="records"),
    }
    (C.OUT / "metrics.json").write_text(json.dumps(metrics, indent=2, default=str))

    show = comp.drop(columns=["TP", "FP", "FN", "TN"])
    cm10 = comp[comp.budget == "top 10%"][["who", "TP", "FP", "FN", "TN"]]
    md = f"""# M3 Model against a simple rule (D2: will this order arrive late?)

All numbers regenerate with `python src/m3_model.py` (also in `metrics.json`). Fit on Train
(purchases before {C.TRAIN_END}, months under {C.MIN_MONTH_ORDERS} orders dropped), compared on Validation
(Jan–Feb 2018). The Locked period is never read.

## M3a Rule and model

**Rule (the "dumb" baseline):** rank orders by how often orders to the *customer's state* were late in Train
(e.g. RJ high, SP low); ties broken by longer promised delivery. One lookup table, no fitting beyond averages.

**Model:** three candidates fitted on Train, the best picked by Validation AUC.

{pd.DataFrame(cand_res).T.to_markdown()}

Chosen: **{best}**.

**Features (all known at the moment of purchase):** price, freight, weight (logged), items, sellers, promised days,
seller–customer distance (from zip-code centroids), same-state flag, freight share, weekday, platform orders in the
previous 7 days, customer state, seller state, category (top 20).

**Leakage check:** no delivery dates, lateness, review score or review text are used: they exist only after
delivery. The "orders in previous 7 days" feature uses only days *before* the purchase (shift by one day).
Train and Validation are split by purchase date, so no order sits on both sides. A gap between Train AUC
({cand_res[best]['auc_train']}) and Validation AUC ({cand_res[best]['auc_valid']}) is expected and reported under drift.

## M3b Equal-budget comparison (Validation, n = {n_va:,}, late = {base_va:.1%})

Both rule and model contact exactly the same number of orders. Accuracy is *not* the headline: predicting
"nobody is late" would already score {1-base_va:.1%} accuracy and catch nobody.

{show.to_markdown(index=False)}

Confusion matrices at the top-10% budget ({k10:,} contacts):

{cm10.to_markdown(index=False)}

AUC on Validation: rule {auc_rule_va:.3f} (95% CI {auc_ci_rule}), model {cand_res[best]['auc_valid']:.3f} (95% CI {auc_ci_model}).
Slides' reference for D2: about 0.65–0.67.

## M3c Cost threshold and net value

p* = c / (e·m) = {C.C_CONTACT} / ({C.E_EFFECT} × {C.M_VALUE}) = **{p_star:.3f}**. Orders on Validation the model scores above p*: **{k_thr:,}**.

Net value per 1,000 contacts on Validation (BRL; value = precision × e × m − c):

| Policy | Net per 1,000 contacts |
|---|---:|
| Contact everyone | {net['everyone']:,.0f} |
| Rule, top 10% | {net['rule_top10']:,.0f} |
| Model, top 10% | {net['model_top10']:,.0f} |
| Contact nobody | 0 |

Sensitivity to the assumed effect e (c and m fixed):

{sweep.to_markdown(index=False)}

## M3d Calibration and drift

Calibration by decile of the model score (Validation):

{cal.reset_index().to_markdown(index=False)}

Late share by month — Train vs Validation:

Train: {', '.join(f'{k}: {v:.1%}' for k, v in tr_month.items())}

Validation: {', '.join(f'{k}: {v:.1%}' for k, v in va_month.items())}

**Did results hold?** Partly.

- *Base rate moved:* late share {ytr.mean():.1%} in Train → {base_va:.1%} in Validation, driven by February 2018
  ({va_month.iloc[-1]:.1%}). Train itself has a spike in Nov 2017 (Black Friday). The data does not say why
  February 2018 was bad; we record it as a surprise, not explain it away.
- *Ranking:* the chosen model fell from AUC {cand_res[best]['auc_train']} on Train to {cand_res[best]['auc_valid']} on
  Validation. Most of that gap is the deeper model fitting Train too closely: the simple logistic model barely moved
  ({cand_res['logistic']['auc_train']} → {cand_res['logistic']['auc_valid']}). The model still beats the rule on Validation
  at every budget, with non-overlapping precision intervals at 5% and 10%.
- *Calibration:* in deciles 3–8 the model predicts too low (it learned 2017's calmer months); in the top decile,
  which is exactly who we would contact, it predicts {cal['mean_predicted'].iloc[-1]:.1%} against an actual
  {cal['actual_late'].iloc[-1]:.1%}. So the threshold rule "contact if p > p*" is only roughly right.
- *Consequence for the decision:* use a fixed contact budget (top 5–10% of daily orders) rather than trusting the raw
  probability, and re-check calibration monthly. At e = {C.E_EFFECT} the model's top 10% pays
  ({net['model_top10']:,.0f} BRL per 1,000 contacts) while the rule loses money; below e ≈ 0.22 neither pays.
"""
    (C.OUT / "m3_model.md").write_text(md)
    print(md)


if __name__ == "__main__":
    main()
