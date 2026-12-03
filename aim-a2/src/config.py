"""All settings for the project live here, in one place.

When the real Case Card arrives, change only this file.
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = Path(os.environ.get("OLIST_RAW", ROOT / "data" / "raw"))         # unzipped Kaggle files go here (never edited)
OUT = Path(os.environ.get("OLIST_OUT", ROOT / "artifacts"))         # everything the code produces

# ---- Time split (same for every team, from the brief, Section 5) ----
TRAIN_END = "2018-01-01"             # Train: purchases before this date
VALID_END = "2018-03-01"             # Validation: 1 Jan - 28 Feb 2018
# Locked period (from 1 Mar 2018) is NEVER loaded before the Fresh Batch.

# ---- Case Card (PLACEHOLDER until the real card is known) ----
DECISION = "D2"                      # D1 win-back, D2 late warning, D3 care check-in
SLICE_NAME = "ALL"                   # e.g. "SP", "RJ", "MG_ES", "SOUTH", "REST"
SLICE_GROUPS = {
    "SP": ["SP"],
    "RJ": ["RJ"],
    "MG_ES": ["MG", "ES"],
    "SOUTH": ["PR", "SC", "RS"],
}
# Economics (placeholders, in BRL). Threshold p* = c / (e * m)
# D2: contact = proactive delay message + small store credit, sent at purchase.
# A "success" = a late order whose damage (bad review, support ticket, lost repeat margin) is prevented.
C_CONTACT = 2.5                      # BRL: R$2 credit + ~R$0.5 message cost (PLACEHOLDER)
M_VALUE = 40.0                       # BRL: cost of one unhappy late customer (PLACEHOLDER)
E_EFFECT = 0.25                      # share of that damage the message really prevents (ASSUMPTION, swept)
E_SWEEP = [0.10, 0.15, 0.20, 0.25, 0.35, 0.50]
MIN_MONTH_ORDERS = 500               # months thinner than this are dropped from Train (check 6)
MARKETER = "Olist customer-communications manager (CRM lead)"

RANDOM_SEED = 42


def slice_states(all_states):
    """Return the list of customer states in the slice."""
    if SLICE_NAME == "ALL":
        return sorted(all_states)
    if SLICE_NAME == "REST":
        named = {s for g in SLICE_GROUPS.values() for s in g}
        return sorted(set(all_states) - named)
    return SLICE_GROUPS[SLICE_NAME]
