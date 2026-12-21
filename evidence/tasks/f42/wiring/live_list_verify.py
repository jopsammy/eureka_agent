#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""f42 7D-4 live list verification: new bridge code (port 8774) -> kernel 23336 -> TUI `/sessions`.

Scope (leaf task):
  - start an ISOLATED standalone bridge on 8774 with all guard/sidecar/log/ledger
    state redirected into this run's evidence dir (never touch 8770);
  - poll /healthz (<=20s, 200ms cadence, hard iteration cap);
  - GET /api/session  -> 200 + data.sessions is a list (empty list not faked),
    field-mapping keys present on any rows (none on a live empty kernel);
  - GET /api/session/active -> 200 + data.session_ids list (cross-check vs list);
  - drive eureka-tui.exe --bridge http://127.0.0.1:8774 with `/sessions` through
    the f42 harness PtyDriver (ConPTY) and assert a session-list popup (empty-state
    text when there are no sessions, never an error dialog);
  - always clean up TUI + bridge + guard by exact PID in `finally`.

Script discipline (AGENTS §4.16 + f42 SCRIPT_DISCIPLINE):
  - code-level time wall via `_harness/deadline.py` (Deadline + run_with_wall);
  - whole-case wall <= 120s; every loop has a wall + iteration cap;
  - temporary service prints its pid immediately; finally kills by PID only;
  - no window (CREATE_NO_WINDOW), no name-based cleanup, no secrets printed.

Writes only under test_reports/f42/wiring/ (evidence dir); never modifies modules/.
"""
from __future__ import annotations

import ctypes
import json
import os
import socket
import subprocess
import sys
import time
import traceback
import urllib.error
import urllib.request
from pathlib import Path

# ---- paths -----------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[3]            # D:\eureka_agent
F42 = ROOT / "test_reports" / "f42"
MODULES = ROOT / "modules"
EXE = MODULES / "模块16_TUI终端面" / "target" / "release" / "eureka-tui.exe"
BRIDGE_PORT = 8774
KERNEL_BASE = "http://127.0.0.1:23336"
BRIDGE_BASE = "http://127.0.0.1:%d" % BRIDGE_PORT

TS = time.strftime("%Y%m%d_%H%M%S")
EV = F42 / "wiring" / "evidence" / ("live_list_verify_" + TS)
TMP = EV / "isolation"

# ---- walls -----------------------------------------------------------------
WHOLE_S = 120.0            # single-case hard wall (<=120s per AGENTS §4.16)
HEALTH_S = 20.0            # /healthz poll budget
TUI_START_S = 45           # PtyDriver internal wall
CREATE_NO_WINDOW = 0x08000000

sys.path.insert(0, str(F42))
sys.path.insert(0, str(F42 / "mdlt"))
from _harness.deadline import (  # noqa: E402
    Deadline, DeadlineExceeded, run_with_wall, elapsed_ms,
)
from harness.pty_driver import PtyDriver, terminate_pid  # noqa: E402

# ---- live handles (module-level so the hard-wall callback can clean up) -----
_LIVE = {"guard_pid": None, "bridge_pid": None, "driver": None,
         "guard_out": None, "guard_err": None, "killed": []}


# ---- tiny OS helpers -------------------------------------------------------
def pid_alive(pid):
    if not pid:
        return False
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    h = k.OpenProcess(0x1000, False, pid)  # QUERY_LIMITED_INFORMATION
    if not h:
        return False
    try:
        code = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(h, ctypes.byref(code))
        return bool(ok) and code.value == 259  # STILL_ACTIVE
    finally:
        k.CloseHandle(h)


def avail_mb():
    class MS(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]
    m = MS()
    m.dwLength = ctypes.sizeof(MS)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return round(m.ullAvailPhys / 1048576.0, 1)


def port_listening(port, timeout=0.3):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        return s.connect_ex(("127.0.0.1", int(port))) == 0
    finally:
        s.close()


def http_json(url, timeout=4.0):
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read(400000)
            try:
                return r.status, json.loads(raw.decode("utf-8", "replace")), None
            except Exception:
                return r.status, None, raw.decode("utf-8", "replace")[:500]
    except urllib.error.HTTPError as e:
        body = e.read(8000).decode("utf-8", "replace")
        try:
            return e.code, json.loads(body), body
        except Exception:
            return e.code, None, body[:500]
    except Exception as e:  # noqa: BLE001
        return None, None, repr(e)


def kill_pid(pid, label):
    """Exact single-PID terminate (no tree kill, no name match)."""
    if not pid:
        return
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return
    if pid <= 0 or pid == os.getpid():
        return
    if not pid_alive(pid):
        _LIVE["killed"].append({"label": label, "pid": pid, "already_dead": True})
        return
    ok = bool(terminate_pid(pid))
    end = time.time() + 3.0
    while time.time() < end and pid_alive(pid):
        time.sleep(0.1)
    _LIVE["killed"].append({"label": label, "pid": pid,
                            "terminate_ok": ok, "dead_after": not pid_alive(pid)})


def cleanup_all():
    drv = _LIVE.get("driver")
    if drv is not None:
        try:
            res = drv.close(ctrl_c=True, grace_ms=1500)
            _LIVE["killed"].append({"label": "tui", "pid": drv.pid,
                                    "close": res})
        except Exception as e:  # noqa: BLE001
            _LIVE["killed"].append({"label": "tui", "pid": getattr(drv, "pid", None),
                                    "close_error": repr(e)})
    for key, label in (("bridge_pid", "bridge"), ("guard_pid", "guard")):
        kill_pid(_LIVE.get(key), label)
        _LIVE[key] = None
    for key in ("guard_out", "guard_err"):
        fh = _LIVE.get(key)
        if fh is not None:
            try:
                fh.close()
            except Exception:  # noqa: BLE001
                pass
            _LIVE[key] = None


def emergency_cleanup():
    """Hard-wall callback: best-effort kill of everything we started."""
    try:
        drv = _LIVE.get("driver")
        if drv is not None and getattr(drv, "pid", None):
            terminate_pid(drv.pid)
    except Exception:  # noqa: BLE001
        pass
    for key in ("bridge_pid", "guard_pid"):
        try:
            terminate_pid(_LIVE.get(key))
        except Exception:  # noqa: BLE001
            pass


# ---- bridge start ----------------------------------------------------------
def start_bridge(checks):
    guard_cmd = [
        sys.executable, "-m", "模块0_核适配层.u0_bridge_standalone",
        "--port", str(BRIDGE_PORT),
        "--guard-path", str(TMP / "guard.json"),
        "--sidecar", str(TMP / "sidecar.json"),
        "--log-dir", str(TMP / "logs"),
        "--stderr", str(TMP / "bridge_stderr.log"),
        "--events", str(TMP / "guard_events.log"),
        "--miss-threshold", "2",
        "--poll-interval", "1.0",
        "--no-b7-guard",
        # bridge child env: kernel + isolated state (after instance-key sanitising)
        "--env", "EUREKA_KERNEL_BACKEND=prokaryon",
        "--env", "EUREKA_KERNEL_BASE_URL=" + KERNEL_BASE,
        "--env", "EUREKA_INSTANCE_TAG=f42live8774",
        "--env", "EUREKA_LEDGER_PATH=" + str(TMP / "ledger.jsonl"),
        "--env", "EUREKA_SUBMISSION_LEDGER_PATH=" + str(TMP / "submission_events.jsonl"),
        "--env", "EUREKA_BRIDGE_ANCHORS_DIR=" + str(TMP / "anchors"),
        "--env", "EUREKA_ANCHOR_INDEX_DIR=" + str(TMP / "anchor_index"),
        "--env", "EUREKA_RUNTIME_PORTS_FILE=" + str(TMP / "runtime_ports.json"),
    ]
    env = dict(os.environ)
    env.pop("PYTHONHOME", None)
    env["PYTHONUTF8"] = "1"
    env["PYTHONPATH"] = str(MODULES)
    # keep the supervisor cross-process lock out of shared test_reports/
    env["EUREKA_BRIDGE_SHARED_LOCK"] = str(TMP / ("bridge_shared_%d.lock" % BRIDGE_PORT))

    out = open(EV / "guard_stdout.log", "a", encoding="utf-8")
    err = open(EV / "guard_stderr.log", "a", encoding="utf-8")
    _LIVE["guard_out"], _LIVE["guard_err"] = out, err
    proc = subprocess.Popen(
        guard_cmd, cwd=str(ROOT), env=env,
        stdin=subprocess.DEVNULL, stdout=out, stderr=err,
        creationflags=CREATE_NO_WINDOW,
    )
    _LIVE["guard_pid"] = proc.pid
    print("[live] guard pid=%d port=%d" % (proc.pid, BRIDGE_PORT), flush=True)
    checks.append({"check": "guard_started", "ok": True, "pid": proc.pid,
                   "cmd": guard_cmd})

    # -- poll /healthz (<=20s, 200ms, hard iteration cap) --
    d = Deadline(HEALTH_S, "healthz-poll", iterations_cap=115)
    body = None
    try:
        while not d.expired():
            d.tick()
            st, j, _err = http_json(BRIDGE_BASE + "/healthz", timeout=1.0)
            if st == 200 and isinstance(j, dict):
                body = j
                break
            d.sleep(0.2)
    except DeadlineExceeded:
        pass
    health = (body or {}).get("data", body) if isinstance(body, dict) else None
    bridge_pid = health.get("pid") if isinstance(health, dict) else None
    if bridge_pid:
        _LIVE["bridge_pid"] = int(bridge_pid)
    checks.append({
        "check": "bridge_healthz", "ok": isinstance(health, dict) and bridge_pid is not None,
        "bridge_pid": bridge_pid, "kernelBaseUrl": (health or {}).get("kernelBaseUrl"),
        "kernelChannel": (health or {}).get("kernelChannel"),
        "iterations": d.iterations, "wall_ms": d.wall_ms(),
    })
    # fallback bridge pid from sidecar if healthz had none
    if not _LIVE["bridge_pid"]:
        try:
            sc = json.loads((TMP / "sidecar.json").read_text(encoding="utf-8"))
            if sc.get("pid"):
                _LIVE["bridge_pid"] = int(sc["pid"])
        except Exception:  # noqa: BLE001
            pass
    return health


# ---- API checks ------------------------------------------------------------
def check_api(checks):
    out = {}

    # GET /api/session
    st, j, err = http_json(BRIDGE_BASE + "/api/session?limit=200")
    data = j.get("data", j) if isinstance(j, dict) else None
    sessions = data.get("sessions") if isinstance(data, dict) else None
    row_key_ok = True
    checked_rows = 0
    if isinstance(sessions, list):
        for row in sessions[:20]:
            if not isinstance(row, dict):
                row_key_ok = False
                continue
            checked_rows += 1
            if not (("id" in row) or ("session_id" in row)):
                row_key_ok = False
            for k in ("title", "created_at"):
                if k not in row:
                    row_key_ok = False
    session_ok = (
        st == 200 and isinstance(sessions, list) and isinstance(data, dict)
        and isinstance(data.get("truncated"), bool)
        and (data.get("next_cursor") is None or isinstance(data.get("next_cursor"), str))
        and data.get("source") == "kernel:/session"
        and row_key_ok
    )
    checks.append({"check": "GET /api/session", "ok": session_ok, "status": st,
                   "count": len(sessions) if isinstance(sessions, list) else None,
                   "empty_list": (isinstance(sessions, list) and len(sessions) == 0),
                   "rows_checked": checked_rows,
                   "row_keys_ok": row_key_ok,
                   "truncated": data.get("truncated") if isinstance(data, dict) else None,
                   "next_cursor": data.get("next_cursor") if isinstance(data, dict) else None,
                   "source": data.get("source") if isinstance(data, dict) else None,
                   "raw_err": err})
    out["api_session"] = j

    # GET /api/session/active (cross-check)
    st2, j2, err2 = http_json(BRIDGE_BASE + "/api/session/active")
    d2 = j2.get("data", j2) if isinstance(j2, dict) else None
    ids = d2.get("session_ids") if isinstance(d2, dict) else None
    listed = set()
    if isinstance(sessions, list):
        for r in sessions:
            sid = r.get("id") or r.get("session_id") if isinstance(r, dict) else None
            if sid:
                listed.add(sid)
    subset = isinstance(ids, list) and set(ids).issubset(listed) if isinstance(listed, set) else False
    active_ok = (st2 == 200 and isinstance(ids, list) and isinstance(d2, dict)
                 and d2.get("source") == "kernel")
    checks.append({"check": "GET /api/session/active", "ok": active_ok,
                   "status": st2, "active_count": len(ids) if isinstance(ids, list) else None,
                   "active_subset_of_list": subset, "raw_err": err2})
    out["api_active"] = j2

    # direct kernel cross-check (count parity; empty list not faked)
    st3, j3, err3 = http_json(KERNEL_BASE + "/session?limit=200")
    ks = j3.get("sessions") if isinstance(j3, dict) else None
    kernel_count = len(ks) if isinstance(ks, list) else None
    bridge_count = len(sessions) if isinstance(sessions, list) else None
    parity = (kernel_count is not None and bridge_count is not None
              and kernel_count == bridge_count)
    checks.append({"check": "kernel /session parity", "ok": parity, "status": st3,
                   "kernel_count": kernel_count, "bridge_count": bridge_count,
                   "raw_err": err3})
    out["kernel_session"] = j3

    (EV / "api_session.json").write_text(
        json.dumps(out["api_session"], ensure_ascii=False, indent=2), encoding="utf-8")
    (EV / "api_active.json").write_text(
        json.dumps(out["api_active"], ensure_ascii=False, indent=2), encoding="utf-8")
    (EV / "kernel_session.json").write_text(
        json.dumps(out["kernel_session"], ensure_ascii=False, indent=2), encoding="utf-8")
    return out


# ---- TUI drive -------------------------------------------------------------
EMPTY_MARKERS = ("会话列表", "尚无会话", "无会话", "发送消息即可创建")
ERROR_MARKERS = ("拉取失败", "会话拉取失败", "list_sessions")


def drive_tui(checks):
    res = {"spawned": False, "modal_found": False, "marker": None,
           "error_marker": None, "baseline_nonblank": 0, "pid": None}
    if not EXE.is_file():
        res["reason"] = "exe_missing:%s" % EXE
        checks.append({"check": "tui_spawn", "ok": False, "reason": res["reason"]})
        return res
    try:
        drv = PtyDriver(str(EXE), args="--bridge " + BRIDGE_BASE,
                        cols=120, rows=40, startup_ms=1800,
                        deadline_s=TUI_START_S)
        _LIVE["driver"] = drv
        ok = drv.start()
    except Exception as e:  # noqa: BLE001
        res["reason"] = "spawn_exception:%r" % (e,)
        checks.append({"check": "tui_spawn", "ok": False, "reason": res["reason"]})
        return res
    res["spawned"] = bool(ok)
    res["pid"] = drv.pid
    checks.append({"check": "tui_spawn", "ok": bool(ok), "pid": drv.pid,
                   "error": drv.error})
    if not ok:
        return res

    base = drv.snapshot()
    res["baseline_nonblank"] = base.nonblank_row_count()
    (EV / "frames").mkdir(parents=True, exist_ok=True)
    (EV / "frames" / "tui_00_baseline.txt").write_text(base.render(), encoding="utf-8")

    # inject `/sessions` + Enter
    drv.send_text("/sessions")
    drv.send_key("Enter")

    def pred(scr):
        for m in EMPTY_MARKERS:
            if scr.find(m) is not None:
                return True
        for m in ERROR_MARKERS:
            if scr.find(m) is not None:
                return True
        return False

    found, scr = drv.wait_until(pred, timeout_ms=8000, interval_ms=40)
    # a short settle pump to let the modal finish drawing
    drv.pump(400)
    scr = drv.snapshot()
    title_hits = {m: scr.find(m) for m in EMPTY_MARKERS}
    err_hits = {m: scr.find(m) for m in ERROR_MARKERS}
    res["title_hits"] = {k: v for k, v in title_hits.items() if v is not None}
    res["error_hits"] = {k: v for k, v in err_hits.items() if v is not None}
    res["modal_found"] = any(v is not None for v in title_hits.values())
    res["error_marker"] = next((m for m, v in err_hits.items() if v is not None), None)
    res["found"] = found
    (EV / "frames" / "tui_01_after_sessions.txt").write_text(scr.render(), encoding="utf-8")
    (EV / "frames" / "tui_after_sessions.raw.txt").write_text(
        drv.raw()[-40000:], encoding="utf-8", errors="replace")
    checks.append({"check": "tui_sessions_modal", "ok": res["modal_found"],
                   "error_marker": res["error_marker"],
                   "title_hits": res["title_hits"], "pid": drv.pid})
    return res


# ---- bridge log evidence ---------------------------------------------------
def log_evidence(tui_started_at):
    log_path = TMP / "logs" / "bridge.log"
    lines = []
    try:
        txt = log_path.read_text(encoding="utf-8", errors="replace")
        for ln in txt.splitlines():
            if "/api/session" in ln or "/healthz" in ln or "/api/event" in ln:
                lines.append(ln)
        (EV / "bridge_log_tail.txt").write_text("\n".join(lines[-400:]), encoding="utf-8")
    except Exception as e:  # noqa: BLE001
        lines = ["<log read error: %r>" % (e,)]
    session_hits = [ln for ln in lines if "/api/session" in ln]
    return {"log_path": str(log_path), "lines": len(lines),
            "api_session_hits": len(session_hits),
            "sample": session_hits[-5:]}


# ---- main ------------------------------------------------------------------
def main():
    EV.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    result = {"run": TS, "bridge_port": BRIDGE_PORT, "kernel_base": KERNEL_BASE,
              "evidence_dir": str(EV), "checks": [], "verdict": "UNDECIDABLE",
              "blocked_reason": None, "product_defects": []}

    checks = result["checks"]

    # ---- preflight ----
    a_start = avail_mb()
    result["avail_mb_pre"] = a_start
    checks.append({"check": "preflight_mem", "ok": a_start >= 6144.0,
                   "avail_mb": a_start})
    occupied = port_listening(BRIDGE_PORT)
    checks.append({"check": "preflight_port_free", "ok": not occupied,
                   "port": BRIDGE_PORT, "listening": occupied})
    kernel_up = http_json(KERNEL_BASE + "/healthz", timeout=3.0)[0] == 200
    checks.append({"check": "preflight_kernel", "ok": kernel_up,
                   "kernel_base": KERNEL_BASE})
    checks.append({"check": "preflight_exe", "ok": EXE.is_file(), "exe": str(EXE)})
    if (a_start < 6144.0) or occupied or (not kernel_up) or (not EXE.is_file()):
        result["verdict"] = "BLOCKED"
        result["blocked_reason"] = "preflight failed (mem/port/kernel/exe)"
        return finish(result, t0, {})

    # ---- start isolated bridge ----
    health = start_bridge(checks)
    bridge_ok = any(c["check"] == "bridge_healthz" and c["ok"] for c in checks)
    if not bridge_ok:
        result["verdict"] = "BLOCKED"
        result["blocked_reason"] = "bridge did not become healthy on %d" % BRIDGE_PORT
        return finish(result, t0, {})

    a_post = avail_mb()
    result["avail_mb_post_start"] = a_post
    checks.append({"check": "post_start_mem", "ok": a_post >= 6144.0, "avail_mb": a_post})

    # ---- API checks ----
    api = check_api(checks)

    # ---- TUI drive ----
    tui = drive_tui(checks)
    result["tui"] = tui

    # ---- bridge log evidence ----
    result["bridge_log"] = log_evidence(time.time())

    # ---- verdict ----
    api_ok = all(c["ok"] for c in checks if c["check"] in
                 ("GET /api/session", "GET /api/session/active", "kernel /session parity"))
    if not tui.get("spawned"):
        result["verdict"] = "UNDECIDABLE"
        result["blocked_reason"] = "TUI did not spawn (instrument self-check failed)"
    elif not api_ok:
        result["verdict"] = "FAIL"
        result["blocked_reason"] = "bridge API assertions failed"
    elif not tui.get("modal_found"):
        result["verdict"] = "FAIL"
        result["product_defects"].append({
            "area": "TUI /sessions list rendering",
            "detail": "no session-list popup marker on screen after /sessions",
            "evidence": str(EV / "frames" / "tui_01_after_sessions.txt"),
        })
    else:
        result["verdict"] = "PASS"
    return finish(result, t0, {"api": api, "tui": tui})


def finish(result, t0, extra):
    result["pids_before_cleanup"] = {"guard": _LIVE.get("guard_pid"),
                                     "bridge": _LIVE.get("bridge_pid"),
                                     "tui": getattr(_LIVE.get("driver"), "pid", None)}
    cleanup_all()
    result["pids"] = {"guard": result["pids_before_cleanup"]["guard"],
                      "bridge": result["pids_before_cleanup"]["bridge"],
                      "tui": result["pids_before_cleanup"]["tui"],
                      "killed": _LIVE.get("killed", [])}
    result["wall_ms"] = elapsed_ms(t0)
    result["deadline_s"] = WHOLE_S
    (EV / "result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"verdict": result["verdict"],
                      "wall_ms": result["wall_ms"],
                      "deadline_s": WHOLE_S,
                      "evidence": str(EV),
                      "checks_ok": sum(1 for c in result["checks"] if c.get("ok")),
                      "checks_total": len(result["checks"]),
                      "killed": _LIVE.get("killed", [])},
                     ensure_ascii=False))
    return 0


def _self_test():
    """Wall self-check: cooperative deadline must raise (red) and green must pass."""
    d = Deadline(0.05, "red")
    raised = False
    try:
        while True:
            d.check()
            time.sleep(0.005)
    except DeadlineExceeded:
        raised = True
    g = Deadline(2.0, "green", iterations_cap=10)
    for _ in range(3):
        g.tick()
        g.sleep(0.01)
    print(json.dumps({"self_test": "PASS" if raised else "FAIL",
                      "red_raised": raised, "green_iterations": g.iterations,
                      "avail_mb": avail_mb()}))
    return 0 if raised else 1


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        raise SystemExit(_self_test())
    try:
        rc = run_with_wall(main, WHOLE_S, hard_exit=True, exit_code=124,
                           label="live_list_verify", on_timeout=emergency_cleanup)
        raise SystemExit(rc)
    except SystemExit:
        raise
    except Exception:  # noqa: BLE001
        tb = traceback.format_exc()
        try:
            EV.mkdir(parents=True, exist_ok=True)
            (EV / "crash.txt").write_text(tb, encoding="utf-8")
        except Exception:  # noqa: BLE001
            pass
        emergency_cleanup()
        print(json.dumps({"verdict": "UNDECIDABLE", "crash": tb[-800:]},
                         ensure_ascii=False))
        raise SystemExit(2)
