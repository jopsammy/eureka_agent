# -*- coding: utf-8 -*-
"""prewarm_timing · MDLT 测量脚本（recipe `prewarm_timing` v1.0.0）。

用途
----
在**真实冷/暖启动**下测量 eureka prewarm 计时与并发结构，并判四值。
本脚本 = 通道 B（MDLT）的 case 脚本；正式执行经
`.opencode/skills/mdlt-machinery/scripts/mdlt_runner.py --recipe prewarm_timing`
或 `test_reports/_harness/test_entry_adapter.py`（唯一入口）。直跑不构成正式证据。

判据（P2，四值冻结）
-------------------
- PASS        = seq 连续 + run_id 恒定 + prewarm_done.status==ok
                + kernel/bridge 均 ok 且 [startedAt,endedAt] 区间**重叠**（并发结构）
                + 无 resource_gate / prewarm_degraded / prewarm_skipped
- FAIL        = 器械自检成立，但某判据不满足
- BLOCKED     = 前置/资源/实例不满足，未进入被测路径
- UNDECIDABLE = 观测未发生 / 事件缺失 / seq 断裂 / 超时

安全
----
- 冷机：`EUREKA_ISOLATION=full` + 专用 offset（避开 1~10），起该实例自有核/桥；
  `start_dev.py --stop` 精确清理。**绝不重启/杀共享核 23336 / 共享桥 8770**。
- 代码级 deadline：单轮 `--round-timeout-s`（默认 120）、整轮 `--whole-timeout-s`（默认 300）。
- 资源门：`avail >= --avail-floor-mb`（默认 6144）。
- 无窗：`creationflags=0x08000000`。

用法（独立验证叶）
------------------
standalone：
  python test_reports/prewarm_opt/mdlt/measure_prewarm_mdlt.py \
      --mode cold --cold-offset 236 --n 1 --evidence-dir <run-scoped-dir>

经 mdlt_runner（正式，默认 hard + manifest 成对）：
  python .opencode/skills/mdlt-machinery/scripts/mdlt_runner.py --recipe prewarm_timing \
      --script test_reports/prewarm_opt/mdlt/measure_prewarm_mdlt.py \
      --case-id prewarm_timing_cold --evidence-dir <run-scoped-dir> \
      --case-timeout-s 120 --whole-timeout-s 300
  （参数可经 env 注入：PREWARM_MDLT_MODE / PREWARM_MDLT_OFFSET / PREWARM_MDLT_N）

自检 / dry-run（本波交付证明用，不跑 live）：
  python .../measure_prewarm_mdlt.py --red-first        # 合成 RED/GREEN 两跑
  python .../measure_prewarm_mdlt.py --dry-run          # 打印计划，不 spawn
"""
from __future__ import annotations

import argparse
import datetime
import glob
import json
import os
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
NO_WINDOW = 0x08000000 if os.name == "nt" else 0
FOUR = ("PASS", "FAIL", "BLOCKED", "UNDECIDABLE")
CASE_RESULT_ENV = "TEST_WALL_CASE_RESULT_FILE"
PROGRESS_ENV = "TEST_WALL_PROGRESS_FILE"


# --------------------------------------------------------------------------- #
# 环境事实
# --------------------------------------------------------------------------- #
def free_mb():
    try:
        import psutil  # type: ignore

        return float(psutil.virtual_memory().available) / (1024.0 * 1024.0)
    except Exception:
        import ctypes

        class M(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        s = M()
        s.dwLength = ctypes.sizeof(M)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
        return float(s.ullAvailPhys) / (1024.0 * 1024.0)


def port_free(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", int(port)))
        return True
    except OSError:
        return False
    finally:
        s.close()


def now_iso():
    return datetime.datetime.now().astimezone().isoformat(timespec="milliseconds")


def _write_json(path, payload):
    try:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
    except OSError:
        pass


_PROGRESS_LOCK = threading.Lock()


def _progress(msg):
    path = os.environ.get(PROGRESS_ENV)
    if not path:
        return
    line = "%s %s\n" % (now_iso(), msg)
    with _PROGRESS_LOCK:
        try:
            with open(path, "a", encoding="utf-8") as fh:
                fh.write(line)
        except OSError:
            pass


class _Heartbeat:
    """冷启动/等待期周期写 progress/heartbeat，避免 adapter 默认 --stall-s 30 误判。

    仅在 adapter 注入 TEST_WALL_PROGRESS_FILE 时真正落盘；standalone 下为 no-op。
    不改变任何判据 / 证据结构 / 清理逻辑。
    """

    def __init__(self, interval_s=3.0):
        self.interval = max(0.5, float(interval_s))
        self._stop = threading.Event()
        self._thread = None
        self._n = 0

    def start(self):
        self._thread = threading.Thread(target=self._run, name="prewarm-heartbeat", daemon=True)
        self._thread.start()

    def _run(self):
        while not self._stop.wait(self.interval):
            self._n += 1
            _progress("heartbeat #%d phase=wait" % self._n)

    def stop(self):
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)


# --------------------------------------------------------------------------- #
# 事件判据（纯逻辑；供 --red-first 反事实两跑）
# --------------------------------------------------------------------------- #
def _find(events, event, step=None):
    for ev in events:
        if ev.get("event") != event:
            continue
        if step is not None and ev.get("step") != step:
            continue
        return ev
    return None


def _seq_continuous(events):
    if not events:
        return False, "empty"
    run_id = events[0].get("run_id")
    for idx, ev in enumerate(events):
        if ev.get("run_id") != run_id:
            return False, "run_id_mismatch@%d" % (idx + 1)
        if ev.get("seq") != idx + 1:
            return False, "seq_gap@%d:got=%r" % (idx + 1, ev.get("seq"))
    return True, "ok"


def _interval(ev):
    """返回 (start_ms, end_ms)：end = elapsed_ms；start = end - duration_ms。"""
    end = ev.get("elapsed_ms")
    dur = ev.get("duration_ms")
    if end is None:
        return None, None
    end = int(end)
    dur = int(dur) if isinstance(dur, (int, float)) else 0
    return end - dur, end


def classify(events, expect_run_id=None):
    """对单个 runtime JSONL 事件集判四值。返回 dict(verdict, reason, metrics, selfcheck)。"""
    events = sorted(events or [], key=lambda e: e.get("seq") or 0)
    seq_ok, seq_reason = _seq_continuous(events)
    run_id = events[0].get("run_id") if events else None
    selfcheck = {
        "event_count": len(events),
        "seq_ok": seq_ok,
        "seq_reason": seq_reason,
        "run_id": run_id,
        "run_id_matches_expected": (expect_run_id is None or run_id == expect_run_id),
    }
    metrics = {
        "prewarm_total_ms": None,
        "kernel_ms": None,
        "bridge_ms": None,
        "kernel_interval": None,
        "bridge_interval": None,
        "overlap": None,
        "resource_gate": False,
        "degraded": False,
        "skipped": False,
        "kernel_status": None,
        "bridge_status": None,
    }

    def res(verdict, reason):
        return {"verdict": verdict, "reason": reason, "metrics": metrics, "selfcheck": selfcheck}

    if not events:
        return res("UNDECIDABLE", "no_events")
    if not seq_ok:
        return res("UNDECIDABLE", "seq_not_continuous:%s" % seq_reason)
    if expect_run_id is not None and run_id != expect_run_id:
        return res("UNDECIDABLE", "run_id_mismatch:expected=%s got=%s" % (expect_run_id, run_id))

    ps = _find(events, "prewarm_started")
    k = _find(events, "prewarm_step", "kernel")
    b = _find(events, "prewarm_step", "bridge")
    done = _find(events, "prewarm_done")
    # 失败/降级/跳过事件
    metrics["resource_gate"] = any(
        str(ev.get("error_code") or ev.get("errorCode") or "").startswith("resource_gate")
        for ev in events
    )
    metrics["degraded"] = any(ev.get("event") == "prewarm_degraded" for ev in events)
    metrics["skipped"] = any(ev.get("event") == "prewarm_skipped" for ev in events)
    metrics["kernel_status"] = k.get("status") if k else None
    metrics["bridge_status"] = b.get("status") if b else None
    if k and k.get("duration_ms") is not None:
        metrics["kernel_ms"] = int(k.get("duration_ms"))
    if b and b.get("duration_ms") is not None:
        metrics["bridge_ms"] = int(b.get("duration_ms"))
    if ps is not None and done is not None and done.get("elapsed_ms") is not None:
        metrics["prewarm_total_ms"] = int(done.get("elapsed_ms")) - int(ps.get("elapsed_ms") or 0)

    if ps is None:
        return res("UNDECIDABLE", "missing_prewarm_started")
    if done is None:
        return res("UNDECIDABLE", "missing_prewarm_done")
    if k is None or b is None:
        return res("UNDECIDABLE", "missing_prewarm_step:kernel=%s bridge=%s" % (k is not None, b is not None))

    ks, ke = _interval(k)
    bs, be = _interval(b)
    metrics["kernel_interval"] = [ks, ke]
    metrics["bridge_interval"] = [bs, be]
    if None in (ks, ke, bs, be):
        return res("UNDECIDABLE", "interval_uncomputable")
    metrics["overlap"] = bool(ks < be and bs < ke)

    # ---- 逐环判据 ----
    problems = []
    if done.get("status") != "ok":
        problems.append("prewarm_done_status:%s" % done.get("status"))
    if k.get("status") != "ok":
        problems.append("kernel_status:%s" % k.get("status"))
    if b.get("status") != "ok":
        problems.append("bridge_status:%s" % b.get("status"))
    if not metrics["overlap"]:
        problems.append("kernel_bridge_not_overlapping")
    if metrics["resource_gate"]:
        problems.append("resource_gate")
    if metrics["degraded"]:
        problems.append("prewarm_degraded")
    if metrics["skipped"]:
        problems.append("prewarm_skipped")
    if problems:
        return res("FAIL", ";".join(problems))
    return res("PASS", None)


# --------------------------------------------------------------------------- #
# 合成事件（红先证反事实）
# --------------------------------------------------------------------------- #
def _ev(seq, event, phase, status, elapsed, run="syn", step=None, dur=None, terminal=False):
    row = {
        "schema": "eureka-runtime-event/v0.1",
        "run_id": run,
        "seq": seq,
        "ts": now_iso(),
        "elapsed_ms": elapsed,
        "event": event,
        "phase_id": phase,
        "status": status,
        "detail": "",
        "evidence_ref": ["synthetic"],
        "terminal": terminal,
    }
    if step is not None:
        row["step"] = step
    if dur is not None:
        row["duration_ms"] = dur
    return row


def synthetic_serial():
    """串行：kernel [15,11204] -> bridge [11205,17314]（无重叠）。"""
    return [
        _ev(1, "run", "run", "started", 1),
        _ev(2, "prewarm_started", "prewarm", "started", 6),
        _ev(3, "prewarm_step", "kernel", "ok", 11204, step="kernel", dur=11189),
        _ev(4, "prewarm_step", "bridge", "ok", 17314, step="bridge", dur=6109),
        _ev(5, "prewarm_done", "prewarm", "ok", 17316),
    ]


def synthetic_concurrent():
    """并发：kernel [15,11204] 与 bridge [0,6109] 重叠。"""
    return [
        _ev(1, "run", "run", "started", 1),
        _ev(2, "prewarm_started", "prewarm", "started", 6),
        _ev(3, "prewarm_step", "kernel", "ok", 11204, step="kernel", dur=11189),
        _ev(4, "prewarm_step", "bridge", "ok", 6109, step="bridge", dur=6109),
        _ev(5, "prewarm_done", "prewarm", "ok", 11210),
    ]


def run_red_first(evidence_dir):
    """红先证两跑：串行必须 FAIL(RED)，并发必须 PASS(GREEN)。"""
    red = classify(synthetic_serial())
    green = classify(synthetic_concurrent())
    ok = (red["verdict"] == "FAIL") and (green["verdict"] == "PASS")
    report = {
        "generated_at": now_iso(),
        "criterion": "kernel_bridge_interval_overlap",
        "RED": {"verdict": red["verdict"], "reason": red["reason"], "metrics": red["metrics"]},
        "GREEN": {"verdict": green["verdict"], "reason": green["reason"], "metrics": green["metrics"]},
        "ok": ok,
        "expectation": {"RED": "FAIL", "GREEN": "PASS"},
    }
    _write_json(Path(evidence_dir) / "red_first.json", report)
    print("[red-first] RED=%s GREEN=%s ok=%s" % (red["verdict"], green["verdict"], ok))
    return ok, report


# --------------------------------------------------------------------------- #
# live 单轮
# --------------------------------------------------------------------------- #
def _runtime_dir(tag):
    return ROOT / "test_reports" / "instances" / tag / "runtime"


def _list_run_files(runtime_dir):
    return set(glob.glob(str(runtime_dir / "main@*.jsonl")))


def _read_events(path):
    rows = []
    try:
        with open(path, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    continue
    except OSError:
        return []
    return rows


def _run_stop(env, stop_timeout_s):
    try:
        p = subprocess.run(
            [sys.executable, "start_dev.py", "--stop"],
            cwd=str(ROOT), env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=stop_timeout_s,
            creationflags=NO_WINDOW,
        )
        return {"rc": p.returncode, "tail": (p.stdout or "")[-400:]}
    except subprocess.TimeoutExpired:
        return {"rc": "timeout", "tail": ""}
    except Exception as exc:  # noqa: BLE001
        return {"rc": "error", "tail": "%s: %s" % (type(exc).__name__, exc)}


def run_round(mode, idx, opts):
    tag = "dev-default" if mode == "warm" else "dev-%d" % opts.cold_offset
    offset = 0 if mode == "warm" else opts.cold_offset
    runtime_dir = _runtime_dir(tag)
    row = {"mode": mode, "round": idx, "tag": tag, "offset": offset, "ts": now_iso()}

    avail = free_mb()
    row["avail_mb"] = round(avail, 1)
    if avail < opts.avail_floor_mb:
        row.update({"verdict": "BLOCKED", "reason": "avail_lt_floor"})
        return row

    env = os.environ.copy()
    env["EUREKA_LAZY_RUNTIME"] = "1"
    env["EUREKA_PREWARM"] = "1"
    env["EUREKA_TARGET"] = "chatbox"
    env["EUREKA_INSTANCE_TAG"] = tag
    env["EUREKA_SPECTRUM_OFFSET"] = str(offset)
    if mode == "cold":
        env["EUREKA_ISOLATION"] = "full"
    else:
        env.pop("EUREKA_ISOLATION", None)

    # 幂等清理上一轮残留，确认目标端口空闲。
    _run_stop(env, opts.stop_timeout_s)
    expected_ports = [5173 + offset, 9333 + offset]
    pre_deadline = time.monotonic() + 20
    while time.monotonic() < pre_deadline and not all(port_free(p) for p in expected_ports):
        time.sleep(0.5)
    if not all(port_free(p) for p in expected_ports):
        row.update({"verdict": "BLOCKED", "reason": "target_ports_busy", "ports": expected_ports})
        return row

    existing = _list_run_files(runtime_dir)
    t0 = time.monotonic()
    round_deadline = t0 + opts.round_timeout_s
    parent = None
    parent_payload = None
    try:
        parent = subprocess.Popen(
            [sys.executable, "start_dev.py", "--json"],
            cwd=str(ROOT), env=env, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace",
            creationflags=NO_WINDOW,
        )
    except Exception as exc:  # noqa: BLE001
        row.update({"verdict": "BLOCKED", "reason": "launch_error:%s" % exc})
        return row

    parent_out = ""
    try:
        parent_out, _ = parent.communicate(timeout=max(5.0, min(opts.round_timeout_s, round_deadline - time.monotonic())))
    except subprocess.TimeoutExpired:
        try:
            parent.kill()
        except Exception:  # noqa: BLE001
            pass
        parent_out = ""
    for line in reversed((parent_out or "").strip().splitlines()):
        line = line.strip()
        if not line:
            continue
        try:
            parent_payload = json.loads(line)
            break
        except ValueError:
            continue
    row["parent_status"] = (parent_payload or {}).get("status")
    row["parent_elapsed_ms"] = (parent_payload or {}).get("elapsedMs")

    # 轮询新 run 事件直到 prewarm_done / deadline。
    events = []
    run_file = None
    while time.monotonic() < round_deadline:
        new_files = sorted(_list_run_files(runtime_dir) - existing)
        if new_files:
            run_file = new_files[-1]
            events = _read_events(run_file)
            if _find(events, "prewarm_done") is not None:
                break
        time.sleep(0.25)

    expect_run_id = None
    if events:
        expect_run_id = events[0].get("run_id")
    verdict = classify(events, expect_run_id=expect_run_id)
    row.update({
        "run_file": run_file,
        "verdict": verdict["verdict"],
        "reason": verdict["reason"],
        "metrics": verdict["metrics"],
        "selfcheck": verdict["selfcheck"],
        "observed_wall_ms": int((time.monotonic() - t0) * 1000),
    })

    # 收尾：只经 start_dev --stop 精确停本实例。
    stop = _run_stop(env, opts.stop_timeout_s)
    residual = []
    stop_deadline = time.monotonic() + 30
    while time.monotonic() < stop_deadline:
        residual = [p for p in expected_ports if not port_free(p)]
        if not residual:
            break
        time.sleep(0.5)
    row["stop"] = {"rc": stop["rc"], "residual_ports": residual}
    return row


# --------------------------------------------------------------------------- #
def _resolve_evidence_dir(opts):
    if opts.evidence_dir:
        return Path(opts.evidence_dir)
    case_result = os.environ.get(CASE_RESULT_ENV)
    if case_result:
        # case_result = <evidence>/<case_id>/case_result.json
        return Path(case_result).resolve().parent.parent
    stamp = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
    return ROOT / "test_reports" / "prewarm_opt" / "mdlt" / "runs" / stamp


def _emit_case_result(evidence_dir, case_id, verdict, reason, rows):
    payload = {
        "case_id": case_id,
        "case_verdict": verdict,
        "reason": reason,
        "rows": rows,
        "finished_at": now_iso(),
    }
    case_result = os.environ.get(CASE_RESULT_ENV)
    if case_result:
        _write_json(case_result, payload)
    _write_json(Path(evidence_dir) / "result.json", payload)
    return payload


def _emit_selfcheck(evidence_dir, rows):
    ok = all((r.get("selfcheck") or {}).get("seq_ok") for r in rows) and len(rows) > 0
    _write_json(Path(evidence_dir) / "selfcheck.json", {
        "generated_at": now_iso(),
        "ok": ok,
        "rows": [{"round": r.get("round"), "selfcheck": r.get("selfcheck")} for r in rows],
    })
    return ok


def main(argv=None):
    p = argparse.ArgumentParser(add_help=True)
    p.add_argument("--mode", choices=["cold", "warm"],
                   default=os.environ.get("PREWARM_MDLT_MODE", "cold"))
    p.add_argument("--cold-offset", type=int,
                   default=int(os.environ.get("PREWARM_MDLT_OFFSET", "236")))
    p.add_argument("--n", type=int, default=int(os.environ.get("PREWARM_MDLT_N", "1")))
    p.add_argument("--evidence-dir", default=None)
    p.add_argument("--case-id", default="prewarm_timing")
    p.add_argument("--avail-floor-mb", type=float, default=6144.0)
    p.add_argument("--round-timeout-s", type=float, default=120.0)
    p.add_argument("--whole-timeout-s", type=float, default=300.0)
    p.add_argument("--stop-timeout-s", type=float, default=90.0)
    p.add_argument("--heartbeat-s", type=float, default=3.0,
                   help="冷启动/等待期 progress heartbeat 周期（秒）；adapter 默认 --stall-s 30 需远小于之")
    p.add_argument("--red-first", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    opts = p.parse_args(argv)

    evidence_dir = _resolve_evidence_dir(opts)
    evidence_dir.mkdir(parents=True, exist_ok=True)
    _progress("start mode=%s offset=%s n=%s ev=%s" % (opts.mode, opts.cold_offset, opts.n, evidence_dir))

    if opts.red_first:
        ok, _ = run_red_first(evidence_dir)
        _emit_case_result(evidence_dir, opts.case_id, "PASS" if ok else "FAIL",
                          None if ok else "red_first_criterion_failed", [])
        return 0 if ok else 1

    if opts.dry_run:
        tag = "dev-default" if opts.mode == "warm" else "dev-%d" % opts.cold_offset
        plan = {
            "mode": opts.mode, "tag": tag, "offset": 0 if opts.mode == "warm" else opts.cold_offset,
            "n": opts.n,
            "env": {
                "EUREKA_LAZY_RUNTIME": "1", "EUREKA_PREWARM": "1", "EUREKA_TARGET": "chatbox",
                "EUREKA_ISOLATION": "full" if opts.mode == "cold" else None,
                "EUREKA_SPECTRUM_OFFSET": str(0 if opts.mode == "warm" else opts.cold_offset),
                "EUREKA_INSTANCE_TAG": tag,
            },
            "start_argv": [sys.executable, "start_dev.py", "--json"],
            "stop_argv": [sys.executable, "start_dev.py", "--stop"],
            "runtime_dir": str(_runtime_dir(tag)),
            "round_timeout_s": opts.round_timeout_s, "whole_timeout_s": opts.whole_timeout_s,
        }
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return 0

    if opts.n < 1:
        print("ARG_ERROR: --n must be >= 1", file=sys.stderr)
        return 2

    whole_deadline = time.monotonic() + opts.whole_timeout_s
    rows = []
    for i in range(1, opts.n + 1):
        if time.monotonic() >= whole_deadline:
            rows.append({"round": i, "verdict": "UNDECIDABLE", "reason": "whole_deadline_exceeded"})
            break
        hb = _Heartbeat(opts.heartbeat_s)
        hb.start()
        _progress("round %d heartbeat armed interval=%ss" % (i, opts.heartbeat_s))
        try:
            row = run_round(opts.mode, i, opts)
        finally:
            hb.stop()
        rows.append(row)
        _progress("round %d verdict=%s reason=%s" % (i, row.get("verdict"), row.get("reason")))
        with open(evidence_dir / "rows.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        if row.get("avail_mb", 9999) < opts.avail_floor_mb:
            break
        if (row.get("stop") or {}).get("residual_ports"):
            break

    selfcheck_ok = _emit_selfcheck(evidence_dir, rows)
    verdicts = [r.get("verdict") for r in rows if r.get("verdict") in FOUR]
    if not verdicts:
        final, reason = "UNDECIDABLE", "no_rounds"
    elif any(v == "FAIL" for v in verdicts):
        final, reason = "FAIL", "some_round_failed"
    elif all(v == "PASS" for v in verdicts) and selfcheck_ok:
        final, reason = "PASS", None
    elif any(v == "BLOCKED" for v in verdicts) and all(v in ("BLOCKED",) for v in verdicts):
        final, reason = "BLOCKED", "all_rounds_blocked"
    else:
        final, reason = "UNDECIDABLE", "mixed_or_selfcheck_failed"
    _emit_case_result(evidence_dir, opts.case_id, final, reason, rows)
    print("[prewarm_timing] n=%d verdicts=%s final=%s selfcheck_ok=%s" % (len(rows), verdicts, final, selfcheck_ok))
    return 0 if final in ("PASS",) else 0  # rc 不是四值；四值见 case_result.json


if __name__ == "__main__":
    sys.exit(main())
