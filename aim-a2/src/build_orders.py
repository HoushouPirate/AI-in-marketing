"""M1: build one table with one row per delivered order.

Run:  python src/build_orders.py
Reads the raw Kaggle CSVs in data/raw/ (never changes them) and writes:
  artifacts/orders.csv.gz          Train + Validation rows (what the analysis uses)
  artifacts/orders_locked.csv.gz   Locked-period rows, sealed (only the row count is printed)
  artifacts/reconcile_log.md       row counts before and after every step
"""
import hashlib
import json
from datetime import date

import numpy as np
import pandas as pd

import config as C

FILES = {
    "customers": "olist_customers_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "translation": "product_category_name_translation.csv",
    "geolocation": "olist_geolocation_dataset.csv",
}

log = []


def note(step, n_before, n_after, why):
    log.append((step, n_before, n_after, n_after - n_before, why))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load():
    d = {k: pd.read_csv(C.RAW / v) for k, v in FILES.items() if k != "geolocation"}
    hashes = {v: sha256(C.RAW / v) for v in FILES.values() if (C.RAW / v).exists()}
    rows = {v: int(len(d[k])) for k, v in FILES.items() if k in d}
    (C.OUT / "file_hashes.json").write_text(json.dumps({"sha256": hashes, "rows": rows}, indent=2))
    return d


def build(d):
    o = d["orders"].copy()
    for col in ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
                "order_delivered_customer_date", "order_estimated_delivery_date"]:
        o[col] = pd.to_datetime(o[col])
    n0 = len(o)
    o = o[o["order_status"] == "delivered"]
    note("orders: keep status = delivered", n0, len(o), "the unit is a delivered order")

    # customers: one row per customer_id, so this join must not change the count
    n = len(o)
    o = o.merge(d["customers"], on="customer_id", how="left", validate="one_to_one")
    note("join customers (customer_id)", n, len(o), "1:1, count must not change")

    # items: several rows per order -> aggregate FIRST, then join
    it = d["items"].merge(d["products"], on="product_id", how="left")
    it = it.merge(d["translation"], on="product_category_name", how="left")
    it = it.merge(d["sellers"][["seller_id", "seller_state", "seller_zip_code_prefix"]], on="seller_id", how="left")
    it = it.sort_values(["order_id", "price"], ascending=[True, False])
    agg = it.groupby("order_id").agg(
        n_items=("order_item_id", "count"),
        price=("price", "sum"),
        freight=("freight_value", "sum"),
        weight_g=("product_weight_g", "sum"),
        n_sellers=("seller_id", "nunique"),
        category_en=("product_category_name_english", "first"),   # category of the priciest item
        category_pt=("product_category_name", "first"),
        seller_state=("seller_state", "first"),
        seller_id=("seller_id", "first"),
        seller_zip=("seller_zip_code_prefix", "first"),
        n_categories=("product_category_name", "nunique"),
    ).reset_index()
    note("items aggregated to one row per order", len(d["items"]), len(agg),
         "items has one row per product in an order; summed so joins do not multiply rows")
    n = len(o)
    o = o.merge(agg, on="order_id", how="left", validate="one_to_one")
    note("join items (order_id)", n, len(o), "1:1 after aggregation")

    # payments: several rows per order -> aggregate
    p = d["payments"].sort_values(["order_id", "payment_value"], ascending=[True, False])
    pagg = p.groupby("order_id").agg(
        payment_value=("payment_value", "sum"),
        payment_type=("payment_type", "first"),            # main payment type by value
        installments=("payment_installments", "max"),
        n_payments=("payment_sequential", "count"),
    ).reset_index()
    note("payments aggregated to one row per order", len(p), len(pagg), "vouchers and split payments")
    n = len(o)
    o = o.merge(pagg, on="order_id", how="left", validate="one_to_one")
    note("join payments (order_id)", n, len(o), "1:1 after aggregation")

    # reviews: a few orders have more than one review -> keep the latest one (check 2)
    r = d["reviews"].copy()
    r["review_creation_date"] = pd.to_datetime(r["review_creation_date"])
    r["review_answer_timestamp"] = pd.to_datetime(r["review_answer_timestamp"])
    r = r.sort_values(["order_id", "review_creation_date", "review_answer_timestamp"])
    n_r = len(r)
    r = r.drop_duplicates("order_id", keep="last")
    note("reviews: keep latest review per order", n_r, len(r), "rule for orders with >1 review (check 2)")
    r = r[["order_id", "review_id", "review_score", "review_comment_title",
           "review_comment_message", "review_creation_date"]]
    n = len(o)
    o = o.merge(r, on="order_id", how="left", validate="one_to_one")
    note("join reviews (order_id)", n, len(o), "1:1 after the rule above")

    # derived columns
    o["promised_days"] = (o["order_estimated_delivery_date"] - o["order_purchase_timestamp"]).dt.total_seconds() / 86400
    o["lateness_days"] = (o["order_delivered_customer_date"] - o["order_estimated_delivery_date"]).dt.total_seconds() / 86400
    o["is_late"] = (o["order_delivered_customer_date"].dt.normalize()
                    > o["order_estimated_delivery_date"].dt.normalize()).astype("Int64")
    o.loc[o["order_delivered_customer_date"].isna(), "is_late"] = pd.NA
    o["has_text"] = o["review_comment_message"].fillna("").str.strip().ne("")
    o["is_bad_review"] = (o["review_score"] <= 2).astype("Int64")
    o.loc[o["review_score"].isna(), "is_bad_review"] = pd.NA

    t = o["order_purchase_timestamp"]
    o["split"] = np.where(t < C.TRAIN_END, "train", np.where(t < C.VALID_END, "valid", "locked"))

    # slice
    n = len(o)
    states = C.slice_states(o["customer_state"].dropna().unique())
    o = o[o["customer_state"].isin(states)]
    note(f"slice = {C.SLICE_NAME}", n, len(o), f"customer_state in {states}")
    return o


def main():
    C.OUT.mkdir(exist_ok=True)
    d = load()
    o = build(d)
    keep = [
        "order_id", "customer_id", "customer_unique_id", "customer_state", "customer_city",
        "customer_zip_code_prefix", "seller_zip", "n_categories",
        "order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
        "order_delivered_customer_date", "order_estimated_delivery_date",
        "price", "freight", "n_items", "weight_g", "n_sellers", "category_en", "category_pt",
        "seller_id", "seller_state", "payment_type", "payment_value", "installments", "n_payments",
        "promised_days", "lateness_days", "is_late",
        "review_id", "review_score", "review_comment_title", "review_comment_message",
        "review_creation_date", "has_text", "is_bad_review", "split",
    ]
    o = o[keep]
    tv = o[o["split"] != "locked"]
    locked = o[o["split"] == "locked"]
    tv.to_csv(C.OUT / "orders.csv.gz", index=False)
    locked.to_csv(C.OUT / "orders_locked.csv.gz", index=False)   # sealed: not read before the Fresh Batch

    lines = [f"# Reconcile log\n\nBuilt {date.today()} by `python src/build_orders.py` from raw Kaggle files.\n",
             "| Step | Rows before | Rows after | Change | Why |", "|---|---:|---:|---:|---|"]
    lines += [f"| {s} | {a:,} | {b:,} | {c:+,} | {w} |" for s, a, b, c, w in log]
    lines += ["", f"Slice total (all dates): **{len(o):,}** delivered orders. "
              f"Train {int((o.split=='train').sum()):,} · Validation {int((o.split=='valid').sum()):,} · "
              f"Locked {len(locked):,} (sealed, count only).",
              "Reference from the Week 12 slides: 96,478 delivered orders overall."]
    (C.OUT / "reconcile_log.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
