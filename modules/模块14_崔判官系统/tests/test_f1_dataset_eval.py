# -*- coding: utf-8 -*-
"""F1 dataset-builder + evaluate red-first / sanity tests (W63).

Uses a tiny in-memory SQLite kernel-DB fixture (never the real 1.37 GB DB).
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cui.f1.dataset import build_dataset, dataset_stats  # noqa: E402
from cui.f1.evaluate import evaluate, split_by_session  # noqa: E402
from cui.f1.features import F1_FEATURE_KEYS  # noqa: E402
from cui.f1.policy import F1Policy  # noqa: E402
from cui_validation import LeakageError  # noqa: E402


def _make_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE part (id TEXT, message_id TEXT, session_id TEXT, "
        "time_created INTEGER, time_updated INTEGER, data TEXT)"
    )
    conn.execute(
        "CREATE TABLE message (id TEXT, session_id TEXT, time_created INTEGER, "
        "time_updated INTEGER, data TEXT)"
    )

    def part(pid, mid, sid, ts, data):
        conn.execute(
            "INSERT INTO part VALUES (?,?,?,?,?,?)",
            (pid, mid, sid, ts, ts, json.dumps(data)),
        )

    def msg(mid, sid, ts, data):
        conn.execute(
            "INSERT INTO message VALUES (?,?,?,?,?)", (mid, sid, ts, ts, json.dumps(data))
        )

    # session s1: step-start, tool(fail), step-start, tool(ok), step-start, step-finish
    msg("m1", "s1", 1000, {"role": "assistant"})
    part("p0", "m1", "s1", 1000, {"type": "step-start"})
    part(
        "p1",
        "m1",
        "s1",
        1100,
        {"type": "tool", "tool": "bash", "state": {"status": "error", "metadata": {"exit": 1}}},
    )
    part("p2", "m1", "s1", 1200, {"type": "step-start"})
    part(
        "p3",
        "m1",
        "s1",
        1300,
        {"type": "tool", "tool": "read", "state": {"status": "completed", "metadata": {"exit": 0}}},
    )
    part("p4", "m1", "s1", 1400, {"type": "step-start"})
    part("p5", "m1", "s1", 1500, {"type": "step-finish", "reason": "stop"})

    # session s2: aborted message
    msg("m2", "s2", 2000, {"role": "assistant", "error": {"name": "MessageAbortedError"}})
    part("q0", "m2", "s2", 2000, {"type": "step-start"})
    part("q1", "m2", "s2", 2100, {"type": "text", "text": "partial"})
    msg("m3", "s2", 2200, {"role": "assistant"})
    part("q2", "m3", "s2", 2200, {"type": "step-start"})
    conn.commit()
    return conn


def test_dataset_labels_and_past_only_features():
    conn = _make_db()
    try:
        samples = build_dataset(conn, include_abort=True, min_steps=1)
    finally:
        conn.close()
    s1 = [s for s in samples if s["session_id"] == "s1"]
    s1.sort(key=lambda s: s["step"])
    assert len(s1) == 3
    # step0: empty history, but a future tool failure exists -> y=1
    assert s1[0]["features"]["hist_fail_rate"] == 0.0
    assert s1[0]["features"]["n_prior_tool"] == 0
    assert s1[0]["y"] == 1
    # step1: prior failure observed; no future signal -> y=0
    assert s1[1]["features"]["hist_fail_rate"] == pytest.approx(1.0)
    assert s1[1]["features"]["trailing_fail_run"] == 1
    assert s1[1]["y"] == 0
    # step2: past has fail + ok -> rate 0.5, trailing run reset
    assert s1[2]["features"]["hist_fail_rate"] == pytest.approx(0.5)
    assert s1[2]["features"]["trailing_fail_run"] == 0
    assert s1[2]["y"] == 0

    s2 = [s for s in samples if s["session_id"] == "s2"]
    s2.sort(key=lambda s: s["step"])
    # first step precedes an abort -> y_abort=1
    assert s2[0]["y_abort"] == 1
    assert s2[-1]["y_abort"] == 0


def test_dataset_features_are_leakage_free():
    conn = _make_db()
    try:
        samples = build_dataset(conn, include_abort=True)
    finally:
        conn.close()
    for sample in samples:
        assert set(sample["features"]).issubset(F1_FEATURE_KEYS)
        # policy must accept (no LeakageError) and return [0,1]
        assert 0.0 <= F1Policy().p(sample["features"]) <= 1.0


def test_dataset_leaked_feature_red():
    conn = _make_db()
    try:
        samples = build_dataset(conn, include_abort=True)
    finally:
        conn.close()
    leaked = dict(samples[0]["features"])
    leaked["label"] = 1
    with pytest.raises(LeakageError):
        F1Policy().p(leaked)


def test_dataset_stats_shape():
    conn = _make_db()
    try:
        samples = build_dataset(conn, include_abort=True)
    finally:
        conn.close()
    stats = dataset_stats(samples)
    assert stats["n_sessions"] == 2
    assert 0.0 <= stats["pos_rate_union"] <= 1.0
    assert "positive_by_earliest_type" in stats


def test_split_is_session_disjoint():
    sess = []
    for i in range(60):
        for step in range(3):
            sess.append(
                {
                    "session_id": "s%d" % i,
                    "step": step,
                    "ts": step,
                    "features": {
                        "hist_fail_rate": (i % 3) / 3.0,
                        "trailing_fail_run": step,
                        "recent_retry_count": i % 2,
                        "prior_step_failed": 0,
                        "hist_len": step,
                        "n_prior_tool": step,
                        "time_since_last_fail_s": -1.0,
                    },
                    "y": 1 if (i + step) % 2 == 0 else 0,
                    "y_tool": 1 if (i + step) % 2 == 0 else 0,
                    "y_abort": 0,
                    "earliest_future_type": "tool_fail",
                    "K_type": "W_win",
                }
            )
    train, val = split_by_session(sess, val_frac=0.3, seed=7)
    train_s = {s["session_id"] for s in train}
    val_s = {s["session_id"] for s in val}
    assert train_s and val_s
    assert train_s.isdisjoint(val_s)


def test_evaluate_returns_bounded_metrics():
    sess = []
    for i in range(120):
        for step in range(4):
            fa = 1.0 if step >= 2 else 0.0
            y = 1 if fa == 1.0 and (i % 2 == 0) else 0
            sess.append(
                {
                    "session_id": "s%d" % i,
                    "step": step,
                    "ts": step,
                    "features": {
                        "hist_fail_rate": fa,
                        "trailing_fail_run": step,
                        "recent_retry_count": step % 2,
                        "prior_step_failed": 0,
                        "hist_len": step,
                        "n_prior_tool": step,
                        "time_since_last_fail_s": -1.0,
                    },
                    "y": y,
                    "y_tool": y,
                    "y_abort": 0,
                    "earliest_future_type": "tool_fail",
                    "K_type": "W_win",
                }
            )
    train, val = split_by_session(sess, val_frac=0.3, seed=11)
    result = evaluate(train, val)
    assert 0.0 <= result["metrics"]["ece"] <= 1.0
    assert 0.0 <= result["metrics"]["brier"] <= 1.0
    assert result["sparsity"]["E_p_f1"] >= 0.0
    assert "total_density_low" in result["sparsity"]
    assert result["metrics"]["auc"] is None or result["metrics"]["auc"] >= 0.0
