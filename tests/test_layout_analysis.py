import pandas as pd
import pytest

from src.layout_analysis import analyze_paired_layouts


def test_paired_layout_analysis_recovers_known_difference() -> None:
    frame = pd.DataFrame(
        {
            "seed_block": [0, 1, 2, 3, 0, 1, 2, 3],
            "layout": ["a"] * 4 + ["b"] * 4,
            "pollination_success_percentage": [50, 52, 48, 51, 30, 31, 29, 30],
        }
    )
    result = analyze_paired_layouts(frame).iloc[0]
    assert result["n_blocks"] == 4
    assert result["mean_difference_percentage_points"] == pytest.approx(20.25)
    assert result["ci_lower"] > 0
    assert result["significant"]


def test_paired_layout_analysis_requires_blocks() -> None:
    with pytest.raises(ValueError, match="Faltan columnas"):
        analyze_paired_layouts(pd.DataFrame({"layout": ["a"]}))
