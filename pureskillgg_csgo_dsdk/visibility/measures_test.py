# pylint: disable=missing-docstring

import numpy as np
import pandas as pd
import pytest

from ..errors import MissingColumns
from .measures import add_visibility_measures, visibility_spans


def rows(ticks, **cols):
    """player_visibility rows for viewer 1 and target 2 in round 3."""
    n = len(ticks)
    base = {
        "round": [3] * n,
        "tick": ticks,
        "viewer_id": [1] * n,
        "target_id": [2] * n,
        "points_clear": [9] * n,
        "is_head_clear": [True] * n,
        "smoke_distance": [0.0] * n,
        "is_in_fov_4_3": [True] * n,
        "is_in_fov_16_9": [True] * n,
        "viewer_blind_seconds": [0.0] * n,
    }
    base.update(cols)
    return pd.DataFrame(base)


def test_the_measures_follow_the_spec_formulas():
    df = rows(
        [10, 11, 12, 13, 14],
        smoke_distance=[0.0, np.nan, 39.9, 40.0, 0.0],
        is_in_fov_16_9=[True, True, True, True, False],
        is_in_fov_4_3=[False, True, True, True, False],
        viewer_blind_seconds=[2.0, 0.0, 1.9, 0.0, 0.0],
    )
    out = add_visibility_measures(df)
    assert out is df
    assert df.is_line.tolist() == [True, True, True, False, True]
    assert df.is_on_screen.tolist() == [False, True, True, False, False]
    add_visibility_measures(df, smoke_max=1.0, blind_max=3.0, aspect="4:3")
    assert df.is_line.tolist() == [True, True, False, False, True]
    assert df.is_on_screen.tolist() == [False, True, False, False, False]


def test_a_bad_aspect_or_a_missing_column_says_so():
    with pytest.raises(ValueError):
        add_visibility_measures(rows([1]), aspect="21:9")
    with pytest.raises(MissingColumns) as err:
        add_visibility_measures(rows([1]).drop(columns=["viewer_blind_seconds"]))
    assert err.value.columns == ["viewer_blind_seconds"]


def test_spans_break_at_a_gap_and_at_the_measure():
    df = rows(
        [10, 11, 12, 14, 15, 16],
        points_clear=[3, 7, 5, 2, 2, 9],
        is_head_clear=[False, False, True, False, False, False],
        viewer_blind_seconds=[0.0, 0.0, 0.0, 0.0, 0.0, 5.0],
    )
    spans = visibility_spans(add_visibility_measures(df))
    assert spans[["tick", "end_tick", "max_points_clear"]].values.tolist() == [
        [10, 12, 7],
        [14, 15, 2],
    ]
    assert spans.is_head_clear.tolist() == [True, False]
    assert spans.duration.tolist() == pytest.approx([3 / 64, 2 / 64])
    lines = visibility_spans(df, measure="is_line", tick_rate=128)
    assert lines[["tick", "end_tick"]].values.tolist() == [[10, 12], [14, 16]]
    assert lines.duration.tolist() == pytest.approx([3 / 128, 3 / 128])


def test_spans_keep_pairs_rounds_and_fixed_ids_apart():
    a = rows([10, 11])
    b = rows([12, 13], viewer_id=[5, 5])  # another viewer, the next ticks
    c = rows([12, 13], round=[4, 4])  # the same pair, the next round
    df = pd.concat([a, b, c], ignore_index=True)
    df["viewer_id_fixed"] = pd.array([11, 11, 55, 55, 11, 11], dtype="Int64")
    df["target_id_fixed"] = pd.array([22, 22, 22, 22, pd.NA, pd.NA], dtype="Int64")
    # a human took over the target's bot on tick 11: the tick is there twice
    twin = df.iloc[[1]].assign(target_id_fixed=pd.array([23], dtype="Int64"))
    df = pd.concat([df, twin], ignore_index=True)
    spans = visibility_spans(add_visibility_measures(df))
    got = spans[["round", "viewer_id", "tick", "end_tick"]].values.tolist()
    assert got == [[3, 1, 10, 11], [3, 1, 11, 11], [4, 1, 12, 13], [3, 5, 12, 13]]
    assert spans.target_id_fixed.astype("Int64").tolist()[:2] == [22, 23]
    assert pd.isna(spans.target_id_fixed.iloc[2])


def test_no_rows_no_spans():
    spans = visibility_spans(add_visibility_measures(rows([])))
    assert spans.empty
    assert list(spans.columns) == [
        "round",
        "viewer_id",
        "target_id",
        "tick",
        "end_tick",
        "duration",
        "max_points_clear",
        "is_head_clear",
    ]
