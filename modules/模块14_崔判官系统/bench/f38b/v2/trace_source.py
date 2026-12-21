#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Loaders turning the real f38-b traces into one small session model.

Read-only. Supports two real trace families the W45/W46 audit used:

  * **W15 pooled** (``evidence/tasks/f38/f38b_w15_calib_*/pooled_windows.jsonl`` +
    per-run ``step_trace.jsonl``). This is the exact canvas behind the W45/W31
    old numbers (35 S2 windows / 10 sessions / 15 empty windows).
  * **W40b arms** (``evidence/tasks/f38/f38b_w40b_arms_*/window_keys.jsonl`` +
    per-case ``step_trace.jsonl``). ``window_keys.jsonl`` carries the *full*
    window set including ``empty_class`` windows, which the pooled step traces
    drop — useful to exercise the reindex fix directly.

We deliberately keep the model tiny: per session, an ordered set of windows
(original ``window_index`` + empty flag) and the recorded ``tool_event`` write
steps (``seq``, ``bytes_logical``). ``seq`` is contiguous per write inside a
session on these traces, so write-step distance == ``seq`` difference.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Iterable

from . import crash_model, loss_metric, reindex


# ---------------------------------------------------------------------------
# Model
# ---------------------------------------------------------------------------


@dataclass
class WindowInfo:
    window_index: int
    is_empty: bool


@dataclass
class Session:
    session_id: str
    windows: dict[int, WindowInfo] = field(default_factory=dict)
    steps: dict[int, list[loss_metric.Point]] = field(default_factory=dict)

    def ordered_window_indices(self) -> list[int]:
        return sorted(self.windows)

    def working_window_indices(self) -> list[int]:
        return sorted(w for w, info in self.windows.items() if not info.is_empty)

    def all_points(self) -> list[loss_metric.Point]:
        pts: list[loss_metric.Point] = []
        for wi in self.ordered_window_indices():
            pts.extend(self.steps.get(wi, []))
        return sorted(pts, key=lambda p: (p.window_index, p.seq))

    def points_in_working_windows(self) -> list[loss_metric.Point]:
        return [
            p for p in self.all_points() if not self.windows[p.window_index].is_empty
        ]

    def window_meta(self) -> list[reindex.WindowMeta]:
        return [
            reindex.WindowMeta(self.session_id, w, self.windows[w].is_empty)
            for w in self.ordered_window_indices()
        ]

    def reindex_map(self) -> dict[int, int]:
        return reindex.workload_reindex(self.window_meta())

    def features(self) -> list[crash_model.StepFeature]:
        """Build observable step features for this session (no truth labels)."""
        pts = self.points_in_working_windows()
        if not pts:
            return []
        max_bytes = max((p.bytes_logical for p in pts), default=0) or 1
        # group by window for position / run detection
        by_win: dict[int, list[loss_metric.Point]] = {}
        for p in pts:
            by_win.setdefault(p.window_index, []).append(p)
        # large-write flag per step (bytes_norm >= 0.5), then run indicator
        large: dict[int, bool] = {}
        for p in pts:
            large[id(p)] = (p.bytes_logical / float(max_bytes)) >= 0.5
        feats: list[crash_model.StepFeature] = []
        for wi in sorted(by_win):
            steps = sorted(by_win[wi], key=lambda x: x.seq)
            size = len(steps)
            for pos, p in enumerate(steps):
                bn = p.bytes_logical / float(max_bytes)
                # run indicator: inside a run of >= 2 consecutive large writes
                run = 0.0
                left = large[id(p)] and pos > 0 and large[id(steps[pos - 1])]
                right = large[id(p)] and pos + 1 < size and large[id(steps[pos + 1])]
                if large[id(p)] and (left or right):
                    run = 1.0
                feats.append(
                    crash_model.StepFeature(
                        session_id=self.session_id,
                        window_index=wi,
                        seq=p.seq,
                        pos_in_window=pos,
                        window_size=size,
                        bytes_logical=p.bytes_logical,
                        bytes_norm=bn,
                        big_run_indicator=run,
                    )
                )
        return feats


@dataclass
class Dataset:
    name: str
    sessions: dict[str, Session] = field(default_factory=dict)
    provenance: dict = field(default_factory=dict)

    def canvas_points(self) -> list[loss_metric.Point]:
        pts = []
        for s in self.sessions.values():
            pts.extend(s.points_in_working_windows())
        return pts

    def n_windows(self) -> int:
        return sum(len(s.windows) for s in self.sessions.values())

    def n_working_windows(self) -> int:
        return sum(len(s.working_window_indices()) for s in self.sessions.values())

    def n_empty_windows(self) -> int:
        return sum(1 for s in self.sessions.values() for w in s.windows.values() if w.is_empty)


# ---------------------------------------------------------------------------
# Builders
# ---------------------------------------------------------------------------


def _read_jsonl(path: str) -> list[dict]:
    if not os.path.isfile(path):
        return []
    out = []
    with open(path, "r", encoding="utf-8-sig") as fh:
        for line in fh:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def _build_dataset(
    name: str,
    window_specs: Iterable[tuple[str, int, bool]],
    step_rows: Iterable[dict],
    provenance: dict,
) -> Dataset:
    ds = Dataset(name=name, provenance=provenance)
    for sid, wi, is_empty in window_specs:
        s = ds.sessions.setdefault(sid, Session(sid))
        # If a window is seen both empty and non-empty, non-empty wins.
        prev = s.windows.get(wi)
        if prev is None or (prev.is_empty and not is_empty):
            s.windows[wi] = WindowInfo(wi, is_empty)
        s.steps.setdefault(wi, [])
    for r in step_rows:
        sid = str(r.get("session_id"))
        wi = int(r.get("window_index", -1))
        if r.get("decision_event") != "tool_event":
            continue
        seq = int(r.get("step.seq", -1))
        if seq < 0 or wi < 0:
            continue
        s = ds.sessions.setdefault(sid, Session(sid))
        s.windows.setdefault(wi, WindowInfo(wi, False))
        s.steps.setdefault(wi, []).append(
            loss_metric.Point(sid, wi, seq, int(r.get("bytes_logical", 0) or 0))
        )
    # dedupe points per window (same seq could appear twice)
    for s in ds.sessions.values():
        for wi, pts in list(s.steps.items()):
            seen = {}
            for p in pts:
                seen[(p.session_id, p.window_index, p.seq)] = p
            s.steps[wi] = sorted(seen.values(), key=lambda p: p.seq)
    return ds


# ---------------------------------------------------------------------------
# Public loaders
# ---------------------------------------------------------------------------


def load_w15_pooled(base: str, arm: str = "S2") -> Dataset:
    """Load the W15 pooled canvas (default S2 arm) with full empty-window set.

    ``base`` = ``.../evidence/tasks/f38``; the pooled file is discovered under
    ``f38b_w15_calib_*``.
    """
    pooled_path = None
    for d in os.listdir(base):
        if d.startswith("f38b_w15_calib"):
            cand = os.path.join(base, d, "pooled_windows.jsonl")
            if os.path.isfile(cand):
                pooled_path = cand
                break
    if pooled_path is None:
        raise FileNotFoundError("could not find f38b_w15_calib_*/pooled_windows.jsonl under %r" % base)

    pool = _read_jsonl(pooled_path)
    cache: dict[tuple[str, str], list[dict]] = {}

    def steps_of(source_run: str, case: str) -> list[dict]:
        key = (source_run, case)
        if key not in cache:
            cache[key] = _read_jsonl(os.path.join(base, source_run, case, "step_trace.jsonl"))
        return cache[key]

    window_specs: list[tuple[str, int, bool]] = []
    step_rows: list[dict] = []
    seen_windows: set[tuple[str, int]] = set()
    n_pool_rows = 0
    n_matched = 0
    for w in pool:
        if w.get("arm") != arm:
            continue
        n_pool_rows += 1
        sid = str(w["session"])
        wi = int(w["window"])
        is_empty = bool(w.get("is_empty_window"))
        if (sid, wi) in seen_windows:
            continue
        seen_windows.add((sid, wi))
        window_specs.append((sid, wi, is_empty))
        recs = steps_of(w["source_run"], w["case"])
        sel = [
            r
            for r in recs
            if str(r.get("session_id")) == sid and int(r.get("window_index", -1)) == wi
        ]
        if sel:
            n_matched += 1
        step_rows.extend(sel)

    prov = {
        "family": "w15_pooled",
        "pooled_path": pooled_path,
        "arm": arm,
        "pool_rows": n_pool_rows,
        "windows_matched_with_steps": n_matched,
    }
    return _build_dataset("W15_%s" % arm, window_specs, step_rows, prov)


def load_w40b(base: str, arm_label: str) -> Dataset:
    """Load one W40b arm family (e.g. ``S2k3`` or ``S3``) from window_keys + traces.

    ``base`` = ``.../evidence/tasks/f38``; discovers ``f38b_w40b_arms_*``.
    """
    root = None
    for d in os.listdir(base):
        if d.startswith("f38b_w40b_arms"):
            cand = os.path.join(base, d, "window_keys.jsonl")
            if os.path.isfile(cand):
                root = os.path.join(base, d)
                break
    if root is None:
        raise FileNotFoundError("could not find f38b_w40b_arms_*/window_keys.jsonl under %r" % base)

    wk = _read_jsonl(os.path.join(root, "window_keys.jsonl"))
    window_specs: list[tuple[str, int, bool]] = []
    wanted_sessions: set[str] = set()
    for w in wk:
        if w.get("arm") != arm_label:
            continue
        parts = w["window_key"].split("|")
        sid = parts[1]
        wi = int(parts[2])
        is_empty = w.get("empty_class") == "empty"
        window_specs.append((sid, wi, is_empty))
        wanted_sessions.add(sid)

    # Scan direct child dirs for step_trace.jsonl (step traces are per case).
    step_rows: list[dict] = []
    trace_files = []
    for d in os.listdir(root):
        p = os.path.join(root, d, "step_trace.jsonl")
        if os.path.isfile(p):
            trace_files.append(p)
    for p in trace_files:
        for r in _read_jsonl(p):
            if str(r.get("session_id")) in wanted_sessions:
                step_rows.append(r)

    prov = {
        "family": "w40b_arms",
        "root": root,
        "arm_label": arm_label,
        "trace_files": [os.path.relpath(p, root) for p in trace_files],
    }
    return _build_dataset("W40b_%s" % arm_label, window_specs, step_rows, prov)


def discover_w40b_arms(base: str) -> list[str]:
    """Return the arm labels present in the W40b window_keys file."""
    for d in os.listdir(base):
        if d.startswith("f38b_w40b_arms"):
            cand = os.path.join(base, d, "window_keys.jsonl")
            if os.path.isfile(cand):
                labels = sorted({w["arm"] for w in _read_jsonl(cand)})
                return labels
    return []
