#!/usr/bin/env bash
# Run from the repo root: ./run_pipeline.sh
set -e
python src/generate_data.py    # 1. synthetic, deliberately messy raw data
python src/analyse.py          # 2. SQL cleaning + Pandas analysis
python src/glm_model.py        # 3. Poisson + Gamma GLMs
python src/build_dashboard.py  # 4. dashboard/index.html
