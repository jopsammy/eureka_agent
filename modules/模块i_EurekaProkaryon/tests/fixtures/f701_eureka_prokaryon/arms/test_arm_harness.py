"""F701 E0-ARM-HARNESS · 自测（pytest；整轮 ≤180s 代码级墙）。

覆盖：
  1. baseline：起臂 → M1 --samples 2 → status PASS 且 selfcheck 无 blocking → 停臂 → PID 全灭
  2. treatment：起臂（fixed, 2 shards）→ M3 --n-sweep 1 → 观测发生（shard pid 集合非空）→ 停臂
  3. mirror：起 baseline → 1 会话 + 1 prompt → sidecar event 行数 > 0 且 seq 连续

每个子用例 ≤60s（run_case 内部硬墙 110s，本文件 subprocess timeout 115s 作第二层）。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
import urllib.request

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
RUN_CASE = os.path.join(HERE, "run_case.py")
SELFTEST_ROOT = os.path.join(HERE, "_selftest")
NOWIN = 0x08000000 if os.name == "nt" else 0

sys.path.insert(0, HERE)


@pytest.fixture(scope="session", autouse=True)
def whole_wall():
    """整轮 180s 代码级墙。"""
    timer = threading.Timer(180.0, lambda: os._exit(98))
    timer.daemon = True
    timer.start()
    try:
        yield
    finally:
        timer.cancel()


def _run_dir(name: str) -> str:
    path = os.path.join(SELFTEST_ROOT, f"{name}_{time.strftime('%Y%m%d_%H%M%S')}")
    os.makedirs(path, exist_ok=True)
    return path


def _run_case(args: list[str], timeout_s: float = 115.0) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, RUN_CASE] + args,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=timeout_s, creationflags=NOWIN, check=False,
    )


def _load(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _blocking(result: dict) -> list[dict]:
    return [i for i in (result.get("selfcheck") or []) if i.get("applicable") and i.get("ok") is not True]


def _assert_all_dead(cleanup: dict) -> None:
    alive = [row for row in (cleanup.get("alive_after") or []) if row.get("alive")]
    assert not alive, f"pids still alive after stop: {alive}"


# --------------------------------------------------------------------- case 1
def test_baseline_m1_pass_and_clean():
    run_dir = _run_dir("pytest_m1_baseline")
    proc = _run_case(["--arm", "baseline", "--metric", "M1", "--run-dir", run_dir,
                      "--samples", "2"], timeout_s=115.0)
    assert proc.returncode == 0, f"rc={proc.returncode}\nSTDOUT:\n{proc.stdout[-4000:]}\nSTDERR:\n{proc.stderr[-2000:]}"
    result = _load(os.path.join(run_dir, "M1.baseline.json"))
    assert result["status"] == "PASS", result.get("reason")
    assert not _blocking(result), _blocking(result)
    assert int(result["samples_n"]) == 2

    state = _load(os.path.join(run_dir, "arm_state.json"))
    cleanup = _load(os.path.join(run_dir, "cleanup.json"))
    _assert_all_dead(cleanup)

    import psutil  # type: ignore
    for pid in (state.get("opencode_pid"), state.get("fake_pid")):
        assert pid and not psutil.pid_exists(int(pid)), f"pid still alive: {pid}"


# --------------------------------------------------------------------- case 2
def test_treatment_m3_observes_and_clean():
    run_dir = _run_dir("pytest_m3_fixed")
    proc = _run_case(["--arm", "fixed", "--metric", "M3", "--run-dir", run_dir,
                      "--n-sweep", "1"], timeout_s=115.0)
    assert proc.returncode == 0, f"rc={proc.returncode}\nSTDOUT:\n{proc.stdout[-4000:]}\nSTDERR:\n{proc.stderr[-2000:]}"
    result = _load(os.path.join(run_dir, "M3.fixed.json"))
    state = _load(os.path.join(run_dir, "arm_state.json"))

    # 观测确实发生：shard pid 集合非空 + 探针 pid_set 自检成立 + 至少建了 1 个会话
    assert state.get("shard_pids"), state.get("pids")
    pid_item = [i for i in (result.get("selfcheck") or [])
                if i.get("name") == "pid_set_nonempty_and_eq_n_current"]
    assert pid_item and pid_item[0].get("ok") is True, pid_item
    assert int((result.get("evidence") or {}).get("sessions_created_total") or 0) >= 1

    cleanup = _load(os.path.join(run_dir, "cleanup.json"))
    _assert_all_dead(cleanup)


# --------------------------------------------------------------------- case 3
def _http_json(method: str, url: str, body: dict | None = None) -> tuple[int, dict]:
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=5.0) as resp:
        return int(resp.status), json.loads(resp.read().decode("utf-8") or "{}")


def test_mirror_events_and_contiguous_seq():
    import arm_env

    run_dir = _run_dir("pytest_mirror")
    state = arm_env.start_baseline(run_dir, offset=49, fake_chunks=3, fake_chunk_delay_ms=5)
    try:
        sid = "ses_" + os.urandom(12).hex()
        status, _ = _http_json("POST", state["base_url"] + "/session", {"session_id": sid})
        assert status in (200, 201)
        status, _ = _http_json("POST", state["base_url"] + f"/session/{sid}/prompt",
                               {"message_id": "msg_" + os.urandom(8).hex(), "text": "mirror probe"})
        assert status == 202

        import sqlite3
        deadline = time.monotonic() + 15.0
        rows: list[tuple[int, str]] = []
        while time.monotonic() < deadline:
            conn = sqlite3.connect(f"file:{state['db']}?mode=ro", uri=True, timeout=2.0)
            try:
                rows = list(conn.execute(
                    "SELECT seq, type FROM event WHERE aggregate_id = ? ORDER BY seq", (sid,)
                ))
            finally:
                conn.close()
            if len(rows) >= 3:
                break
            time.sleep(0.05)

        assert len(rows) > 0, "sidecar event table empty (mirror did not observe anything)"
        seqs = [int(r[0]) for r in rows]
        assert seqs == list(range(seqs[0], seqs[0] + len(seqs))), f"seq not contiguous: {seqs}"
        assert seqs[0] == 0, f"seq must start at 0 (probe M4 gap check): {seqs}"
    finally:
        cleanup = arm_env.stop(state)
    _assert_all_dead(cleanup)
