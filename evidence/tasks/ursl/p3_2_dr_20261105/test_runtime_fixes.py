# -*- coding: utf-8 -*-
"""Focused regression for the two P0 blockers found by the P3.2 DR drill.

Run explicitly (not part of the default ``tests/`` collection)::

    python -m pytest test_reports/ursl/p3_2_dr_20261105/test_runtime_fixes.py -q
"""

from __future__ import annotations

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(_HERE)))
_MODULES_ROOT = os.path.join(_REPO_ROOT, "modules")
_MODULE14_ROOT = os.path.join(_MODULES_ROOT, "模块14_崔判官系统")
for _path in (_HERE, _MODULE14_ROOT, _MODULES_ROOT):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from cui.api import create_runtime  # noqa: E402
import drill  # noqa: E402


def _runtime(path, label: str = "t"):
    worktree = os.path.join(path, "worktree")
    data_dir = os.path.join(path, "data")
    os.makedirs(worktree, exist_ok=True)
    os.makedirs(data_dir, exist_ok=True)
    runtime = create_runtime(
        workspace=worktree,
        data_dir=data_dir,
        backend="fs",
        workspace_id=f"dr-{label}",
    )
    return runtime, worktree, data_dir


def test_fresh_fs_lock_is_not_cancelled(tmp_path) -> None:
    """DR-F1: an absent ``preempt.json`` is not a wildcard cancellation."""

    runtime, _worktree, _data_dir = _runtime(str(tmp_path), "lock")
    try:
        assert runtime.cancel_requested() is False
        assert runtime.write_locked is False
        runtime.request_cancel("*")
        assert runtime.cancel_requested() is True
    finally:
        runtime.close()


def test_reverse_delta_replay_keeps_checkpoint_identity(tmp_path) -> None:
    """DR-F2: fresh-process replay keys reverse deltas by checkpoint seq."""

    runtime, worktree, data_dir = _runtime(str(tmp_path), "replay")
    try:
        v1 = b"v1\n"
        v2 = b"v2\n"
        drill._write_file(worktree, "svc/a.txt", v1)
        drill._ingest(runtime, 1, "svc/a.txt", v1, op="add")
        cp1 = runtime.checkpoint(trigger_id="c1", coverage="complete")
        drill._write_file(worktree, "svc/a.txt", v2)
        drill._ingest(runtime, 2, "svc/a.txt", v2, op="change", before=v1)
        cp2 = runtime.checkpoint(trigger_id="c2", coverage="complete")
    finally:
        runtime.close()

    reopened = create_runtime(
        workspace=worktree,
        data_dir=data_dir,
        backend="fs",
        workspace_id="dr-replay",
    )
    try:
        reverse_head = reopened.reverse_deltas_for(cp2.root, cp2.seq)
        assert reverse_head, "head reverse delta lost after replay"
        cumulative, post = reopened.reverse_deltas_at_target(cp1.root, cp1.seq)
        assert cumulative, "cumulative reverse delta lost after replay"
        assert post.get("svc/a.txt")
    finally:
        reopened.close()


def test_scenario_a_bad_model_passes() -> None:
    result = drill.run_scenario_a_bad_model()
    assert result["verdict"] == "PASS", result


def test_scenario_b_crash_passes() -> None:
    result = drill.run_scenario_b_crash()
    assert result["verdict"] == "PASS", result


def test_scenario_c_torn_tail_passes() -> None:
    result = drill.run_scenario_c_torn_tail()
    assert result["verdict"] == "PASS", result


def test_scenario_d_branch_fork_passes() -> None:
    result = drill.run_scenario_d_branch_fork()
    assert result["verdict"] == "PASS", result
