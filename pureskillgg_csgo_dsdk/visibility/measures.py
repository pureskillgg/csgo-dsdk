"""
"A line" and "on screen" from player_visibility, and their spans
"""

from typing import List, Sequence

import numpy as np
import pandas as pd

from ..errors import MissingColumns

CS2_TICK_RATE = 64

# The defaults are the settings csgo-ppp's player_visibility_notice uses and
# the sightline lab measured with: under 40 units of smoke on the line, and
# under 2 seconds of flash blindness left.
SMOKE_MAX = 40.0
BLIND_MAX = 2.0

ASPECTS = {"16:9": "is_in_fov_16_9", "4:3": "is_in_fov_4_3"}

VISIBILITY_MEASURES = ("is_line", "is_on_screen")

_PAIR = ("round", "viewer_id", "target_id")
_FIXED = ("viewer_id_fixed", "target_id_fixed")


def add_visibility_measures(
    df: pd.DataFrame,
    /,
    *,
    smoke_max: float = SMOKE_MAX,
    blind_max: float = BLIND_MAX,
    aspect: str = "16:9",
) -> pd.DataFrame:
    """Add is_line and is_on_screen to the player_visibility channel

    player_visibility stores layers, not verdicts. These are the two measures
    built from them, as the CSDS spec writes them:

        is_line      = smoke_distance.fillna(0) < smoke_max
        is_on_screen = is_line & is_in_fov_<aspect>
                       & (viewer_blind_seconds < blind_max)

    A null smoke_distance (the demo has no smoke data) counts as no smoke, a
    null viewer_blind_seconds as not blind, and a null is_in_fov as out of
    view. The columns are added to df in place, as bool, and df is returned.
    A pair with no row on a tick has neither: walls hide the target, or one
    of the two is dead.

    Keywords:
        df (dataframe): The player_visibility channel.
        smoke_max (number): Default value: 40
            Units of smoke on the line from which it no longer counts as a
            line. smoke_max=1 asks for under 1 unit, the sightline lab's
            strict setting.
        blind_max (number): Default value: 2
            Seconds of flash blindness left from which the viewer no longer
            counts as seeing.
        aspect (string): Default value: "16:9"
            The screen: "16:9" or "4:3".

    Returns:
        data (dataframe): df
    """
    if aspect not in ASPECTS:
        raise ValueError(f"aspect must be one of {', '.join(ASPECTS)}: {aspect!r}")
    fov = ASPECTS[aspect]
    _require(df, ["smoke_distance", fov, "viewer_blind_seconds"], "visibility measures")
    line = df["smoke_distance"].fillna(0).to_numpy(dtype=np.float64) < smoke_max
    df["is_line"] = line
    blind = df["viewer_blind_seconds"].fillna(0).to_numpy(dtype=np.float64)
    df["is_on_screen"] = line & _flags(df[fov]) & (blind < blind_max)
    return df


def visibility_spans(
    df: pd.DataFrame,
    /,
    *,
    measure: str = "is_on_screen",
    tick_rate: float = CS2_TICK_RATE,
) -> pd.DataFrame:
    """One row per unbroken stretch of ticks where a measure holds for a pair

    A span is a run of consecutive ticks in one round where the viewer has
    the measure on the target. It breaks at the first tick without it.

    Keywords:
        df (dataframe): The player_visibility channel, with the measure's
            column: add_visibility_measures adds is_line and is_on_screen.
            Any bool column works; a null in it counts as False.
        measure (string): Default value: "is_on_screen"
            The bool column to make spans of.
        tick_rate (number): Default value: 64
            Ticks a second, for duration.

    Returns:
        data (dataframe): one row per span, sorted by viewer_id, target_id,
            tick: round, viewer_id, target_id, tick (the first),
            end_tick (the last), duration (seconds, both ends counted),
            max_points_clear, is_head_clear (on any tick), and
            viewer_id_fixed and target_id_fixed when df has them. Where a
            human took over a bot, player_visibility holds a tick twice, once
            per fixed id; each gets its own spans. Without the fixed ids, the
            two rows of such a tick count once.
    """
    _require(
        df,
        list(_PAIR) + ["tick", measure, "points_clear", "is_head_clear"],
        "visibility spans",
    )
    if not pd.api.types.is_bool_dtype(df[measure]):
        raise TypeError(f"{measure} must be a bool column: it is {df[measure].dtype}")
    fixed = [c for c in _FIXED if c in df.columns]
    keys = list(_PAIR) + fixed
    rows = df.loc[_flags(df[measure]), keys + _VALUES]
    rows = rows.sort_values(keys + ["tick"], kind="stable")
    out_columns = _out_columns(fixed)
    if rows.empty:
        return pd.DataFrame(
            {c: pd.Series(dtype=t) for c, t in _types(df, out_columns).items()}
        )
    pair = rows.groupby(keys, dropna=False, sort=False).ngroup().to_numpy()
    tick = rows["tick"].to_numpy(dtype=np.int64)
    new = np.ones(len(rows), dtype=bool)
    # a tick twice (a bot taken over, with no fixed ids to tell them apart)
    # stays in its run
    new[1:] = (pair[1:] != pair[:-1]) | (tick[1:] - tick[:-1] > 1)
    run = np.cumsum(new)
    grouped = rows.assign(_run=run).groupby("_run", sort=False)
    spans = grouped.agg(
        **{k: (k, "first") for k in keys},
        tick=("tick", "min"),
        end_tick=("tick", "max"),
        max_points_clear=("points_clear", "max"),
        is_head_clear=("is_head_clear", "any"),
    ).reset_index(drop=True)
    spans["duration"] = (spans["end_tick"] - spans["tick"] + 1) / float(tick_rate)
    spans = spans.sort_values(["viewer_id", "target_id", "tick"], kind="stable")
    return spans.reset_index(drop=True)[out_columns]


_VALUES = ["tick", "points_clear", "is_head_clear"]


def _out_columns(fixed: List[str]) -> List[str]:
    return (
        list(_PAIR)
        + ["tick", "end_tick", "duration", "max_points_clear", "is_head_clear"]
        + fixed
    )


def _types(df: pd.DataFrame, columns: Sequence[str]) -> dict:
    types = {
        "end_tick": df["tick"].dtype,
        "duration": "float64",
        "max_points_clear": df["points_clear"].dtype,
        "is_head_clear": "bool",
    }
    return {
        c: types.get(c, df[c].dtype if c in df.columns else "int64") for c in columns
    }


def _flags(column: pd.Series) -> np.ndarray:
    """A bool column as a numpy array, a null as False."""
    return column.fillna(False).to_numpy(dtype=bool)


def _require(df: pd.DataFrame, columns: Sequence[str], what: str) -> None:
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise MissingColumns(f"Cannot compute {what}", columns=missing)
