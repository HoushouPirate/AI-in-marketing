#!/usr/bin/env bash
# One command rebuilds everything from the raw Kaggle files in data/raw/ (offline).
set -euo pipefail
cd "$(dirname "$0")/src"
python3 build_orders.py
python3 checks.py
python3 data_card.py
python3 m2_profile.py
python3 m3_model.py
python3 m4_text.py
