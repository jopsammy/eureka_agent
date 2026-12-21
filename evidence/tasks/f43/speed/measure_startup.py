# -*- coding: utf-8 -*-
"""f43 S1 —— 冷/热启动统计基线测量器械（只做测量，不改产品代码）。

口径
----
- warm（人类常用）：共享核 23336 + 共享桥 8770 已健康；每轮只起/停 dev-default
  （offset 0 / tag dev-default / shared 模式）。不杀共享核/桥。
- cold（完全隔离）：EUREKA_ISOLATION=full + 专用 offset（默认 230 / tag dev-230），
  每轮起该实例自有核/桥/HSG，--stop 停该实例自有进程；绝不碰共享 23336/8770。

测量点（全部来自真实 bringup 事件 JSONL，缺失即 UNDECIDABLE）
  wall_ms              = run terminal 事件 elapsed_ms（器械自检：seq 连续 + run_id 恒定）
  parent_elapsed_ms    = start_dev.py --json 返回的父进程 elapsedMs（到 ports_ready）
  renderer_interactive_ms / ports_ready_ms / phase_ms（按阶段累计差分）

判读（四值冻结，PASS/FAIL/BLOCKED/UNDECIDABLE；失败/超时/BLOCKED 单列，不混入均值）
  PASS        = seq 连续 + renderer_interactive.status==ok + run terminal ok
  FAIL        = 器械自检成立但 renderer fail / run terminal fail
  BLOCKED     = 前置/资源/实例不满足，未进入被测路径
  UNDECIDABLE = 事件缺失 / 观测未发生 / seq 断裂，不补绿

安全
  - 每轮代码级 deadline（默认 240s，整轮 < 5min）；起跑前 avail>=6144MB。
  - 清理只经 `start_dev.py --stop`（按自身 PID 精确清理）；绝不按名/按端口模糊杀，
    绝不触碰外部 Cherry / 共享核 / 共享桥。
  - 本器械为测量器械（非 PASS/FAIL 判决器）；内置 --selftest 做判据红先证（两跑）。
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
NO_WINDOW = 0x08000000 if os.name == "nt" else 0
STATUSES = ("PASS", "FAIL", "BLOCKED", "UNDECIDABLE")
PHASE_ORDER = (
    "boot", "config_seed", "preflight", "disk_gate", "kernel", "bridge",
    "dev_spawn", "vite", "api", "runtime_ports", "hsg", "ports_ready",
    "renderer_interactive",
)


# --------------------------------------------------------------------------- #
# 环境事实
# --------------------------------------------------------------------------- #
def free_mb():
    try:
        import psutil  # type: ignore
        return float(psutil.virtual_memory().available) / (1024.0 * 1024.0)
    except Exception:
        import ctypes

        class MEMORYSTATUSEX(ctypes.Structure):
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

        stat = MEMORYSTATUSEX()
        stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
        return float(stat.ullAvailPhys) / (1024.0 * 1024.0)


def listening_owner(port):
    """返回监听该端口的 pid；无监听/不可判 → None。仅用 psutil，不 bind 探测。"""
    try:
        import psutil  # type: ignore
    except Exception:
        return "unknown"
    try:
        for c in psutil.net_connections(kind="inet"):
            if c.laddr and c.laddr.port == int(port) and c.status == psutil.CONN_LISTEN:
                return c.pid
    except Exception:
        return "unknown"
    return None


def port_free(port):
    own = listening_owner(port)
    if own == "unknown":
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            s.bind(("127.0.0.1", int(port)))
            return True
        except OSError:
            return False
        finally:
            s.close()
    return own is None


def now_iso():
    return datetime.datetime.now().astimezone().isoformat(timespec="milliseconds")


# --------------------------------------------------------------------------- #
# 事件解析 / 判据（纯逻辑，供 --selftest 反事实两跑）
# --------------------------------------------------------------------------- #
def _find_terminal(events):
    for ev in events:
        if ev.get("phase_id") == "run" and ev.get("terminal") is True:
            return ev
    return None


def _phase_terminal(events, phase_id):
    """该阶段最后一条事件（按 seq 顺序）。"""
    got = None
    for ev in events:
        if ev.get("phase_id") == phase_id:
            got = ev
    return got


def seq_continuous(events):
    if not events:
        return False, "empty"
    run_id = events[0].get("run_id")
    for idx, ev in enumerate(events):
        if ev.get("run_id") != run_id:
            return False, "run_id_mismatch@%d" % (idx + 1)
        if ev.get("seq") != idx + 1:
            return False, "seq_gap@%d:got=%r" % (idx + 1, ev.get("seq"))
    return True, "ok"


def classify(events, parent_payload):
    """返回 dict(verdict, reason, wall_ms, phase_ms, phase_cum_ms, selfcheck)。

    四值：PASS / FAIL / BLOCKED / UNDECIDABLE。
    """
    events = sorted(events or [], key=lambda e: e.get("seq") or 0)
    seq_ok, seq_reason = seq_continuous(events)
    selfcheck = {
        "event_count": len(events),
        "seq_ok": seq_ok,
        "seq_reason": seq_reason,
        "run_id": events[0].get("run_id") if events else None,
    }
    if not events:
        # 父进程若已明确失败（spawn 前），归 BLOCKED；否则事件缺失 = UNDECIDABLE。
        pstatus = (parent_payload or {}).get("status")
        if pstatus in ("failed",):
            return _res("BLOCKED", "parent_failed_no_events", selfcheck)
        return _res("UNDECIDABLE", "no_events", selfcheck)
    if not seq_ok:
        return _res("UNDECIDABLE", "seq_not_continuous:%s" % seq_reason, selfcheck)

    renderer = _phase_terminal(events, "renderer_interactive")
    terminal = _find_terminal(events)
    ports_ready = _phase_terminal(events, "ports_ready")

    cum = {}
    for pid in PHASE_ORDER:
        ev = _phase_terminal(events, pid)
        if ev is not None and ev.get("elapsed_ms") is not None:
            cum[pid] = int(ev["elapsed_ms"])
    # 阶段增量：按实际累计耗时排序后差分（对 taxonomy 顺序差异稳健）。
    ordered = sorted(cum.items(), key=lambda kv: kv[1])
    phase_ms = {}
    prev = 0
    for pid, val in ordered:
        phase_ms[pid] = max(0, val - prev)
        prev = val

    rstatus = renderer.get("status") if renderer else None
    tstatus = terminal.get("status") if terminal else None

    if renderer is None or rstatus != "ok":
        if terminal is not None and tstatus == "fail":
            return _res("FAIL", "run_terminal_fail", selfcheck)
        return _res("FAIL", "renderer_not_ok:%s" % (rstatus or "missing"), selfcheck,
                    phase_ms=phase_ms, phase_cum=cum)
    if terminal is None:
        return _res("UNDECIDABLE", "no_run_terminal", selfcheck,
                    phase_ms=phase_ms, phase_cum=cum)
    if tstatus != "ok":
        return _res("FAIL", "run_terminal_%s" % tstatus, selfcheck,
                    phase_ms=phase_ms, phase_cum=cum)

    wall_ms = int(terminal.get("elapsed_ms") or cum.get("renderer_interactive") or 0)
    selfcheck["wall_from"] = "run_terminal.elapsed_ms"
    selfcheck["terminal_seq"] = terminal.get("seq")
    selfcheck["terminal_ts"] = terminal.get("ts")
    return _res("PASS", None, selfcheck, wall_ms=wall_ms,
                phase_ms=phase_ms, phase_cum=cum,
                renderer_ms=cum.get("renderer_interactive"),
                ports_ready_ms=cum.get("ports_ready"))


def _res(verdict, reason, selfcheck, wall_ms=None, phase_ms=None, phase_cum=None,
         renderer_ms=None, ports_ready_ms=None):
    return {
        "verdict": verdict,
        "reason": reason,
        "wall_ms": wall_ms,
        "renderer_interactive_ms": renderer_ms,
        "ports_ready_ms": ports_ready_ms,
        "phase_ms": phase_ms or {},
        "phase_cum_ms": phase_cum or {},
        "selfcheck": selfcheck,
    }


# --------------------------------------------------------------------------- #
# 单轮执行
# --------------------------------------------------------------------------- #
def _kill_own(proc):
    try:
        if proc and proc.poll() is None:
            proc.kill()
    except Exception:
        pass


def _run_stop(env, stop_timeout_s):
    try:
        p = subprocess.run(
            [sys.executable, "start_dev.py", "--stop"],
            cwd=str(ROOT), env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=stop_timeout_s,
            creationflags=NO_WINDOW,
        )
        return {"rc": p.returncode, "tail": (p.stdout or "")[-600:]}
    except subprocess.TimeoutExpired:
        return {"rc": "timeout", "tail": ""}
    except Exception as exc:  # noqa: BLE001
        return {"rc": "error", "tail": "%s: %s" % (type(exc).__name__, exc)}


def run_round(mode, idx, opts):
    tag = "dev-default" if mode == "warm" else "dev-%d" % opts.cold_offset
    offset = 0 if mode == "warm" else opts.cold_offset
    run_id = "%s_%03d" % (mode, idx)
    ev_dir = Path(opts.out).resolve().parent / "_runs" / mode / run_id
    bringup_dir = ev_dir / "bringup"
    if ev_dir.exists():
        import shutil
        shutil.rmtree(ev_dir, ignore_errors=True)
    bringup_dir.mkdir(parents=True, exist_ok=True)

    row = {
        "schema": "f43-startup-baseline/v1",
        "mode": mode,
        "round": idx,
        "tag": tag,
        "offset": offset,
        "ts": now_iso(),
        "evidence_dir": str(ev_dir),
    }

    avail = free_mb()
    row["avail_mb"] = round(avail, 1)
    if avail < opts.avail_floor_mb:
        row.update({"verdict": "BLOCKED", "reason": "avail_lt_floor",
                    "selfcheck": {"avail_mb": avail}})
        return row

    env = os.environ.copy()
    env["EUREKA_BRINGUP_DIR"] = str(bringup_dir)
    if mode == "warm":
        env["EUREKA_SPECTRUM_OFFSET"] = "0"
        env["EUREKA_INSTANCE_TAG"] = "dev-default"
        env.pop("EUREKA_ISOLATION", None)
        expected_ports = [5173, 9333]
    else:
        env["EUREKA_SPECTRUM_OFFSET"] = str(opts.cold_offset)
        env["EUREKA_INSTANCE_TAG"] = tag
        env["EUREKA_ISOLATION"] = "full"
        expected_ports = [5173 + opts.cold_offset, 9333 + opts.cold_offset]

    # 前置：先停一次（幂等清理上一轮残留），再确认目标端口空闲。
    _run_stop(env, opts.stop_timeout_s)
    deadline_pre = time.monotonic() + 20
    while time.monotonic() < deadline_pre:
        if all(port_free(p) for p in expected_ports):
            break
        time.sleep(0.5)

    t0 = time.monotonic()
    deadline = t0 + opts.round_timeout_s
    parent = None
    parent_payload = None
    launch_err = None
    try:
        parent = subprocess.Popen(
            [sys.executable, "start_dev.py", "--json"],
            cwd=str(ROOT), env=env, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace",
            creationflags=NO_WINDOW,
        )
    except Exception as exc:  # noqa: BLE001
        launch_err = "%s: %s" % (type(exc).__name__, exc)

    if launch_err:
        row.update({"verdict": "BLOCKED", "reason": "launch_error:%s" % launch_err,
                    "selfcheck": {"launch_error": launch_err}})
        return row

    # 等父进程返回（它在 ports_ready 就返回；DETACH 预算 120s）。
    parent_out = ""
    try:
        parent_out, _ = parent.communicate(timeout=max(5.0, min(opts.round_timeout_s,
                                                                deadline - time.monotonic())))
        parent_rc = parent.returncode
    except subprocess.TimeoutExpired:
        _kill_own(parent)
        parent_rc = "timeout"
    parent_elapsed_ms = None
    for line in reversed((parent_out or "").strip().splitlines()):
        line = line.strip()
        if not line:
            continue
        try:
            parent_payload = json.loads(line)
            break
        except ValueError:
            continue
    if isinstance(parent_payload, dict):
        parent_elapsed_ms = parent_payload.get("elapsedMs")
    row["parent_rc"] = parent_rc
    row["parent_elapsed_ms"] = parent_elapsed_ms
    if isinstance(parent_payload, dict):
        row["parent_status"] = parent_payload.get("status")
        row["parent_reason"] = parent_payload.get("reason")

    # 轮询 bringup 事件至 run terminal（或 deadline）。
    events = []
    terminal = None
    while time.monotonic() < deadline:
        files = sorted(bringup_dir.glob("*.jsonl"))
        if files:
            try:
                with open(files[-1], "r", encoding="utf-8") as fh:
                    events = [json.loads(x) for x in fh if x.strip()]
            except (OSError, ValueError):
                events = events
            terminal = _find_terminal(events)
            if terminal is not None:
                break
        if isinstance(parent_rc, int) and parent_rc != 0 and not events:
            # 父进程明确失败且无任何事件，早停（避免白等到 deadline）
            break
        time.sleep(0.25)
    row["observed_wall_ms"] = int((time.monotonic() - t0) * 1000)

    # 保存一份事件快照（bringup 目录已在 run-scoped evidence dir 内）
    try:
        with open(ev_dir / "events_snapshot.jsonl", "w", encoding="utf-8") as fh:
            for ev in events:
                fh.write(json.dumps(ev, ensure_ascii=False) + "\n")
    except OSError:
        pass

    verdict = classify(events, parent_payload)
    row.update({
        "verdict": verdict["verdict"],
        "reason": verdict["reason"],
        "wall_ms": verdict["wall_ms"],
        "renderer_interactive_ms": verdict["renderer_interactive_ms"],
        "ports_ready_ms": verdict["ports_ready_ms"],
        "phase_ms": verdict["phase_ms"],
        "phase_cum_ms": verdict["phase_cum_ms"],
        "selfcheck": verdict["selfcheck"],
    })

    # 收尾：只经 start_dev --stop 精确停本实例；不按名/按端口模糊杀。
    stop = _run_stop(env, opts.stop_timeout_s)
    stop_deadline = time.monotonic() + 30
    residual = []
    while time.monotonic() < stop_deadline:
        residual = [p for p in expected_ports if not port_free(p)]
        if not residual:
            break
        time.sleep(0.5)
    row["stop"] = {"rc": stop["rc"], "residual_ports": residual,
                   "tail": stop.get("tail", "")}
    return row


# --------------------------------------------------------------------------- #
# 自检（判据红先证：两跑）
# --------------------------------------------------------------------------- #
def _ev(seq, phase, status, elapsed, terminal=False, run="r1"):
    return {"schema": "eureka-bringup-event/v0.1", "run_id": run, "seq": seq,
            "phase_id": phase, "status": status, "elapsed_ms": elapsed,
            "terminal": terminal}


def selftest():
    good = [
        _ev(1, "run", "started", 0),
        _ev(2, "boot", "started", 2), _ev(3, "boot", "ok", 4),
        _ev(4, "preflight", "started", 10), _ev(5, "preflight", "ok", 20),
        _ev(6, "kernel", "started", 30), _ev(7, "kernel", "ok", 400),
        _ev(8, "bridge", "started", 410), _ev(9, "bridge", "ok", 1400),
        _ev(10, "dev_spawn", "ok", 1500),
        _ev(11, "vite", "started", 1500), _ev(12, "vite", "ok", 8000),
        _ev(13, "api", "started", 8000), _ev(14, "api", "ok", 12000),
        _ev(15, "ports_ready", "ok", 12100),
        _ev(16, "renderer_interactive", "started", 12100),
        _ev(17, "renderer_interactive", "ok", 28000),
        _ev(18, "run", "ok", 28050, terminal=True),
    ]
    fail_renderer = [dict(e) for e in good]
    fail_renderer[16] = _ev(17, "renderer_interactive", "fail", 28000)

    cases = [
        # (name, events, parent, expected_verdict)  期望 verdict 为红先证的反事实断言
        ("GREEN_valid", good, {"status": "ready"}, "PASS"),
        ("RED_missing_terminal", good[:-1], {"status": "ready"}, "UNDECIDABLE"),
        ("RED_seq_gap", good[:9] + [dict(good[9], seq=99)] + good[10:], {"status": "ready"},
         "UNDECIDABLE"),
        ("RED_renderer_fail", fail_renderer, {"status": "ready"}, "FAIL"),
        ("RED_no_events_parent_failed", [], {"status": "failed"}, "BLOCKED"),
    ]
    ok = True
    for name, evs, parent, expect in cases:
        got = classify(evs, parent)["verdict"]
        passed = got == expect
        ok = ok and passed
        print("[%s] %-28s expect=%-12s got=%-12s %s" % (
            "SELFTEST-PASS" if passed else "SELFTEST-FAIL", name, expect, got,
            "OK" if passed else "MISMATCH"))
    if not ok:
        print("SELFTEST: FAILED (判据红先证不成立)")
        return 1
    print("SELFTEST: PASS (GREEN=真跑判绿；RED=反事实输入被判非绿 → 判据非恒真)")
    return 0


# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["warm", "cold"], required=False)
    ap.add_argument("--n", type=int, default=21)
    ap.add_argument("--out", default=None, help="jsonl 输出路径")
    ap.add_argument("--start-index", type=int, default=1)
    ap.add_argument("--cold-offset", type=int, default=230)
    ap.add_argument("--round-timeout-s", type=float, default=240.0)
    ap.add_argument("--stop-timeout-s", type=float, default=90.0)
    ap.add_argument("--avail-floor-mb", type=float, default=6144.0)
    ap.add_argument("--status-file", default=None)
    ap.add_argument("--selftest", action="store_true")
    opts = ap.parse_args()

    if opts.selftest:
        return selftest()
    if not opts.mode or not opts.out:
        print("need --mode and --out (or --selftest)", file=sys.stderr)
        return 2

    out = Path(opts.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = 0
    for i in range(opts.start_index, opts.start_index + opts.n):
        row = run_round(opts.mode, i, opts)
        with open(out, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        done += 1
        avail = free_mb()
        msg = ("[%s %03d] verdict=%s wall_ms=%s parent_ms=%s avail=%.0fMB "
               "residual=%s reason=%s" % (
                   opts.mode, i, row.get("verdict"), row.get("wall_ms"),
                   row.get("parent_elapsed_ms"), avail,
                   (row.get("stop") or {}).get("residual_ports"), row.get("reason")))
        print(msg, flush=True)
        if opts.status_file:
            try:
                Path(opts.status_file).write_text(json.dumps({
                    "mode": opts.mode, "done": done, "total": opts.n,
                    "last_round": i, "last_verdict": row.get("verdict"),
                    "last_wall_ms": row.get("wall_ms"),
                    "updated": now_iso(),
                }, ensure_ascii=False), encoding="utf-8")
            except OSError:
                pass
        # 资源护栏：avail 跌破硬门 → 立即停手（不叠加新负载）。
        if avail < opts.avail_floor_mb:
            print("[STOP] avail 跌破 %.0fMB，停手" % opts.avail_floor_mb, flush=True)
            break
        # 残留端口 → 可能泄漏，停手避免污染下一轮（不盲目强杀）。
        if (row.get("stop") or {}).get("residual_ports"):
            print("[STOP] 残留端口未释放，停手（避免模糊杀）", flush=True)
            break
    return 0


if __name__ == "__main__":
    sys.exit(main())
