# The Listening Desk — Assignment 2 "The Filling" (Olist, D2 late-delivery warning)

Solo submission, AI in Marketing, KBTU Business School, Autumn 2026.

**Decision (D2):** Every day, the Olist customer-communications manager decides which of the day's new orders get a
proactive "your parcel may be late" message with a small credit, for customers whose order is predicted to arrive late.

## Rebuild everything (one command, offline)
1. Download the Olist dataset from Kaggle yourself and unzip the 9 CSVs into `data/raw/` (raw files are not committed).
2. `pip install pandas scikit-learn openpyxl tabulate`
3. `bash run_all.sh`

## What is where
| Module | Files |
|---|---|
| M1 Data | `DATA_CARD.md`, `src/build_orders.py`, `artifacts/checks.md`, `artifacts/reconcile_log.md` |
| M2 Customers | `src/m2_profile.py`, `artifacts/profile.csv`, `artifacts/segments.csv`, `artifacts/m2_customers.md` |
| M3 Model vs rule | `src/m3_model.py`, `artifacts/metrics.json`, `artifacts/calibration.csv`, `artifacts/m3_model.md` |
| M4 Text | `labels/gold_set.csv` (after labelling), `src/m4_*.py`, `artifacts/themes.md` |
| Settings | `src/config.py` (split dates, slice, c, m, e — the only place to change assumptions) |

## Limits (read first)
- Case Card economics (c, m, e) and slice are placeholders until the official card is received.
- Train late rate 5.6% vs Validation 9.8%: results may not carry over to the Locked period.
- Reviews are Portuguese; labelling used a translation tool for reading where needed.
- The Locked period (from 1 Mar 2018) is written to a sealed file and never read before the Fresh Batch.

Data: Olist, CC BY-NC-SA 4.0, non-commercial coursework use, attribution to Olist.
