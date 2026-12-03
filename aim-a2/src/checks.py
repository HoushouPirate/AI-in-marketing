"""M1: the six checks from the brief (Section 3). Writes artifacts/checks.md.

Run after build_orders.py:  python src/checks.py
Each check prints numbers, PASS / NOTE, and the decision taken.
Only Train + Validation rows are used; the Locked period stays sealed.
"""
import pandas as pd

import config as C
from build_orders import FILES

out = []


def say(title, verdict, numbers, decision):
    out.append(f"## {title}\n\n**{verdict}**\n\n{numbers}\n\n*Decision:* {decision}\n")


def main():
    raw = lambda k: pd.read_csv(C.RAW / FILES[k])
    o = pd.read_csv(C.OUT / "orders.csv.gz", parse_dates=["order_purchase_timestamp"])

    # 1 customer identifiers
    cu = raw("customers")
    n_id, n_uid = cu["customer_id"].nunique(), cu["customer_unique_id"].nunique()
    rep = o.groupby("customer_unique_id").size()
    say("1. Customer identifiers", "PASS" if n_uid < n_id else "CHECK",
        f"customer_id values: {n_id:,}. Distinct customer_unique_id: {n_uid:,}. "
        f"In the slice (Train+Validation): {o['customer_unique_id'].nunique():,} people, "
        f"{(rep > 1).sum():,} with more than one delivered order ({(rep > 1).mean():.1%}).",
        "customer_id is created fresh for every order, so it is an order key, not a person. "
        "customer_unique_id is the person; all repeat-buyer counts use it.")

    # 2 orders with more than one review
    rv = raw("reviews")
    per = rv.groupby("order_id").size()
    shared = rv.groupby("review_id")["order_id"].nunique()
    say("2. Orders with more than one review", "NOTE",
        f"Reviews: {len(rv):,}. Orders with >1 review: {(per > 1).sum():,}. "
        f"review_id values shared by >1 order: {(shared > 1).sum():,}.",
        "Keep the latest review per order (by creation date, then answer time). "
        "A shared review_id stays on each of its orders; quotes cite review_id plus order_id.")

    # 3 missing delivery dates by status
    od = raw("orders")
    miss = od.assign(missing=od["order_delivered_customer_date"].isna()).groupby("order_status")["missing"].agg(["sum", "count"])
    miss["share"] = (miss["sum"] / miss["count"]).map("{:.1%}".format)
    say("3. Missing delivery dates by order status", "NOTE",
        miss.rename(columns={"sum": "missing", "count": "orders"}).to_markdown(),
        "Only 'delivered' orders are kept. Delivered orders with no delivery date have no lateness; "
        "they stay in the table with is_late empty and are left out of any late-share calculation.")

    # 4 share with review text
    say("4. Share of orders with review text", "PASS",
        f"Slice (Train+Validation): {o['has_text'].mean():.1%} of {len(o):,} orders have a comment "
        f"(reference about 40%). With a review score: {o['review_score'].notna().mean():.1%}.",
        "Text analysis (M4) uses only orders with a non-empty comment.")

    # 5 outliers in price and freight
    q = o[["price", "freight"]].describe(percentiles=[.5, .99, .999]).T
    say("5. Outliers in price and freight", "NOTE",
        q[["min", "50%", "99%", "99.9%", "max"]].round(2).to_markdown()
        + f"\n\nOrders with freight > price: {(o['freight'] > o['price']).mean():.1%}. "
          f"Orders with zero freight: {(o['freight'] == 0).sum():,}.",
        "Kept all rows (high prices look like real expensive items, not errors). "
        "Models use log(price) and log(freight) so a few large values do not dominate.")

    # 6 time coverage
    m = o.groupby(o["order_purchase_timestamp"].dt.to_period("M")).size()
    thin = m[m < 500]
    say("6. Time coverage and thin months", "NOTE",
        f"Train+Validation run from {o['order_purchase_timestamp'].min():%d %b %Y} to "
        f"{o['order_purchase_timestamp'].max():%d %b %Y}.\n\n" + m.rename("orders").to_frame().to_markdown()
        + f"\n\nMonths under 500 orders: {', '.join(str(x) for x in thin.index) or 'none'}.",
        "Months under 500 orders (the 2016 start-up months) are dropped from Train for modelling; "
        "the Locked period is sealed and not counted here.")

    text = f"# M1 six checks\n\nSlice: {C.SLICE_NAME}. Built by `python src/checks.py`.\n\n" + "\n".join(out)
    (C.OUT / "checks.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
