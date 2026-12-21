# -*- coding: utf-8 -*-
"""R17-RERUN-V4 -- P5 same-stack child-stop n>=21 segmented runner (leaf N).

Deliverable: SCRIPT ONLY. This leaf does not execute sampling and never starts/stops the
running dev-70 stack. Budgets, stop conditions and the four-value merge are documented in
the generated REPORT.md template and enforced by the code-level wall below.

Scope (CONTRACT_V4 §1/§3):
  P5-ss = child-stop on the SAME offset-70 stack via
      test_reports/r17/_harness/stop_pilot_r17.py --mode child-stop --leaf-ping-n 25
  target = busy child session; oracle = that child's terminal + DOM flip.
  Root-stop samples are NEVER mixed into this denominator.

Entry: F40 adapter + `--mdlt-gate hard` + registered manifest
  .opencode/skills/mdlt-machinery/references/manifests/r17add_dtotal_child_stop_n21.md
(case 120 / whole 300 / step 30 / stall 30, --approved-overrun --approval-ref
R17-RERUN-V4-N21).

VALID (CONTRACT_V4 §5, frozen): verdict PASS + pointer_mode real + dom_click_used False +
trusted_n>=2 + hit.inAnchor True + t_stop_from_trusted True + target terminal count==1 +
D_total not None + identity_ms<=2. max_node>=10 is NOT required for child-stop.

Target terminal evidence: stop_pilot_r17 v1 records the ROOT terminal, so this runner reads
the TARGET child's terminal count from the kernel truth DB (read-only), mapping
cherry id -> agent_session_id via agents.db. Missing mapping/DB => sample invalid with an
explicit `other:target_terminal_unavailable`, never fabricated.

Thresholds: report the child D_total distribution only. When valid_n>=21, p50<300ms AND
p95<300ms = PASS; any >=300ms = FAIL (canonical child-stop criterion, same target only).
Root-stop thresholds do not apply here.

Four values / STALL / TIMEOUT: identical discipline to the root runner; see STOP_CONDITIONS.

CLI:
  python test_reports/r17_rerun_v4_20261122/_harness/run_p5_ss_n21_v4.py --check-only
  python .../run_p5_ss_n21_v4.py --extract-check <stop_pilot.json>
  python .../run_p5_ss_n21_v4.py --batch-name <NAME> [--max-segments N] [--max-attempts N]
  python .../run_p5_ss_n21_v4.py            # actual sampling run (not run by leaf N)

Env passthrough (operator-provided, never hardcoded here):
  EUREKA_LEASE_TTL_MS / EUREKA_KERNEL_CONFIG_PATH / EUREKA_EXEC_CONFIG /
  EUREKA_KERNEL_WRITE_LAG_MS_MAX / TASK_MAX_DEPTH / MAX_TOOL_ROUNDS / MAX_MODEL_CALLS
  are copied verbatim into every controlled-restart env (kernel_launcher / start_dev /
  launch_dev70 / bridge) and are re-applied on each restart. Absent keys are not
  injected. Evidence records only key + set/not-set (never the value).
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request

ROOT = r"D:\eureka_agent"
V4_REL = os.path.join("test_reports", "r17_rerun_v4_20261122")
BATCH_NAME = "P5_SS_N21V4"
DEFAULT_BATCH_NAME = BATCH_NAME
OUT_ROOT = os.path.join(ROOT, V4_REL, "runs", BATCH_NAME)
SAMPLES_PATH = os.path.join(OUT_ROOT, "samples.jsonl")
SEGMENTS_PATH = os.path.join(OUT_ROOT, "segments.jsonl")
SUMMARY_PATH = os.path.join(OUT_ROOT, "SUMMARY.json")
REPORT_PATH = os.path.join(OUT_ROOT, "REPORT.md")
CDP_HEALTH_PATH = os.path.join(OUT_ROOT, "cdp_health.jsonl")
DRIVER_LOG_DIR = os.path.join(OUT_ROOT, "_driver_logs")
SEG_EVIDENCE_ROOT = os.path.join(OUT_ROOT, "_segments")
CACHE_PATH = os.path.join(OUT_ROOT, "cdp_page_cache.json")

ADAPTER = os.path.join(ROOT, "test_reports", "_harness", "test_entry_adapter.py")
SCRIPT = os.path.join(ROOT, "test_reports", "r17", "_harness", "stop_pilot_r17.py")
MANIFEST = os.path.join(ROOT, ".opencode", "skills", "mdlt-machinery", "references",
                        "manifests", "r17add_dtotal_child_stop_n21.md")
RUNTIME_PORTS = os.path.join(ROOT, "test_reports", "runtime_ports_dev-70.json")
START_DEV = os.path.join(ROOT, "start_dev.py")
LAUNCH_DEV = os.path.join(ROOT, "test_reports", "r17", "_harness", "launch_dev70_r17.py")
KERNEL_LAUNCHER = os.path.join(ROOT, "test_reports", "r17", "_harness",
                               "kernel_launcher_r17.py")
RUN_R17 = os.path.join(ROOT, "test_reports", "r17", "_harness", "run_r17.py")
R17_HARNESS = os.path.join(ROOT, "test_reports", "r17", "_harness")
V4_HARNESS = os.path.abspath(os.path.dirname(__file__))
for _p in (R17_HARNESS, V4_HARNESS):
    if _p not in sys.path:
        sys.path.insert(0, _p)

os.environ["R17_CDP_CACHE"] = CACHE_PATH
os.environ.setdefault("R9_CDP_PORT", "9403")
os.environ.setdefault("R9_VITE_PORT", "5243")
import rp_v3 as rp  # noqa: E402
rp.CACHE_PATH = CACHE_PATH
import v4_common as V4  # noqa: E402

INSTANCE_TAG = "dev-70"
OFFSET = 70
PORTS = {"vite": 5243, "cdp": 9403, "api": 23403, "bridge": 8781, "kernel": 23342}
INSTANCE_PORTS = (PORTS["vite"], PORTS["cdp"], PORTS["api"], PORTS["api"] + 1)
KERNEL_BASE = "http://127.0.0.1:23342"
CHERRY_DB = os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                         "userData-70", "Data", "agents.db")
TRUTH_DB = os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                        "kernel-data-70", "truth_eureka.db")
SHARED_FORBIDDEN_PORTS = {4096, 8770, 8779, 23333, 23336}

TARGET_VALID = 21
MAX_SEGMENTS = 8
MAX_ATTEMPTS = 60
DEFAULT_MAX_SEGMENTS = MAX_SEGMENTS
DEFAULT_MAX_ATTEMPTS = MAX_ATTEMPTS
WALL_BUDGET_S = 3600
SEGMENT_MAX_CASES = 6
CASE_TIMEOUT_S = 310
RESTART_RESERVE_S = 600
ADAPTER_CASE_WALL_S = 120
ADAPTER_WHOLE_WALL_S = 300
ADAPTER_STEP_WALL_S = 30
ADAPTER_STALL_S = 30
APPROVAL_REF = "R17-RERUN-V4-N21"
INTER_CASE_SLEEP_S = 5
LEAF_PING_N = 25

# Operator-provided env knobs that must survive into every controlled restart
# (kernel_launcher / start_dev / launch_dev70 / bridge). This runner never invents
# their values: absent keys are NOT injected; present keys are copied verbatim.
PASSTHROUGH_ENV_KEYS = (
    "EUREKA_LEASE_TTL_MS",
    "EUREKA_KERNEL_CONFIG_PATH",
    "EUREKA_EXEC_CONFIG",
    "EUREKA_KERNEL_WRITE_LAG_MS_MAX",
    "TASK_MAX_DEPTH",
    "MAX_TOOL_ROUNDS",
    "MAX_MODEL_CALLS",
)
ARGS_EFFECTIVE = {}

CDP_GATE_CONSEC = 2
CDP_GATE_TIMEOUT_S = 5.0
CDP_GATE_INTERVAL_S = 2.0
CDP_GATE_MAX_WAIT_S = 60.0
POST_RECOVER_MAX_S = 45.0
POST_RECOVER_INTERVAL_S = 2.0
MAX_CACHE_FAILS = 3
MAX_CDP_DEAD_SEGMENTS = 3

CHILD_P50_BAR_MS = 300.0
CHILD_P95_BAR_MS = 300.0

AVAIL_FLOOR_MB = 6144
RSS_LIMIT_MB = 1024
CREATE_NO_WINDOW = 0x08000000

STOP_TIMEOUT_S = 180
PORTS_FREE_TIMEOUT_S = 60
KERNEL_LAUNCH_TIMEOUT_S = 200
BRIDGE_LAUNCH_TIMEOUT_S = 260
DEV_LAUNCH_TIMEOUT_S = 300
READY_TIMEOUT_S = 90

STOP_CONDITIONS = {
    "adapter_case_wall_s": ADAPTER_CASE_WALL_S,
    "adapter_whole_wall_s": ADAPTER_WHOLE_WALL_S,
    "adapter_step_wall_s": ADAPTER_STEP_WALL_S,
    "adapter_stall_s": ADAPTER_STALL_S,
    "runner_wall_s": WALL_BUDGET_S,
    "max_segments": MAX_SEGMENTS,
    "max_attempts": MAX_ATTEMPTS,
    "segment_case_cap": SEGMENT_MAX_CASES,
    "max_cache_seed_failures": MAX_CACHE_FAILS,
    "max_consecutive_cdp_dead_segments": MAX_CDP_DEAD_SEGMENTS,
    "pre_case_cdp_gate": "/json/version %d consecutive OK, %.0fs timeout, %.0fs interval, <=%.0fs"
                         % (CDP_GATE_CONSEC, CDP_GATE_TIMEOUT_S, CDP_GATE_INTERVAL_S,
                            CDP_GATE_MAX_WAIT_S),
    "post_case_recovery_s": POST_RECOVER_MAX_S,
    "resource_avail_floor_mb": AVAIL_FLOOR_MB,
    "resource_rss_limit_mb": RSS_LIMIT_MB,
    "child_p50_bar_ms": CHILD_P50_BAR_MS,
    "child_p95_bar_ms": CHILD_P95_BAR_MS,
    "on_stall_or_timeout": "invalid sample (invalid(other:adapter_timeout) or cdp_unstable); "
                           "run-level folded into UNDECIDABLE, never a fifth value",
    "blind_retry": "forbidden; recovery is bounded and a segment restart is controlled",
}


# ---------------------------------------------------------------- run config
def env_passthrough_report(source=None) -> dict:
    """Key -> is-set (bool) only; values are never printed into evidence."""
    src = os.environ if source is None else source
    return {k: bool(str(src.get(k) or "")) for k in PASSTHROUGH_ENV_KEYS}


def apply_env_passthrough(target: dict, source=None) -> dict:
    """Copy operator-provided knobs verbatim; absent/empty keys are not injected."""
    src = os.environ if source is None else source
    for key in PASSTHROUGH_ENV_KEYS:
        val = src.get(key)
        if val is not None and str(val) != "":
            target[key] = val
    return target


def configure_run(batch_name=None, max_segments=None, max_attempts=None) -> dict:
    """Bind this run to runs/<batch-name> plus optional budget overrides.

    Defaults are unchanged (DEFAULT_*). Reusing an output directory is refused by
    run_batch; --check-only only reports the effective args.
    """
    global BATCH_NAME, OUT_ROOT, SAMPLES_PATH, SEGMENTS_PATH, SUMMARY_PATH
    global REPORT_PATH, CDP_HEALTH_PATH, DRIVER_LOG_DIR, SEG_EVIDENCE_ROOT
    global CACHE_PATH, MAX_SEGMENTS, MAX_ATTEMPTS

    if batch_name is not None:
        name = str(batch_name).strip()
        reserved = ({"CON", "PRN", "AUX", "NUL"}
                    | {"COM%d" % i for i in range(1, 10)}
                    | {"LPT%d" % i for i in range(1, 10)})
        if (not name or name in (".", "..")
                or any(ch in name for ch in '\\/:*?"<>|')
                or any(ord(ch) < 32 for ch in name)
                or name.endswith((" ", "."))
                or name.split(".")[0].upper() in reserved):
            raise ValueError(
                "invalid --batch-name: %r (path separators/relative names rejected)"
                % (batch_name,))
        BATCH_NAME = name
    OUT_ROOT = os.path.join(ROOT, V4_REL, "runs", BATCH_NAME)
    SAMPLES_PATH = os.path.join(OUT_ROOT, "samples.jsonl")
    SEGMENTS_PATH = os.path.join(OUT_ROOT, "segments.jsonl")
    SUMMARY_PATH = os.path.join(OUT_ROOT, "SUMMARY.json")
    REPORT_PATH = os.path.join(OUT_ROOT, "REPORT.md")
    CDP_HEALTH_PATH = os.path.join(OUT_ROOT, "cdp_health.jsonl")
    DRIVER_LOG_DIR = os.path.join(OUT_ROOT, "_driver_logs")
    SEG_EVIDENCE_ROOT = os.path.join(OUT_ROOT, "_segments")
    CACHE_PATH = os.path.join(OUT_ROOT, "cdp_page_cache.json")

    if max_segments is not None:
        if int(max_segments) < 1:
            raise ValueError("--max-segments must be >= 1")
        MAX_SEGMENTS = int(max_segments)
    if max_attempts is not None:
        if int(max_attempts) < 1:
            raise ValueError("--max-attempts must be >= 1")
        MAX_ATTEMPTS = int(max_attempts)

    STOP_CONDITIONS["max_segments"] = MAX_SEGMENTS
    STOP_CONDITIONS["max_attempts"] = MAX_ATTEMPTS
    os.environ["R17_CDP_CACHE"] = CACHE_PATH
    rp.CACHE_PATH = CACHE_PATH
    ARGS_EFFECTIVE.clear()
    ARGS_EFFECTIVE.update({
        "batch_name": BATCH_NAME,
        "out_root": OUT_ROOT,
        "max_segments": MAX_SEGMENTS,
        "max_attempts": MAX_ATTEMPTS,
        "defaults": {"batch_name": DEFAULT_BATCH_NAME,
                     "max_segments": DEFAULT_MAX_SEGMENTS,
                     "max_attempts": DEFAULT_MAX_ATTEMPTS},
        "env_passthrough_keys": list(PASSTHROUGH_ENV_KEYS),
        "env_passthrough": env_passthrough_report(),
        "env_passthrough_note": "keys + set/not-set only; values never recorded",
    })
    return dict(ARGS_EFFECTIVE)


# ---------------------------------------------------------------- resources
def _avail_mb() -> float:
    try:
        import psutil
        return round(psutil.virtual_memory().available / 1048576.0, 1)
    except Exception:  # noqa: BLE001
        return 0.0


def _self_rss_mb() -> float:
    try:
        import psutil
        return round(psutil.Process(os.getpid()).memory_info().rss / 1048576.0, 1)
    except Exception:  # noqa: BLE001
        return 0.0


# ---------------------------------------------------------------- CDP HTTP face
def cdp_version_once(timeout: float = CDP_GATE_TIMEOUT_S) -> dict:
    url = "http://127.0.0.1:%d/json/version" % PORTS["cdp"]
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            body = json.loads(r.read().decode("utf-8", "replace"))
        return {"ok": True, "status": getattr(r, "status", 200), "ms": round(
            (time.monotonic() - t0) * 1000, 1), "body": body, "error": None}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "status": None, "ms": round((time.monotonic() - t0) * 1000, 1),
                "body": None, "error": "%s:%s" % (type(exc).__name__, str(exc)[:160])}


def cdp_gate(consecutive: int = CDP_GATE_CONSEC,
             max_wait_s: float = CDP_GATE_MAX_WAIT_S) -> dict:
    t0 = time.monotonic()
    streak = 0
    attempts = []
    while True:
        one = cdp_version_once()
        attempts.append(one)
        streak = streak + 1 if one["ok"] else 0
        if streak >= consecutive:
            return {"ok": True, "attempts_n": len(attempts), "streak": streak,
                    "waited_ms": round((time.monotonic() - t0) * 1000, 1),
                    "attempts": attempts[-4:]}
        if time.monotonic() - t0 >= max_wait_s:
            return {"ok": False, "attempts_n": len(attempts), "streak": streak,
                    "waited_ms": round((time.monotonic() - t0) * 1000, 1),
                    "attempts": attempts[-4:]}
        time.sleep(CDP_GATE_INTERVAL_S)


def recover_cdp(max_s: float = POST_RECOVER_MAX_S) -> dict:
    t0 = time.monotonic()
    reads = []
    while True:
        one = cdp_version_once()
        reads.append(one)
        if one["ok"]:
            return {"ok": True, "recovered": True, "reads_n": len(reads),
                    "waited_ms": round((time.monotonic() - t0) * 1000, 1), "last": one}
        if time.monotonic() - t0 >= max_s:
            return {"ok": False, "recovered": False, "reads_n": len(reads),
                    "waited_ms": round((time.monotonic() - t0) * 1000, 1), "last": one}
        time.sleep(POST_RECOVER_INTERVAL_S)


# ---------------------------------------------------------------- WS cache bypass
def _cache_present() -> bool:
    return rp.cached_page() is not None


def seed_cache(reason: str = "") -> dict:
    try:
        if os.path.isfile(rp.CACHE_PATH):
            os.remove(rp.CACHE_PATH)
    except OSError:
        pass
    t0 = time.monotonic()
    r = rp.cache_page_from_json(port=PORTS["cdp"], url_substr="#/agents")
    r["wall_ms"] = round((time.monotonic() - t0) * 1000, 1)
    r["reason_tag"] = reason
    r["cache_path"] = rp.CACHE_PATH
    r["cache_present"] = _cache_present()
    return r


_WS_LOOP = asyncio.new_event_loop()


def ws_alive(timeout_eval: float = 5.0) -> dict:
    if not _cache_present():
        return {"ok": False, "error": "cache_missing", "cache_used": False}
    out = {"ok": False, "cache_used": True, "href": None, "connect_ms": None,
           "eval_ms": None, "error": None}
    t0 = time.monotonic()

    async def _run():
        async with rp.open_cdp() as cdp:
            t1 = time.monotonic()
            href = await cdp.eval("location.href", timeout=timeout_eval)
            return t1, href

    try:
        t1, href = _WS_LOOP.run_until_complete(asyncio.wait_for(_run(), timeout=40.0))
        out.update(ok=True, href=href, connect_ms=round((t1 - t0) * 1000, 1),
                   eval_ms=round((time.monotonic() - t1) * 1000, 1))
    except Exception as exc:  # noqa: BLE001
        out["error"] = "%s:%s" % (type(exc).__name__, str(exc)[:240])
        out["wall_ms"] = round((time.monotonic() - t0) * 1000, 1)
    return out


# ---------------------------------------------------------------- basic io
def _read_json(path):
    try:
        with open(path, "r", encoding="utf-8-sig") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return None


def _write_json(path: str, obj) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def _append_jsonl(path: str, obj) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(obj, ensure_ascii=False) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def _utc_stamp() -> str:
    return time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())


def _log(msg: str) -> None:
    print("[%s] %s" % (time.strftime("%Y-%m-%dT%H:%M:%S"), msg), flush=True)


def _port_open(port: int, timeout: float = 1.0) -> bool:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        s.connect(("127.0.0.1", port))
        return True
    except Exception:  # noqa: BLE001
        return False
    finally:
        s.close()


def _http_json(url: str, timeout: float = 6.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8", "replace"))
    except Exception as exc:  # noqa: BLE001
        return None, {"error": "%s:%s" % (type(exc).__name__, str(exc)[:160])}


def _kill_tree(pid: int) -> dict:
    try:
        p = subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"],
                           capture_output=True, timeout=30,
                           creationflags=CREATE_NO_WINDOW)
        return {"ok": p.returncode == 0, "rc": p.returncode}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": "%s:%s" % (type(exc).__name__, str(exc)[:160])}


def _run_bounded(cmd, env, timeout_s, cwd=ROOT, log_dir=None, tag="cmd"):
    if log_dir:
        os.makedirs(log_dir, exist_ok=True)
    out_path = os.path.join(log_dir, tag + ".stdout.txt") if log_dir else None
    err_path = os.path.join(log_dir, tag + ".stderr.txt") if log_dir else None
    t0 = time.monotonic()
    timed_out = False
    rc = None
    try:
        of = open(out_path, "wb") if out_path else subprocess.DEVNULL
        ef = open(err_path, "wb") if err_path else subprocess.DEVNULL
        try:
            proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                    stdout=of, stderr=ef,
                                    creationflags=CREATE_NO_WINDOW)
        finally:
            if out_path:
                of.close()
            if err_path:
                ef.close()
    except Exception as exc:  # noqa: BLE001
        return {"cmd": cmd, "rc": None, "timed_out": False, "wall_s": 0.0,
                "error": "%s:%s" % (type(exc).__name__, str(exc)[:200])}
    try:
        rc = proc.wait(timeout=timeout_s)
    except subprocess.TimeoutExpired:
        timed_out = True
        _kill_tree(proc.pid)
        try:
            rc = proc.wait(timeout=20)
        except Exception:  # noqa: BLE001
            rc = None
    wall = round(time.monotonic() - t0, 2)
    out_s = ""
    err_s = ""
    if out_path and os.path.isfile(out_path):
        with open(out_path, "r", encoding="utf-8", errors="replace") as fh:
            out_s = fh.read()
    if err_path and os.path.isfile(err_path):
        with open(err_path, "r", encoding="utf-8", errors="replace") as fh:
            err_s = fh.read()
    parsed = None
    for line in reversed(out_s.splitlines()):
        line = line.strip()
        if line.startswith("{") and line.endswith("}"):
            try:
                parsed = json.loads(line)
                break
            except Exception:  # noqa: BLE001
                continue
    if parsed is None:
        try:
            parsed = json.loads(out_s)
        except Exception:  # noqa: BLE001
            parsed = None
    return {"cmd": cmd, "rc": rc, "timed_out": timed_out, "wall_s": wall,
            "stdout_tail": out_s[-4000:], "stderr_tail": err_s[-2000:], "json": parsed}


def _restart_env(source=None) -> dict:
    # source is a test seam; production always uses the parent process env.
    env = dict(os.environ if source is None else source)
    env.update({
        "R17_OFFSET": str(OFFSET),
        "EUREKA_SPECTRUM_OFFSET": str(OFFSET),
        "EUREKA_INSTANCE_TAG": INSTANCE_TAG,
        "EUREKA_VITE_PORT": str(PORTS["vite"]),
        "EUREKA_CDP_PORT": str(PORTS["cdp"]),
        "EUREKA_API_PORT": str(PORTS["api"]),
        "EUREKA_BRIDGE_PORT": str(PORTS["bridge"]),
        "EUREKA_KERNEL_PORT": str(PORTS["kernel"]),
        "R17_VITE_PORT": str(PORTS["vite"]),
        "R17_CDP_PORT": str(PORTS["cdp"]),
        "R17_API_PORT": str(PORTS["api"]),
        "R17_BRIDGE_PORT": str(PORTS["bridge"]),
        "R17_KERNEL_PORT": str(PORTS["kernel"]),
        "R17_CDP_CACHE": CACHE_PATH,
        "R9_CDP_PORT": str(PORTS["cdp"]),
        "R9_VITE_PORT": str(PORTS["vite"]),
        "R155F_AGENTS_DB": CHERRY_DB,
        "PYTHONIOENCODING": "utf-8",
    })
    # Re-applied on every controlled restart (kernel / bridge / start_dev / launch_dev).
    return apply_env_passthrough(env)


# ---------------------------------------------------------------- readiness
def _own_stack_guard() -> dict:
    want = {"vite": 5243, "cdp": 9403, "api": 23403, "bridge": 8781, "kernel": 23342}
    checks = {k: int(PORTS.get(k) or -1) == v for k, v in want.items()}
    clash = {k: p for k, p in PORTS.items() if p in SHARED_FORBIDDEN_PORTS}
    checks["no_shared_port"] = not clash
    checks["cherry_db_is_userData_70"] = "userData-70" in CHERRY_DB
    checks["truth_db_is_kernel_data_70"] = "kernel-data-70" in TRUTH_DB
    return {"ok": all(checks.values()), "checks": checks, "shared_port_clash": clash}


def readiness() -> dict:
    out = {"ok": False, "checks": {}, "detail": {}, "guard": _own_stack_guard()}
    out["checks"]["own_stack_guard"] = out["guard"]["ok"]
    rt = _read_json(RUNTIME_PORTS) or {}
    out["detail"]["runtime_ports"] = rt
    dev_pid = int(rt.get("pid") or 0)
    out["checks"]["runtime_ports_tag"] = rt.get("instanceTag") == INSTANCE_TAG
    out["checks"]["runtime_ports_offset"] = int(rt.get("spectrumOffset") or -1) == OFFSET
    out["checks"]["runtime_ports_pid"] = dev_pid > 0
    rt_ports = rt.get("ports") or {}
    out["checks"]["runtime_ports_ports_match"] = all(
        int(rt_ports.get(k) or -1) == v for k, v in PORTS.items())
    owners = {}
    try:
        import psutil
        for c in psutil.net_connections(kind="inet"):
            if c.laddr and c.status == psutil.CONN_LISTEN and c.laddr.port in PORTS.values():
                owners.setdefault(c.laddr.port, []).append(c.pid)
    except Exception as exc:  # noqa: BLE001
        owners["error"] = "%s:%s" % (type(exc).__name__, str(exc)[:120])
    out["detail"]["owners"] = {str(k): v for k, v in owners.items()}
    out["checks"]["cdp_owner_is_dev"] = (dev_pid > 0
                                         and dev_pid in (owners.get(PORTS["cdp"]) or []))
    out["checks"]["api_owner_is_dev"] = (dev_pid > 0
                                         and dev_pid in (owners.get(PORTS["api"]) or []))
    out["checks"]["vite_listening"] = bool(owners.get(PORTS["vite"]))
    kc, kb = _http_json(KERNEL_BASE + "/healthz")
    out["detail"]["kernel_healthz"] = {"status": kc,
                                       "body": kb if isinstance(kb, dict) else None}
    out["checks"]["kernel_health_200_ready"] = bool(kc == 200 and kb
                                                    and kb.get("ok") is True
                                                    and kb.get("ready") is True)
    inst = (kb or {}).get("instance") if isinstance(kb, dict) else None
    out["detail"]["kernel_instance_offset"] = (inst or {}).get("offset") if isinstance(inst, dict) else None
    out["caveat_kernel_instance_offset"] = (
        "guardian respawn can drop /healthz instance.offset; NOT a blocker for stop_pilot "
        "(kernel ready + per-offset truth DB are the operative facts) - recorded only")
    sc, _ = _http_json(KERNEL_BASE + "/session")
    out["checks"]["kernel_session_200"] = sc == 200
    bc, bb = _http_json("http://127.0.0.1:%d/healthz" % PORTS["bridge"])
    bd = (bb or {}).get("data") if isinstance((bb or {}).get("data"), dict) else (bb or {})
    out["detail"]["bridge"] = {k: bd.get(k) for k in
                               ("pid", "kernelChannel", "kernelBaseUrl")}
    out["checks"]["bridge_up"] = bc == 200 and bool(bd.get("pid"))
    out["checks"]["bridge_kernel_channel_up"] = bd.get("kernelChannel") == "up"
    out["checks"]["bridge_points_to_kernel"] = (
        str(bd.get("kernelBaseUrl") or "").rstrip("/") == KERNEL_BASE)
    avail = _avail_mb()
    out["detail"]["avail_mb"] = avail
    out["checks"]["avail_floor"] = avail >= AVAIL_FLOOR_MB
    out["ok"] = all(out["checks"].values())
    return out


def _wait_ports_free(ports, timeout_s: int) -> dict:
    t0 = time.monotonic()
    last = {}
    while True:
        last = {str(p): _port_open(p) for p in ports}
        if not any(last.values()):
            return {"ok": True, "waited_ms": round((time.monotonic() - t0) * 1000, 1),
                    "listening": last}
        if time.monotonic() - t0 >= timeout_s:
            return {"ok": False, "waited_ms": round((time.monotonic() - t0) * 1000, 1),
                    "listening": last}
        time.sleep(1.0)


def _pids_from_detail(detail: dict) -> dict:
    d = detail or {}
    rt = d.get("runtime_ports") or {}
    owners = d.get("owners") or {}
    kh = d.get("kernel_healthz") or {}
    kb = kh.get("body") if isinstance(kh.get("body"), dict) else {}
    return {"electron": rt.get("pid"),
            "vite": owners.get(str(PORTS["vite"])),
            "kernel": kb.get("pid"),
            "bridge": (d.get("bridge") or {}).get("pid")}


def ensure_kernel(env, seg_dir, force: bool = False) -> dict:
    kc, kb = _http_json(KERNEL_BASE + "/healthz")
    healthy = bool(kc == 200 and kb and kb.get("ready") is True)
    rec = {"healthy_before": healthy, "restart_used": False, "forced": force,
           "pid_before": (kb or {}).get("pid")}
    if healthy and not force:
        return rec
    rec["launch"] = _run_bounded([sys.executable, KERNEL_LAUNCHER, "--arm", "clean"],
                                 env, KERNEL_LAUNCH_TIMEOUT_S, log_dir=seg_dir,
                                 tag="kernel_launcher")
    rec["restart_used"] = True
    kc2, kb2 = _http_json(KERNEL_BASE + "/healthz")
    rec["healthy_after"] = bool(kc2 == 200 and kb2 and kb2.get("ready") is True)
    rec["pid_after"] = (kb2 or {}).get("pid")
    return rec


def ensure_bridge(env, seg_dir, force: bool = False) -> dict:
    bc, bb = _http_json("http://127.0.0.1:%d/healthz" % PORTS["bridge"])
    bd = (bb or {}).get("data") if isinstance((bb or {}).get("data"), dict) else (bb or {})
    healthy = bool(bc == 200 and bd.get("pid")
                   and bd.get("kernelChannel") == "up"
                   and str(bd.get("kernelBaseUrl") or "").rstrip("/") == KERNEL_BASE)
    rec = {"healthy_before": healthy, "restart_used": False, "forced": force,
           "pid_before": bd.get("pid")}
    if healthy and not force:
        return rec
    rec["launch"] = _run_bounded(
        [sys.executable, RUN_R17, "--arm", "clean", "--start-bridge"],
        env, BRIDGE_LAUNCH_TIMEOUT_S, log_dir=seg_dir, tag="bridge_start")
    rec["restart_used"] = True
    bc2, bb2 = _http_json("http://127.0.0.1:%d/healthz" % PORTS["bridge"])
    bd2 = (bb2 or {}).get("data") if isinstance((bb2 or {}).get("data"), dict) else (bb2 or {})
    rec["healthy_after"] = bool(bc2 == 200 and bd2.get("pid")
                                and bd2.get("kernelChannel") == "up")
    rec["pid_after"] = bd2.get("pid")
    return rec


def restart_instance(seg_dir: str, trigger: str) -> dict:
    os.makedirs(seg_dir, exist_ok=True)
    env = _restart_env()
    rec = {"trigger": trigger, "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "evidence_dir": seg_dir, "steps": {}, "ok": False,
           "scope": "dev-70 own stack only (recorded PID / own tree)"}
    guard = _own_stack_guard()
    rec["own_stack_guard"] = guard
    if not guard["ok"]:
        rec["error"] = "own_stack_guard_failed"
        _write_json(os.path.join(seg_dir, "restart.json"), rec)
        return rec
    t_all = time.monotonic()
    rt_before = _read_json(RUNTIME_PORTS) or {}
    rec["before"] = {"runtime_ports_pid": rt_before.get("pid"),
                     "ports_listening": {str(p): _port_open(p) for p in INSTANCE_PORTS}}
    rec["steps"]["stop_dev"] = _run_bounded(
        [sys.executable, START_DEV, "--stop", "--json"], env, STOP_TIMEOUT_S,
        log_dir=seg_dir, tag="stop_dev")
    stop_json = rec["steps"]["stop_dev"].get("json") or {}
    rec["steps"]["stop_dev_verdict"] = {
        "action": stop_json.get("action"), "status": stop_json.get("status"),
        "tag": stop_json.get("tag"), "ports_released": stop_json.get("ports_released"),
        "killed": stop_json.get("killed")}
    rec["steps"]["ports_free"] = _wait_ports_free(INSTANCE_PORTS, PORTS_FREE_TIMEOUT_S)
    rec["steps"]["kernel"] = ensure_kernel(env, seg_dir, force=False)
    rec["steps"]["bridge"] = ensure_bridge(env, seg_dir, force=False)
    if rec["steps"]["ports_free"].get("ok"):
        rec["steps"]["launch_dev"] = _run_bounded(
            [sys.executable, LAUNCH_DEV, "--arm", "clean"], env, DEV_LAUNCH_TIMEOUT_S,
            log_dir=seg_dir, tag="launch_dev")
        launch_json = rec["steps"]["launch_dev"].get("json") or {}
        rec["steps"]["launch_verdict"] = {
            "rc": rec["steps"]["launch_dev"].get("rc"),
            "value": launch_json.get("value") or launch_json.get("verdict"),
            "dev_pid": launch_json.get("dev_pid"),
            "post_ports": launch_json.get("post_ports")}
    else:
        rec["steps"]["launch_dev"] = {"skipped": "ports_not_free"}
    t0 = time.monotonic()
    ready = {}
    while time.monotonic() - t0 < READY_TIMEOUT_S:
        ready = readiness()
        if ready["ok"]:
            break
        time.sleep(2.0)
    rec["readiness"] = {"ok": bool(ready.get("ok")),
                        "waited_ms": round((time.monotonic() - t0) * 1000, 1),
                        "checks": ready.get("checks"), "detail": ready.get("detail")}
    rec["after_pids"] = _pids_from_detail(ready.get("detail") or {})
    rec["wall_s"] = round(time.monotonic() - t_all, 1)
    rec["ok"] = bool(ready.get("ok"))
    _write_json(os.path.join(seg_dir, "restart.json"), rec)
    return rec


def ensure_ready_or_restart(segment: int, trigger: str,
                            force_restart: bool = False) -> dict:
    seg_dir = os.path.join(SEG_EVIDENCE_ROOT, "seg-%02d" % segment)
    pre = readiness()
    if pre.get("ok") and not force_restart:
        rec = {"trigger": "adopted_ready", "segment": segment,
               "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
               "pre_readiness": {"ok": True, "checks": pre.get("checks"),
                                 "detail": pre.get("detail")},
               "after_pids": _pids_from_detail(pre.get("detail") or {}),
               "ok": True, "restart_used": False}
        os.makedirs(seg_dir, exist_ok=True)
        _write_json(os.path.join(seg_dir, "restart.json"), rec)
        return rec
    rec = restart_instance(seg_dir, trigger)
    rec["segment"] = segment
    rec["restart_used"] = True
    rec["pre_readiness"] = {"ok": bool(pre.get("ok")), "checks": pre.get("checks")}
    try:
        _write_json(os.path.join(seg_dir, "restart.json"), rec)
    except Exception:  # noqa: BLE001
        pass
    return rec


# ---------------------------------------------------------------- case runner
def _case_evidence_dir(case_id: str, retry: bool) -> str:
    base = os.path.join(OUT_ROOT, case_id)
    return os.path.join(base, "retry1") if retry else base


def _build_case_cmd(case_id: str, evidence_dir: str) -> list:
    return [
        sys.executable, ADAPTER,
        "--script", SCRIPT,
        "--script-arg", "--arm", "--script-arg", "clean",
        "--script-arg", "--mode", "--script-arg", "child-stop",
        "--script-arg", "--leaf-ping-n", "--script-arg", str(LEAF_PING_N),
        "--script-arg", "--case-id", "--script-arg", case_id,
        "--script-arg", "--out-dir", "--script-arg", os.path.join(evidence_dir, "run"),
        "--case-id", case_id,
        "--evidence-dir", evidence_dir,
        "--mdlt-gate", "hard",
        "--manifest", MANIFEST,
        "--case-timeout-s", str(ADAPTER_CASE_WALL_S),
        "--whole-timeout-s", str(ADAPTER_WHOLE_WALL_S),
        "--step-timeout-s", str(ADAPTER_STEP_WALL_S),
        "--stall-s", str(ADAPTER_STALL_S),
        "--approved-overrun",
        "--approval-ref", APPROVAL_REF,
    ]


def _case_env(source=None) -> dict:
    # source is a test seam; production always uses the parent process env.
    env = dict(os.environ if source is None else source)
    env.update({
        "R17_OFFSET": str(OFFSET),
        "R17_CDP_PORT": str(PORTS["cdp"]),
        "R17_VITE_PORT": str(PORTS["vite"]),
        "R17_API_PORT": str(PORTS["api"]),
        "R17_BRIDGE_PORT": str(PORTS["bridge"]),
        "R17_KERNEL_PORT": str(PORTS["kernel"]),
        "R17_INSTANCE_TAG": INSTANCE_TAG,
        "R17_CDP_CACHE": CACHE_PATH,
        "R9_CDP_PORT": str(PORTS["cdp"]),
        "R9_VITE_PORT": str(PORTS["vite"]),
        "R155F_AGENTS_DB": CHERRY_DB,
        "PYTHONIOENCODING": "utf-8",
    })
    return apply_env_passthrough(env)


def run_one(case_id: str, retry: bool = False) -> dict:
    evidence_dir = _case_evidence_dir(case_id, retry)
    if os.path.exists(evidence_dir):
        return {"case_id": case_id, "retry": retry, "evidence_dir": evidence_dir,
                "error": "evidence_dir_exists", "adapter_status": None,
                "adapter_wall_actual": 0.0, "adapter_rc": None, "timed_out": False}
    os.makedirs(DRIVER_LOG_DIR, exist_ok=True)
    tag = case_id + (".retry1" if retry else ".attempt1")
    out_path = os.path.join(DRIVER_LOG_DIR, tag + ".adapter_stdout.log")
    err_path = os.path.join(DRIVER_LOG_DIR, tag + ".adapter_stderr.log")
    cmd = _build_case_cmd(case_id, evidence_dir)
    t0 = time.monotonic()
    timed_out = False
    rc = None
    kill_info = None
    with open(out_path, "ab") as of, open(err_path, "ab") as ef:
        proc = subprocess.Popen(cmd, cwd=ROOT, env=_case_env(), stdin=subprocess.DEVNULL,
                                stdout=of, stderr=ef, creationflags=CREATE_NO_WINDOW)
        try:
            rc = proc.wait(timeout=CASE_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            timed_out = True
            kill_info = _kill_tree(proc.pid)
            try:
                rc = proc.wait(timeout=20)
            except Exception:  # noqa: BLE001
                rc = None
    wall = round(time.monotonic() - t0, 3)
    result = _read_json(os.path.join(evidence_dir, case_id, "result.json")) or {}
    return {"case_id": case_id, "retry": retry, "evidence_dir": evidence_dir,
            "cmd": cmd, "adapter_rc": rc, "timed_out": timed_out,
            "kill_info": kill_info, "adapter_wall_actual": wall,
            "adapter_status": result.get("status"),
            "adapter_reason": result.get("reason"),
            "adapter_case_verdict": result.get("case_verdict"), "error": None}


def _mk_empty_sample(case_id: str, reason: str, evidence_path=None) -> dict:
    s = {k: None for k in V4.SAMPLE_FIELDS}
    s.update({"case_id": case_id, "arm": "child", "reason": reason,
              "evidence_path": evidence_path})
    return s


def record_and_extract(case_id: str, raw: dict) -> dict:
    sp_path = os.path.join(raw["evidence_dir"], "run", "stop_pilot.json")
    if raw.get("error"):
        return _mk_empty_sample(case_id, raw.get("error"), sp_path)
    rec = _read_json(sp_path)
    if rec is None:
        return _mk_empty_sample(
            case_id, "adapter_timeout" if raw.get("timed_out") else "stop_pilot_json_missing",
            sp_path)
    if rec.get("mode") == "root-stop":
        s = _mk_empty_sample(case_id, "root_stop_record_excluded", sp_path)
        s["record_mode"] = "root-stop"
        return s
    return V4.extract_sample(rec, case_id, sp_path, "child", CHERRY_DB, TRUTH_DB)


def _finalize_sample(sample: dict, segment: int) -> dict:
    judged = V4.validate_sample(sample, "child")
    sample["valid"] = bool(judged["valid"])
    sample["invalid_reason"] = judged["invalid_reason"]
    sample["invalid_class"] = (None if judged["valid"]
                               else V4.classify_invalid(sample))
    sample["segment"] = segment
    return sample


def _mk_invalid_sample(case_id, segment, raw_reason, health=None) -> dict:
    s = _mk_empty_sample(case_id, raw_reason)
    s["segment"] = segment
    s["valid"] = False
    s["invalid_reason"] = raw_reason
    s["invalid_class"] = V4.classify_invalid(s)
    if health:
        s["cdp_health"] = health
    return s


# ---------------------------------------------------------------- summary/report
def _build_summary(started, samples, segments, resources, stop, preflight_info,
                   cache_fails: int, cdp_dead_segments: int) -> dict:
    valid = [s for s in samples if s.get("valid")]
    invalid = [s for s in samples if not s.get("valid")]
    by_class = {}
    for s in invalid:
        c = s.get("invalid_class") or V4.classify_invalid(s)
        by_class[c] = by_class.get(c, 0) + 1
    raw_by_reason = {}
    for s in invalid:
        r = s.get("invalid_reason") or "unknown"
        raw_by_reason[r] = raw_by_reason.get(r, 0) + 1
    anomalies = [s for s in samples if V4.product_anomaly(s, "child")]
    stats = V4.dist_stats([s.get("D_total") for s in valid])
    threshold = {
        "p50_bar_ms": CHILD_P50_BAR_MS,
        "p95_bar_ms": CHILD_P95_BAR_MS,
        "evaluable": len(valid) >= TARGET_VALID,
        "p50_ok": (stats["p50"] is not None and stats["p50"] < CHILD_P50_BAR_MS),
        "p95_ok": (stats["p95"] is not None and stats["p95"] < CHILD_P95_BAR_MS),
        "applies_to": "P5 same-target child-stop only; root-stop never uses it",
    }
    return {
        "schema": "r17rerunv4.p5_same_stack_child_stop_n21.v1",
        "arm": "child-stop",
        "scope": "P5-ss same-stack (offset-70); root-stop excluded by construction",
        "ts": _utc_stamp(),
        "instance": {"tag": INSTANCE_TAG, "offset": OFFSET, "ports": PORTS},
        "recipe_id": "r17add_dtotal_child_stop_n21",
        "manifest": os.path.relpath(MANIFEST, ROOT).replace("\\", "/"),
        "entry": "test_reports/_harness/test_entry_adapter.py (--mdlt-gate hard)",
        "target_valid": TARGET_VALID,
        "args_effective": dict(ARGS_EFFECTIVE),
        "env_passthrough": env_passthrough_report(),
        "count_attempted": len(samples),
        "valid_n": len(valid),
        "invalid_n": len(invalid),
        "invalid_by_class": by_class,
        "invalid_raw_by_reason": raw_by_reason,
        "excluded_root_stop_n": sum(1 for s in samples
                                    if s.get("record_mode") == "root-stop"),
        "product_anomaly_n": len(anomalies),
        "product_anomaly_cases": [s.get("case_id") for s in anomalies],
        "segments_n": len(segments),
        "segments": segments,
        "cache_fail_n": cache_fails,
        "cdp_dead_segments_consecutive": cdp_dead_segments,
        "D_total_ms": stats,
        "threshold": threshold,
        "identity_ms": V4.dist_stats([s.get("identity_ms") for s in valid]),
        "identity_scope": sorted({s.get("identity_scope") for s in valid
                                  if s.get("identity_scope")}),
        "max_node_ms": V4.dist_stats([s.get("max_node") for s in valid]),
        "verdict": stop.get("verdict"),
        "verdict_reason": stop.get("verdict_reason"),
        "valid_definition": (
            'verdict=="PASS" and pointer_mode=="real" and dom_click_used is False '
            'and trusted_n>=2 and hit.inAnchor is True and t_stop_from_trusted is True '
            'and target_terminal_count==1 and D_total is not None and identity_ms<=2 '
            '(CONTRACT_V4 §5; max_node>=10 NOT required for child-stop)'),
        "threshold_rule": "valid_n>=21 and p50<300ms and p95<300ms => PASS; "
                          "valid_n>=21 with any >=300ms => FAIL; valid_n<21 => UNDECIDABLE",
        "stop_conditions": STOP_CONDITIONS,
        "four_value_rule": {
            "PASS": "valid_n>=21 and p50/p95<300ms",
            "FAIL": "valid_n>=21 with p50 or p95>=300ms, or instrument-established product "
                    "anomaly",
            "BLOCKED": "precondition/resource/restart/cache/persistent CDP failure",
            "UNDECIDABLE": "valid_n<21 with budget exhausted; STALL/TIMEOUT folded here",
        },
        "budget": {"max_segments": MAX_SEGMENTS, "max_attempts": MAX_ATTEMPTS,
                   "wall_budget_s": WALL_BUDGET_S,
                   "elapsed_s": round(time.monotonic() - started, 1)},
        "stop": stop,
        "resources": resources,
        "preflight": preflight_info,
        "samples_file": SAMPLES_PATH,
        "segments_file": SEGMENTS_PATH,
        "cdp_health_file": CDP_HEALTH_PATH,
        "note": "adapter_status/adapter_rc are diagnostic extras only. Target terminal is "
                "read from the kernel truth DB (cherry->agent_session_id via agents.db).",
    }


def _write_progress(started, samples, segments, resources, stop, pre0, cache_fails,
                    cdp_dead_segments):
    try:
        _write_json(SUMMARY_PATH, _build_summary(
            started, samples, segments, resources, stop, pre0, cache_fails,
            cdp_dead_segments))
    except Exception:  # noqa: BLE001
        pass


def run_batch() -> int:
    if not ARGS_EFFECTIVE:
        configure_run()
    if os.path.exists(SAMPLES_PATH) or os.path.exists(SEGMENTS_PATH):
        _log("REFUSE: sampling artifacts already exist -> %s" % OUT_ROOT)
        return 2
    if os.path.isdir(OUT_ROOT):
        try:
            nonempty = bool(os.listdir(OUT_ROOT))
        except OSError:
            nonempty = True
        if nonempty:
            _log("REFUSE: output dir already exists and is not empty -> %s" % OUT_ROOT)
            return 2
    try:
        os.makedirs(OUT_ROOT, exist_ok=True)
    except OSError as exc:
        _log("REFUSE: cannot create OUT_ROOT (%s): %s"
             % (type(exc).__name__, str(exc)[:200]))
        return 2
    started = time.monotonic()
    resources = {"rss_peak_mb": _self_rss_mb(), "avail_min_mb": _avail_mb(),
                 "avail_start_mb": None, "rss_start_mb": None}
    resources["avail_start_mb"] = resources["avail_min_mb"]
    resources["rss_start_mb"] = resources["rss_peak_mb"]

    pre0 = readiness()
    pre0["args_effective"] = dict(ARGS_EFFECTIVE)
    pre0["env_passthrough"] = env_passthrough_report()
    pre0["env_passthrough_note"] = ("keys + set/not-set only; values never recorded; "
                                    "passed into every controlled restart")
    _write_json(os.path.join(OUT_ROOT, "preflight.json"), pre0)
    _log("PREFLIGHT ready=%s failed=%s" % (
        pre0.get("ok"),
        json.dumps([k for k, v in pre0["checks"].items() if not v])))

    samples = []
    segments = []
    valid_n = 0
    cache_fails = 0
    cdp_dead_segments = 0
    refusals = {"consecutive_pointer": 0, "last_pointer_reason": None}
    global_stop = None

    def _fs(reason, verdict=None, verdict_reason=None):
        return {"reason": reason, "verdict": verdict, "verdict_reason": verdict_reason}

    for seg in range(1, MAX_SEGMENTS + 1):
        if valid_n >= TARGET_VALID:
            break
        if len(samples) >= MAX_ATTEMPTS:
            global_stop = _fs("attempts_budget")
            break
        if time.monotonic() - started >= WALL_BUDGET_S:
            global_stop = _fs("wall_budget")
            break

        seg_started = time.monotonic()
        seg_rec = {"segment": seg, "start_ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                   "trigger_from_previous": (segments[-1].get("stop_reason")
                                             if segments else None),
                   "case_ids": [], "valid_n": 0, "invalid_by_class": {},
                   "stop_reason": None}
        trigger = ("segment_start" if seg == 1 else
                   "segment_boundary:%s" % seg_rec.get("trigger_from_previous"))
        if seg > 1 and samples:
            seg_rec["wedge_evidence"] = [
                {"case_id": s.get("case_id"), "invalid_class": s.get("invalid_class"),
                 "raw_reason": s.get("invalid_reason")}
                for s in samples if s.get("segment") == seg - 1][-3:]

        if (seg > 1) and (time.monotonic() - started
                           + RESTART_RESERVE_S >= WALL_BUDGET_S):
            global_stop = _fs("wall_budget", "UNDECIDABLE(insufficient_valid_samples)",
                              "wall reserve exhausted before a controlled restart")
            seg_rec["stop_reason"] = "wall_budget_restart_reserve"
            segments.append(seg_rec)
            _append_jsonl(SEGMENTS_PATH, seg_rec)
            break
        rr = ensure_ready_or_restart(seg, trigger, force_restart=(seg > 1))
        seg_rec["restart"] = {
            "trigger": rr.get("trigger"), "restart_used": rr.get("restart_used"),
            "ok": rr.get("ok"), "wall_s": rr.get("wall_s"),
            "evidence": os.path.join(SEG_EVIDENCE_ROOT, "seg-%02d" % seg, "restart.json"),
            "before_pids": rr.get("before"),
            "after_pids": (rr.get("after_pids")
                           or _pids_from_detail(
                               (rr.get("pre_readiness") or {}).get("detail") or {})),
            "readiness_ok": ((rr.get("readiness") or {}).get("ok")
                             if rr.get("restart_used")
                             else (rr.get("pre_readiness") or {}).get("ok")),
            "steps": {k: {"rc": (v.get("rc") if isinstance(v, dict) else None),
                          "timed_out": (v.get("timed_out") if isinstance(v, dict) else None)}
                      for k, v in (rr.get("steps") or {}).items()},
            "stop_verdict": (rr.get("steps") or {}).get("stop_dev_verdict"),
            "launch_verdict": (rr.get("steps") or {}).get("launch_verdict"),
            "readiness_checks": ((rr.get("readiness") or {}).get("checks")
                                 or (rr.get("pre_readiness") or {}).get("checks")),
            "own_stack_guard": rr.get("own_stack_guard"),
        }
        if not rr.get("ok"):
            seg_rec["stop_reason"] = "restart_failed"
            segments.append(seg_rec)
            _append_jsonl(SEGMENTS_PATH, seg_rec)
            global_stop = _fs("restart_failed", "BLOCKED(restart_failed)",
                              "controlled restart did not reach readiness")
            break

        gate0 = cdp_gate()
        seg_rec["cdp_gate_at_start"] = gate0
        if not gate0.get("ok"):
            rec45 = recover_cdp()
            seg_rec["cdp_gate_recovery"] = rec45
            gate0 = cdp_gate() if rec45.get("ok") else gate0
            seg_rec["cdp_gate_after_recovery"] = gate0
        if not gate0.get("ok"):
            cdp_dead_segments += 1
            seg_rec["stop_reason"] = "cdp_unavailable_at_start"
            segments.append(seg_rec)
            _append_jsonl(SEGMENTS_PATH, seg_rec)
            if cdp_dead_segments >= MAX_CDP_DEAD_SEGMENTS:
                global_stop = _fs("cdp_persistent", "BLOCKED(instance_cdp_unstable)",
                                  "%d consecutive segments without /json/version"
                                  % cdp_dead_segments)
                break
            continue

        seed = seed_cache("segment_start")
        seg_rec["cache_seed"] = {k: seed.get(k) for k in
                                 ("ok", "reason", "wall_ms", "id", "url", "ws",
                                  "cache_present")}
        if not seed.get("ok"):
            cache_fails += 1
            seg_rec["stop_reason"] = "cache_unavailable"
            segments.append(seg_rec)
            _append_jsonl(SEGMENTS_PATH, seg_rec)
            _log("SEG %02d BLOCKED(cache_unavailable): %s (fails=%d/%d)"
                 % (seg, seed.get("reason"), cache_fails, MAX_CACHE_FAILS))
            if cache_fails >= MAX_CACHE_FAILS:
                global_stop = _fs("cache_unavailable", "BLOCKED(cache_unavailable)",
                                  "%d cache seeding failures" % cache_fails)
                break
            continue

        ws0 = ws_alive()
        seg_rec["ws_after_seed"] = ws0
        if not ws0.get("ok"):
            seed2 = seed_cache("ws_after_seed_reseed")
            seg_rec["cache_reseed"] = {k: seed2.get(k) for k in
                                       ("ok", "reason", "wall_ms", "id", "ws")}
            ws0 = ws_alive() if seed2.get("ok") else ws0
            seg_rec["ws_after_reseed"] = ws0
        if not ws0.get("ok"):
            cdp_dead_segments += 1
            seg_rec["stop_reason"] = "ws_unavailable"
            segments.append(seg_rec)
            _append_jsonl(SEGMENTS_PATH, seg_rec)
            if cdp_dead_segments >= MAX_CDP_DEAD_SEGMENTS:
                global_stop = _fs("cdp_persistent", "BLOCKED(instance_cdp_unstable)",
                                  "%d consecutive segments without a usable WS"
                                  % cdp_dead_segments)
                break
            continue

        _log("SEG %02d start (restart_used=%s readiness=%s seed=%sms ws=%sms)"
             % (seg, rr.get("restart_used"),
                (seg_rec["restart"] or {}).get("readiness_ok"), seed.get("wall_ms"),
                ws0.get("connect_ms")))

        seg_stop = "segment_cap"
        for j in range(SEGMENT_MAX_CASES):
            if valid_n >= TARGET_VALID:
                seg_stop = "target_met"
                break
            if len(samples) >= MAX_ATTEMPTS:
                seg_stop = "attempts_budget"
                break
            if (time.monotonic() - started + CASE_TIMEOUT_S
                    >= WALL_BUDGET_S):
                seg_stop = "wall_budget"
                global_stop = _fs("wall_budget")
                break
            avail = _avail_mb()
            rss = _self_rss_mb()
            resources["avail_min_mb"] = min(resources["avail_min_mb"], avail)
            resources["rss_peak_mb"] = max(resources["rss_peak_mb"], rss)
            if avail < AVAIL_FLOOR_MB or rss > RSS_LIMIT_MB:
                seg_stop = "resource"
                global_stop = _fs("resource", "BLOCKED(resource)",
                                  "avail=%sMB rss=%sMB" % (avail, rss))
                break

            case_id = "P5SSV4-S%d-%02d-%s" % (seg, j + 1, _utc_stamp())
            health = {"case_id": case_id, "segment": seg,
                      "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                      "avail_start_mb": avail, "rss_mb": rss}

            pre_gate = cdp_gate()
            health["cdp_pre_gate"] = pre_gate
            if not pre_gate.get("ok"):
                rec45 = recover_cdp()
                health["cdp_pre_recovery"] = rec45
                pre_gate = cdp_gate() if rec45.get("ok") else pre_gate
                health["cdp_pre_gate_after_recovery"] = pre_gate
            if not pre_gate.get("ok"):
                sample = _mk_invalid_sample(case_id, seg, "cdp_not_ready_pre_case", health)
                _append_jsonl(CDP_HEALTH_PATH, health)
                _append_jsonl(SAMPLES_PATH, sample)
                samples.append(sample)
                seg_rec["case_ids"].append(case_id)
                c = sample["invalid_class"]
                seg_rec["invalid_by_class"][c] = seg_rec["invalid_by_class"].get(c, 0) + 1
                seg_stop = "pre_case_cdp_unrecovered"
                cdp_dead_segments += 1
                break

            if not _cache_present():
                rs = seed_cache("pre_case_cache_missing")
                health["reseed_pre"] = {k: rs.get(k) for k in
                                        ("ok", "reason", "wall_ms", "id")}
            pre_ws = ws_alive()
            health["ws_pre"] = pre_ws
            if not pre_ws.get("ok"):
                rs = seed_cache("pre_case_ws_failure")
                health["reseed_pre_ws"] = {k: rs.get(k) for k in
                                           ("ok", "reason", "wall_ms", "id")}
                pre_ws = ws_alive() if rs.get("ok") else pre_ws
                health["ws_pre_after_reseed"] = pre_ws
            if not pre_ws.get("ok"):
                sample = _mk_invalid_sample(case_id, seg, "ws_unreachable_pre_case", health)
                _append_jsonl(CDP_HEALTH_PATH, health)
                _append_jsonl(SAMPLES_PATH, sample)
                samples.append(sample)
                seg_rec["case_ids"].append(case_id)
                c = sample["invalid_class"]
                seg_rec["invalid_by_class"][c] = seg_rec["invalid_by_class"].get(c, 0) + 1
                seg_stop = "pre_case_ws_unrecovered"
                cdp_dead_segments += 1
                break

            _log("CASE %s start (gate=%sms ws=%sms avail=%sMB rss=%sMB)"
                 % (case_id, pre_gate.get("waited_ms"), pre_ws.get("connect_ms"),
                    avail, rss))
            raw = run_one(case_id, retry=False)
            sample = _finalize_sample(record_and_extract(case_id, raw), seg)
            sample["attempts"] = 0
            sample["adapter_status"] = raw.get("adapter_status")
            sample["adapter_reason"] = raw.get("adapter_reason")
            sample["adapter_wall_actual_s"] = raw.get("adapter_wall_actual")
            sample["adapter_rc"] = raw.get("adapter_rc")
            sample["adapter_timed_out"] = raw.get("timed_out")
            sample["case_dir"] = os.path.join(OUT_ROOT, case_id)
            sample["cdp_pre_gate"] = pre_gate
            sample["ws_pre"] = pre_ws

            time.sleep(INTER_CASE_SLEEP_S)
            post_read = cdp_version_once()
            health["cdp_post_read"] = post_read
            post_ok = post_read["ok"]
            if not post_ok:
                rec45 = recover_cdp()
                health["cdp_post_recovery"] = rec45
                post_ok = bool(rec45.get("ok"))
            health["cdp_post_ok"] = post_ok
            health["invalid_class"] = sample.get("invalid_class") or "VALID"
            sample["cdp_post_ok"] = post_ok
            health["avail_end_mb"] = _avail_mb()
            health["rss_end_mb"] = _self_rss_mb()
            resources["avail_min_mb"] = min(resources["avail_min_mb"], health["avail_end_mb"])
            resources["rss_peak_mb"] = max(resources["rss_peak_mb"], health["rss_end_mb"])
            _append_jsonl(CDP_HEALTH_PATH, health)
            _append_jsonl(SAMPLES_PATH, sample)
            _write_json(os.path.join(OUT_ROOT, case_id, "sample.json"), sample)
            samples.append(sample)
            seg_rec["case_ids"].append(case_id)
            if sample.get("valid"):
                valid_n += 1
                seg_rec["valid_n"] += 1
                cdp_dead_segments = 0
            else:
                c = sample.get("invalid_class")
                seg_rec["invalid_by_class"][c] = seg_rec["invalid_by_class"].get(c, 0) + 1
            _log("CASE %s verdict=%s valid=%s class=%s raw=%s target=%s D_total=%s "
                 "id=%s adapter=%s wall=%ss post_cdp=%s"
                 % (case_id, sample.get("verdict"), sample.get("valid"),
                    sample.get("invalid_class"), sample.get("invalid_reason"),
                    sample.get("target_terminal_count"), sample.get("D_total"),
                    sample.get("identity_ms"), sample.get("adapter_status"),
                    sample.get("adapter_wall_actual_s"), post_ok))

            if (not sample.get("valid")) and sample.get("invalid_class") == "invalid(pointer_not_real)":
                if sample.get("invalid_reason") == refusals["last_pointer_reason"]:
                    refusals["consecutive_pointer"] += 1
                else:
                    refusals["last_pointer_reason"] = sample.get("invalid_reason")
                    refusals["consecutive_pointer"] = 1
            else:
                refusals["consecutive_pointer"] = 0
                refusals["last_pointer_reason"] = None
            if refusals["consecutive_pointer"] >= 3:
                seg_stop = "pointer_regression"
                global_stop = _fs("real_pointer_regression",
                                  "BLOCKED(real_pointer_regression)",
                                  "3 consecutive same-cause pointer-step invalids (%s)"
                                  % refusals["last_pointer_reason"])
                break

            if not post_ok:
                seg_stop = "post_case_cdp_unrecovered"
                cdp_dead_segments += 1
                break

        seg_rec["stop_reason"] = seg_stop
        seg_rec["end_ts"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        seg_rec["wall_s"] = round(time.monotonic() - seg_started, 1)
        segments.append(seg_rec)
        _append_jsonl(SEGMENTS_PATH, seg_rec)
        _log("SEG %02d end: reason=%s cases=%d valid_seg=%d cdp_dead=%d"
             % (seg, seg_stop, len(seg_rec["case_ids"]), seg_rec["valid_n"],
                cdp_dead_segments))
        _write_progress(started, samples, segments, resources,
                        global_stop or {"verdict": None, "verdict_reason": None},
                        pre0, cache_fails, cdp_dead_segments)
        if global_stop:
            break
        if cdp_dead_segments >= MAX_CDP_DEAD_SEGMENTS:
            global_stop = _fs("cdp_persistent", "BLOCKED(instance_cdp_unstable)",
                              "%d consecutive segments without a healthy CDP/WS"
                              % cdp_dead_segments)
            break
        if valid_n >= TARGET_VALID:
            break
        if len(samples) >= MAX_ATTEMPTS:
            global_stop = _fs("attempts_budget")
            break
        if time.monotonic() - started >= WALL_BUDGET_S:
            global_stop = _fs("wall_budget")
            break

    valid = [s for s in samples if s.get("valid")]
    anomalies = [s for s in samples if V4.product_anomaly(s, "child")]
    stats = V4.dist_stats([s.get("D_total") for s in valid])
    p50_ok = stats["p50"] is not None and stats["p50"] < CHILD_P50_BAR_MS
    p95_ok = stats["p95"] is not None and stats["p95"] < CHILD_P95_BAR_MS

    if global_stop and global_stop.get("verdict"):
        verdict = global_stop["verdict"]
        verdict_reason = global_stop.get("verdict_reason") or global_stop.get("reason")
    elif anomalies:
        verdict = "FAIL"
        verdict_reason = ("instrument-established product anomaly in %d case(s)"
                          % len(anomalies))
    elif valid_n >= TARGET_VALID:
        if p50_ok and p95_ok:
            verdict = "PASS"
            verdict_reason = ("valid_n=%d >= %d and p50=%sms / p95=%sms < %sms"
                              % (valid_n, TARGET_VALID, stats["p50"], stats["p95"],
                                 CHILD_P50_BAR_MS))
        else:
            verdict = "FAIL"
            verdict_reason = ("valid_n=%d >= %d but p50=%sms / p95=%sms (bar %sms)"
                              % (valid_n, TARGET_VALID, stats["p50"], stats["p95"],
                                 CHILD_P50_BAR_MS))
    elif (len(samples) >= MAX_ATTEMPTS or len(segments) >= MAX_SEGMENTS
          or time.monotonic() - started >= WALL_BUDGET_S):
        verdict = "UNDECIDABLE(insufficient_valid_samples)"
        verdict_reason = ("budget exhausted: valid_n=%d < %d (attempts=%d/%d, segments=%d/%d, "
                          "wall=%.0fs/%ds)"
                          % (valid_n, TARGET_VALID, len(samples), MAX_ATTEMPTS,
                             len(segments), MAX_SEGMENTS,
                             time.monotonic() - started, WALL_BUDGET_S))
    else:
        verdict = "UNDECIDABLE(insufficient_valid_samples)"
        verdict_reason = "valid_n=%d < %d" % (valid_n, TARGET_VALID)

    stop = {"code": (global_stop or {}).get("verdict") or verdict,
            "reason": (global_stop or {}).get("reason"),
            "verdict": verdict, "verdict_reason": verdict_reason}
    summary = _build_summary(started, samples, segments, resources, stop, pre0,
                             cache_fails, cdp_dead_segments)
    _write_json(SUMMARY_PATH, summary)
    _write_report(summary, samples, segments)
    _log("DONE verdict=%s valid_n=%d p50=%s p95=%s attempts=%d segments=%d "
         "cache_fails=%d cdp_dead=%d"
         % (verdict, valid_n, stats["p50"], stats["p95"], len(samples), len(segments),
            cache_fails, cdp_dead_segments))
    return 0 if verdict == "PASS" else 1


def _write_report(summary: dict, samples: list, segments: list) -> None:
    lines = []
    lines.append("# P5 same-stack child-stop n>=21 sampling (R17-RERUN-V4 / leaf N runner)\n")
    lines.append("**Verdict: `%s`** — %s\n" % (summary["verdict"],
                                               summary["verdict_reason"]))
    lines.append("Instance `dev-70` (same offset-70 stack). Entry = F40 adapter, "
                 "`--mdlt-gate hard`, manifest `%s`, recipe "
                 "`r17add_dtotal_child_stop_n21` 1.0.0, approval ref `%s`.\n"
                 % (summary["manifest"], APPROVAL_REF))
    lines.append("## Scope (CONTRACT_V4 §1/§3)\n")
    lines.append("- P5-ss = child-stop on the SAME stack: `stop_pilot_r17.py --mode "
                 "child-stop --leaf-ping-n %d`." % LEAF_PING_N)
    lines.append("- target = busy CHILD session; oracle = that child's terminal + DOM flip.")
    lines.append("- Root-stop samples are excluded by construction; `excluded_root_stop_n` "
                 "is reported. R17 vs P5 is a scope comparison, never an equality.\n")
    lines.append("## Method\n")
    lines.append("- Segmented controlled restart of the dev-70 OWN stack only (recorded "
                 "PID / own tree). Never kills by name/port; never touches shared kernel "
                 "4096/23336, shared bridge 8770, HSG 8779, Cherry 23333, dev-77.")
    lines.append("- Pre-case CDP gate = `/json/version` twice consecutively (5s timeout, "
                 "2s interval, <=60s). Post-case = ONE read + bounded 45s recovery.")
    lines.append("- One HTTP `/json/list` seeds the WS page cache per segment; the case "
                 "itself uses the WS-only bypass. Cache path is this run's "
                 "`cdp_page_cache.json`.")
    lines.append("- Four-step real pointer (select -> terminate -> modal -> confirm) is "
                 "entirely inside `stop_pilot_r17.py` via `rp.real_click`; no DOM click "
                 "enters the KPI.")
    lines.append("- Target terminal count is read from the kernel truth DB (read-only), "
                 "mapping cherry -> agent_session_id via `userData-70/Data/agents.db`.\n")
    lines.append("## Criteria (frozen, CONTRACT_V4 §5)\n")
    lines.append("```text")
    lines.append(summary["valid_definition"])
    lines.append("```\n")
    lines.append("Identity semantics: `identity_ms` is cross-process "
                 "`|D_total-(A_main+B_render)|` when those fields exist; otherwise it is "
                 "the instrument-consistency value `|D_total-(t_ui-t_stop)|` labelled "
                 "`identity_scope=instrument_consistency`. It is NOT claimed as a "
                 "cross-process identity. Missing identity => invalid "
                 "(`other:identity_missing`).\n")
    lines.append("Thresholds: `valid_n>=21` and p50/p95 < 300ms (P5 same target only). "
                 "Root-stop has no <300ms gate and its samples never enter this "
                 "distribution.\n")
    lines.append("Invalid classes: `invalid(pointer_not_real)` / `invalid(identity_exceeded)` "
                 "/ `invalid(wall_artifact)` / `invalid(dom_flip_missing)` / "
                 "`invalid(cdp_unstable)` / `invalid(gate_not_reached)` / "
                 "`invalid(other:<raw>)`.\n")
    lines.append("## Results\n")
    lines.append("- attempts: **%d**; segments: **%d**; valid_n: **%d**; "
                 "excluded_root_stop_n: **%d**; cache_fail_n: %d; "
                 "cdp_dead_segments_consecutive: %d"
                 % (summary["count_attempted"], summary["segments_n"], summary["valid_n"],
                    summary["excluded_root_stop_n"], summary["cache_fail_n"],
                    summary["cdp_dead_segments_consecutive"]))
    lines.append("- invalid_by_class: `%s`"
                 % json.dumps(summary["invalid_by_class"], ensure_ascii=False))
    lines.append("- invalid_raw_by_reason: `%s`"
                 % json.dumps(summary["invalid_raw_by_reason"], ensure_ascii=False))
    st = summary["D_total_ms"]
    lines.append("- D_total (ms, valid child only, nearest-rank): n=%s p50=%s p95=%s "
                 "min=%s max=%s mean=%s" % (st["n"], st["p50"], st["p95"], st["min"],
                                            st["max"], st["mean"]))
    th = summary["threshold"]
    lines.append("- threshold: p50<%sms=%s / p95<%sms=%s (evaluable=%s)"
                 % (th["p50_bar_ms"], th["p50_ok"], th["p95_bar_ms"], th["p95_ok"],
                    th["evaluable"]))
    it = summary["identity_ms"]
    lines.append("- identity_ms (valid only): n=%s p50=%s max=%s; scope(s)=%s"
                 % (it["n"], it["p50"], it["max"],
                    json.dumps(summary["identity_scope"], ensure_ascii=False)))
    res = summary["resources"]
    lines.append("- resources (own): RSS peak=%sMB; avail min=%sMB (start %sMB)"
                 % (res["rss_peak_mb"], res["avail_min_mb"], res["avail_start_mb"]))
    lines.append("- total wall: %ss / %ss budget"
                 % (summary["budget"]["elapsed_s"], summary["budget"]["wall_budget_s"]))
    lines.append("")
    lines.append("## Stop conditions (code-level, enforced)\n")
    lines.append("```json")
    lines.append(json.dumps(STOP_CONDITIONS, ensure_ascii=False, indent=1))
    lines.append("```\n")
    lines.append("## Four-value merge (frozen, no fifth value)\n")
    lines.append("| value | condition |\n|---|---|")
    for k, v in summary["four_value_rule"].items():
        lines.append("| `%s` | %s |" % (k, v))
    lines.append("")
    lines.append("`STALL` / `TIMEOUT` are process states: they become an invalid sample "
                 "(`invalid(other:adapter_timeout)` or `invalid(cdp_unstable)`) and are "
                 "folded into the four values at run level. Adapter `rc` is diagnostic "
                 "only, never a product conclusion.\n")
    lines.append("## Segments\n")
    lines.append("| seg | cases | valid | stop_reason | restart | readiness | pids(e/v/k/b) |")
    lines.append("|---|---|---|---|---|---|---|")
    for s in segments:
        rr = s.get("restart") or {}
        pids = rr.get("after_pids") or {}
        pids_s = ("%s/%s/%s/%s" % (pids.get("electron"), pids.get("vite"),
                                   pids.get("kernel"), pids.get("bridge"))
                  if isinstance(pids, dict) else str(pids)[:60])
        lines.append("| %s | %d | %d | %s | %s | %s | %s |"
                     % (s.get("segment"), len(s.get("case_ids") or []),
                        s.get("valid_n"), s.get("stop_reason"),
                        rr.get("restart_used"), rr.get("readiness_ok"), pids_s))
    lines.append("")
    lines.append("## Case table\n")
    lines.append("| # | seg | case_id | verdict | valid | class | target_term | "
                 "D_total(ms) | id(ms) |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for idx, s in enumerate(samples, 1):
        lines.append("| %d | %s | %s | %s | %s | %s | %s | %s | %s |"
                     % (idx, s.get("segment"), s.get("case_id"), s.get("verdict"),
                        s.get("valid"), s.get("invalid_class") or "",
                        s.get("target_terminal_count"), s.get("D_total"),
                        s.get("identity_ms")))
    lines.append("")
    lines.append("## Residuals / boundary\n")
    lines.append("- Only P5 same-stack child-stop. Root-stop is a different scope; no "
                 "equality and no cross-target regression claim (CONTRACT_V4 §3/§4).")
    lines.append("- No product / F701-a / global closure claim. Independent comparison "
                 "and recompute belong to the comparison leaf.")
    lines.append("- Kernel/bridge data is never deleted; shared surfaces untouched.\n")
    lines.append("## Recompute\n")
    lines.append("```powershell")
    lines.append("python test_reports/_harness/test_entry_adapter.py "
                 "--script test_reports/r17/_harness/stop_pilot_r17.py "
                 "--script-arg --arm --script-arg clean --script-arg --mode "
                 "--script-arg child-stop --script-arg --leaf-ping-n --script-arg %d "
                 "--script-arg --case-id --script-arg <ID> "
                 "--script-arg --out-dir --script-arg <EVID>/run --case-id <ID> "
                 "--evidence-dir <EVID> --mdlt-gate hard --manifest "
                 ".opencode/skills/mdlt-machinery/references/manifests/"
                 "r17add_dtotal_child_stop_n21.md --case-timeout-s 120 "
                 "--whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 "
                 "--approved-overrun --approval-ref %s" % (LEAF_PING_N, APPROVAL_REF))
    lines.append("```")
    lines.append("")
    with open(REPORT_PATH, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


# ---------------------------------------------------------------- entry
def _check_only() -> int:
    checks = {
        "adapter_exists": os.path.isfile(ADAPTER),
        "script_exists": os.path.isfile(SCRIPT),
        "manifest_exists": os.path.isfile(MANIFEST),
        "rp_v3_exists": os.path.isfile(os.path.join(R17_HARNESS, "rp_v3.py")),
        "runtime_ports_exists": os.path.isfile(RUNTIME_PORTS),
        "launch_dev_exists": os.path.isfile(LAUNCH_DEV),
        "kernel_launcher_exists": os.path.isfile(KERNEL_LAUNCHER),
        "cherry_db_exists": os.path.isfile(CHERRY_DB),
        "truth_db_exists": os.path.isfile(TRUTH_DB),
        "v4_common_imported": V4.IDENTITY_TOL_MS == 2.0,
        "cache_under_v4": os.path.abspath(CACHE_PATH).startswith(os.path.abspath(OUT_ROOT)),
    }
    guard = _own_stack_guard()
    checks["own_stack_guard"] = guard["ok"]
    print(json.dumps({"check_only": True, "ok": all(checks.values()),
                      "checks": checks, "own_stack_guard": guard,
                      "batch_name": BATCH_NAME,
                      "out_root": OUT_ROOT, "cache_path": CACHE_PATH,
                      "leaf_ping_n": LEAF_PING_N, "approval_ref": APPROVAL_REF,
                      "budgets": STOP_CONDITIONS,
                      "args_effective": dict(ARGS_EFFECTIVE),
                      "env_passthrough": env_passthrough_report()},
                     ensure_ascii=False, indent=1))
    return 0 if all(checks.values()) else 2


def main(argv) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-only", action="store_true",
                    help="offline config/path/guard self-check; no stack contact")
    ap.add_argument("--extract-check", default=None,
                    help="offline: extract + validate one stop_pilot.json")
    ap.add_argument("--batch-name", default=None,
                    help="new run dir = runs/<NAME> (default: %s)"
                         % DEFAULT_BATCH_NAME)
    ap.add_argument("--max-segments", type=int, default=None,
                    help="override max segments (default: %d)" % DEFAULT_MAX_SEGMENTS)
    ap.add_argument("--max-attempts", type=int, default=None,
                    help="override max attempts (default: %d)" % DEFAULT_MAX_ATTEMPTS)
    args = ap.parse_args(argv)
    try:
        configure_run(args.batch_name, args.max_segments, args.max_attempts)
    except ValueError as exc:
        print(json.dumps({"ok": False, "error": "bad_cli_args", "detail": str(exc)},
                         ensure_ascii=False))
        return 2
    if args.check_only:
        return _check_only()
    if args.extract_check:
        rec = _read_json(args.extract_check)
        if rec is None:
            print(json.dumps({"ok": False, "error": "unreadable",
                              "path": args.extract_check}, ensure_ascii=False))
            return 2
        s = V4.extract_sample(rec, rec.get("case_id") or "<offline>",
                              args.extract_check, "child", CHERRY_DB, TRUTH_DB)
        s = _finalize_sample(s, 0)
        print(json.dumps({"sample": s}, ensure_ascii=False, indent=1))
        return 0 if s.get("valid") else 1
    return run_batch()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
