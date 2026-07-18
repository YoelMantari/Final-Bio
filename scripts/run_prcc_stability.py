"""Estimate PRCC stability from the replicated, aggregated LHS results."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.lhs_sampling import DEFAULT_PARAMETER_RANGES  # noqa: E402
from src.stability import estimate_prcc_stability  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("data/aggregated_results.csv"))
    parser.add_argument("--output", type=Path, default=Path("data/prcc_stability.csv"))
    parser.add_argument("--resamples", type=int, default=50)
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()
    frame = pd.read_csv(args.input)
    parameters = [name for name in DEFAULT_PARAMETER_RANGES if name in frame]
    response = "pollination_success_percentage"
    result = estimate_prcc_stability(
        frame[parameters], frame[response], n_resamples=args.resamples, seed=args.seed
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(args.output, index=False)
    print(f"Estabilidad PRCC guardada en {args.output} ({len(result)} filas)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
