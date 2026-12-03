"""M1a: write DATA_CARD.md from the downloaded files. Run after build_orders.py.

Fill DOWNLOAD_DATE and VERSION by hand from the Kaggle page when you download.
"""
import json
import config as C

DOWNLOAD_DATE = "2026-11-27"   # the day YOU downloaded the zip
VERSION = "Version 2 (126.19 MB); page says 'Updated 5 years ago', update frequency 'Never'"


def main():
    h = json.loads((C.OUT / "file_hashes.json").read_text())
    rows = "\n".join(f"| {f} | {h['rows'].get(f, '—'):,} | `{s}` |" if isinstance(h['rows'].get(f), int)
                     else f"| {f} | — | `{s}` |" for f, s in sorted(h["sha256"].items()))
    text = f"""# Data Card

| Field | Value |
|---|---|
| Dataset | Brazilian E-Commerce Public Dataset by Olist |
| URL | https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce |
| Licence (as shown on the Kaggle page) | CC BY-NC-SA 4.0 (Attribution-NonCommercial-ShareAlike 4.0), shown under 'License' on the Kaggle page, checked 2026-11-27 |
| Version | {VERSION} |
| Download date | {DOWNLOAD_DATE} |
| Period | Purchases Sep 2016 – Oct 2018 |
| Unit of our table | One delivered order (order_id) |
| Slice | {C.SLICE_NAME} |
| Split | Train < {C.TRAIN_END} · Validation to {C.VALID_END} · Locked after (sealed) |

## Files used (SHA-256)

| File | Rows | SHA-256 |
|---|---:|---|
{rows}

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
"""
    (C.ROOT / "DATA_CARD.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
