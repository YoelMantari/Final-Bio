"""Evaluate precomputed model predictions against independent field observations.

This command never creates empirical observations.  It requires a populated
field CSV and a simulation CSV containing observation_id and replicated model
predictions produced for those same scenarios.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.field_validation import (  # noqa: E402
    load_field_observations,
    pair_observed_and_simulated,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--observations", type=Path, required=True)
    parser.add_argument("--simulations", type=Path, required=True)
    parser.add_argument("--paired-output", type=Path, default=Path("data/field_validation_pairs.csv"))
    parser.add_argument("--metrics-output", type=Path, default=Path("data/field_validation_metrics.json"))
    args = parser.parse_args()
    observations = load_field_observations(args.observations)
    simulations = pd.read_csv(args.simulations)
    paired, metrics = pair_observed_and_simulated(observations, simulations)
    args.paired_output.parent.mkdir(parents=True, exist_ok=True)
    args.metrics_output.parent.mkdir(parents=True, exist_ok=True)
    paired.to_csv(args.paired_output, index=False)
    args.metrics_output.write_text(json.dumps(metrics, indent=2, allow_nan=True), encoding="utf-8")
    print(json.dumps(metrics, indent=2, allow_nan=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
