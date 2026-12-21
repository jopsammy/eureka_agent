#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Defect #2 fix: reindex windows by *workload windows*.

The W45 audit found 15 zero-writestep ("empty") windows in the S2 pool were
silently filtered out when only rows with a ``tool_event`` were joined. That
leaves holes in ``window_index`` (the audit saw gap2 x2 / gap3 x4), so the old
``d_w = w_f - w_safe`` distance is inflated: two adjacent *working* windows can
be 2..4 index units apart purely because empty windows were dropped.

Fix: reindex each session by the ordinal of *windows that carry workload*
(non-empty windows). Empty windows contribute **zero distance**; two adjacent
working windows are always distance 1 regardless of how many empty windows sat
between them.

This is a pure transform; it does not change how many work points exist, only the
window distance the coverage / loss machinery sees.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence


@dataclass(frozen=True)
class WindowMeta:
    """One window's structural metadata (from the pooled/window-key record)."""

    session_id: str
    window_index: int
    is_empty: bool  # True == 0 write steps (no workload)

    @property
    def has_workload(self) -> bool:
        return not self.is_empty


def workload_reindex(
    windows: Sequence[WindowMeta],
) -> dict[int, int]:
    """Map ``original_window_index -> workload_window_index`` for one session.

    Only non-empty windows receive a *strict* ordinal. Empty windows are
    assigned the ordinal of the next workload window boundary they precede, but
    since distance is computed between non-empty windows only, empty windows
    contribute zero distance by construction.

    Rule (0-based workload ordinal over non-empty windows, sorted by original
    window_index):
        * non-empty window  -> ordinal i, then i += 1
        * empty window      -> current i  (collapses; never adds distance)
    """
    ordered = sorted(windows, key=lambda w: w.window_index)
    mapping: dict[int, int] = {}
    i = 0
    for w in ordered:
        if w.has_workload:
            mapping[w.window_index] = i
            i += 1
        else:
            # Empty windows collapse onto the current workload boundary.
            mapping[w.window_index] = i
    return mapping


def window_distance_old(a_index: int, b_index: int) -> int:
    """Old distance: raw ``window_index`` difference (gaps count)."""
    return abs(a_index - b_index)


def window_distance_new(
    a_index: int, b_index: int, reindex_map: Mapping[int, int]
) -> int:
    """New distance: workload-ordinal difference (empty windows = 0 distance)."""
    if a_index not in reindex_map or b_index not in reindex_map:
        raise KeyError(
            "window index missing from reindex map: %r / %r"
            % (a_index, b_index)
        )
    return abs(reindex_map[a_index] - reindex_map[b_index])


def reindex_points(points: Sequence, reindex_map: Mapping[int, int]) -> list:
    """Return copies of points with ``window_index`` replaced by its workload ordinal.

    Works on any object exposing ``window_index`` (``loss_metric.Point`` or a
    duck-typed stand-in). Uses ``dataclasses.replace`` when available, else
    shallow copy.
    """
    import copy
    import dataclasses

    out = []
    for p in points:
        new_wi = reindex_map.get(p.window_index)
        if new_wi is None:
            raise KeyError(
                "point window_index %r not present in reindex map"
                % (p.window_index,)
            )
        if dataclasses.is_dataclass(p):
            out.append(dataclasses.replace(p, window_index=new_wi))
        else:
            q = copy.copy(p)
            q.window_index = new_wi
            out.append(q)
    return out


def gap_report(windows: Sequence[WindowMeta]) -> dict:
    """Describe the window-index gaps contributed by empty windows."""
    ordered = sorted(windows, key=lambda w: w.window_index)
    non_empty = [w.window_index for w in ordered if w.has_workload]
    empty = [w.window_index for w in ordered if w.is_empty]
    gaps = []
    for a, b in zip(non_empty, non_empty[1:]):
        if b - a > 1:
            gaps.append({"from": a, "to": b, "raw_gap": b - a, "empty_between": b - a - 1})
    remap = workload_reindex(windows)
    return {
        "n_windows_total": len(ordered),
        "n_non_empty": len(non_empty),
        "n_empty": len(empty),
        "empty_window_indices": empty,
        "non_empty_window_indices": non_empty,
        "gaps": gaps,
        "reindex_map": remap,
        # after reindex the working windows are contiguous 0..n_non_empty-1
        "max_new_distance_between_adjacent_working": 1 if len(non_empty) >= 2 else 0,
    }
