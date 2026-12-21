# -*- coding: utf-8 -*-
"""R17-RERUN-V4 -- R17 root-stop n>=21 segmented runner (leaf N).

Deliverable: SCRIPT ONLY. This leaf does not execute sampling and never starts/stops the
running dev-70 stack. Budgets, stop conditions and the four-value merge are documented in
the generated REPORT.md template and enforced by the code-level wall below.

Design (reuses the V3 n21d structure instead of reinventing it):
  * one F40 adapter case per sample:
      test_reports/_harness/test_entry_adapter.py
      --script test_reports/r17/_harness/stop_pilot_r17.py --mode root-stop
      --mdlt-gate hard --manifest .../manifests/r17add_ui_normal_stop.md
      case 120 / whole 300 / step 30 / stall 30
      --approved-overrun --approval-ref R17-RERUN-V4-N21
  * WS-only page cache bypass: rp_v3.cache_page_from_json() seeds ONE page dict after a
    healthy HTTP window; every later connection uses rp_v3.open_cdp() (no per-case /json).
    The cache lives under THIS run dir (R17_CDP_CACHE), never the V3 dir.
  * pre-case CDP gate: /json/version twice consecutively (5s timeout, 2s interval, <=60s).
  * post-case: ONE /json/version read; on failure a BOUNDED 45s recovery poll. Unrecovered
    -> end segment, next segment does a controlled restart of the dev-70 OWN stack.
  * restart is restricted: recorded PID / own tree only (start_dev.py --stop --json + own
    kernel/bridge launchers + launch_dev70_r17.py). It never kills by name/port and never
    touches shared kernel 4096/23336, shared bridge 8770, HSG 8779, Cherry 23333, dev-77.

VALID (CONTRACT_V4 §5, frozen): verdict PASS + pointer_mode real + dom_click_used False +
trusted_n>=2 + hit.inAnchor True + t_stop_from_trusted True + terminal_count==1 +
D_total not None + max_node>=10 + identity_ms<=2 (see v4_common identity semantics).

Four values: valid_n>=21 -> PASS; instrument-established product anomaly -> FAIL;
precondition/resource/restart/cache/CDP-persistent failure -> BLOCKED(<reason>);
valid_n<21 with budget exhausted -> UNDECIDABLE(insufficient_valid_samples).
STALL / TIMEOUT are process states; they become an invalid sample and are folded into the
four values, never a fifth value. Adapter rc is diagnostic only.

CLI:
  python test_reports/r17_rerun_v4_20261122/_harness/run_r17_root_n21_v4.py --check-only
  python .../run_r17_root_n21_v4.py --extract-check <stop_pilot.json>
  python .../run_r17_root_n21_v4.py --batch-name <NAME> [--max-segments N] [--max-attempts N]
  python .../run_r17_root_n21_v4.py            # the actual sampling run (not run by leaf N)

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
BATCH_NAME = "R17_ROOT_N21V4"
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
RESOURCE_TIMELINE_PATH = os.path.join(OUT_ROOT, "resource-V13.jsonl")

ADAPTER = os.path.join(ROOT, "test_reports", "_harness", "test_entry_adapter.py")
SCRIPT = os.path.join(ROOT, "test_reports", "r17", "_harness", "stop_pilot_r17.py")
MANIFEST = os.path.join(ROOT, ".opencode", "skills", "mdlt-machinery", "references",
                        "manifests", "r17add_ui_normal_stop.md")
RUNTIME_PORTS = os.path.join(ROOT, "test_reports", "runtime_ports_dev-70.json")
KERNEL_PIDFILE = os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                              "kernel-data-70", "kernel_pid_70.json")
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
import rp_v3 as rp  # noqa: E402  (WS bypass + cache; frozen V3 arm)
rp.CACHE_PATH = CACHE_PATH
import v4_common as V4  # noqa: E402  (pure sample logic)

INSTANCE_TAG = "dev-70"
OFFSET = 70
PORTS = {"vite": 5243, "cdp": 9403, "api": 23403, "bridge": 8781, "kernel": 23342}
INSTANCE_PORTS = (PORTS["vite"], PORTS["cdp"], PORTS["api"], PORTS["api"] + 1)
KERNEL_BASE = "http://127.0.0.1:23342"
CHERRY_DB = os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                         "userData-70", "Data", "agents.db")
TRUTH_DB = os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                        "kernel-data-70", "truth_eureka.db")

# Shared surfaces that must never be touched by this runner (guard, not a target).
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

# Operator-provided env knobs that must survive into every controlled restart
# (kernel_launcher / start_dev / launch_dev70 / bridge). This runner never invents
# their values: absent keys are NOT injected; present keys are copied verbatim.
PASSTHROUGH_ENV_KEYS = (
    "EUREKA_LEASE_TTL_MS",
    "EUREKA_KERNEL_CONFIG_PATH",
    "EUREKA_EXEC_CONFIG",
    "EUREKA_KERNEL_WRITE_LAG_MS_MAX",
    "EUREKA_INTERRUPT_JOIN_SYNC",
    "EUREKA_INTERRUPT_JOIN_MS",
    "TASK_MAX_DEPTH",
    "MAX_TOOL_ROUNDS",
    "MAX_MODEL_CALLS",
    "R17_TREE_CHILDREN",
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

AVAIL_FLOOR_MB = 6144           # per-case hard floor (unchanged)
# ---- V13 restart-memory gate (test runner/supervisor only; product/KPI untouched) ----
STARTUP_AVAIL_FLOOR_MB = 7500   # stack boot precondition
RESTART_AVAIL_FLOOR_MB = 7200   # controlled-restart precondition
AVAIL_WAIT_INTERVAL_S = 10      # bounded re-sample interval
AVAIL_WAIT_MAX_S = 120          # 10s x 12 bounded re-samples (never unbounded)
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
    "resource_startup_floor_mb": STARTUP_AVAIL_FLOOR_MB,
    "resource_restart_floor_mb": RESTART_AVAIL_FLOOR_MB,
    "resource_avail_wait": "%ds interval x <=%ds bounded (never unbounded)"
                             % (AVAIL_WAIT_INTERVAL_S, AVAIL_WAIT_MAX_S),
    "resource_rss_limit_mb": RSS_LIMIT_MB,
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
    global CACHE_PATH, MAX_SEGMENTS, MAX_ATTEMPTS, RESOURCE_TIMELINE_PATH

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
    RESOURCE_TIMELINE_PATH = os.path.join(OUT_ROOT, "resource-V13.jsonl")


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
        "tree_children": os.environ.get("R17_TREE_CHILDREN", "3(default)"),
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


# ---- V13 bounded availability gate (timeline + no unbounded wait) ------------
def _timeline(stage: str, avail_mb, floor_mb, ok: bool, waited_ms=None,
              extra=None) -> dict:
    """Append one availability event to resource-V13.jsonl. Never raises."""
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "mono_s": round(time.monotonic(), 3),
           "stage": stage, "avail_mb": round(float(avail_mb), 1),
           "floor_mb": floor_mb, "ok": bool(ok), "waited_ms": waited_ms}
    if extra:
        rec.update(extra)
    try:
        _append_jsonl(RESOURCE_TIMELINE_PATH, rec)
    except Exception:  # noqa: BLE001
        pass
    return rec


def wait_avail(floor_mb, max_wait_s=None, interval_s=None, stage="gate",
               sampler=None, sleeper=None, clock=None) -> dict:
    """Bounded availability wait: re-sample every interval, stop at max_wait.

    Bounded by construction: it re-samples at most once per interval and returns
    as soon as `max_wait_s` elapses, even if the floor is never reached. Test
    seams (sampler/sleeper/clock) exist so the red-first can prove both the
    "never enters" and the "bounded" properties offline.
    """
    sampler = sampler or _avail_mb
    sleeper = sleeper or time.sleep
    clock = clock or time.monotonic
    max_wait_s = AVAIL_WAIT_MAX_S if max_wait_s is None else float(max_wait_s)
    interval_s = AVAIL_WAIT_INTERVAL_S if interval_s is None else float(interval_s)
    t0 = clock()
    polls = []
    start_avail = None
    while True:
        a = float(sampler())
        if start_avail is None:
            start_avail = a
        polls.append(round(a, 1))
        elapsed = clock() - t0
        if a >= floor_mb:
            waited = round(elapsed * 1000.0, 1)
            _timeline(stage, a, floor_mb, True, waited,
                      {"polls_n": len(polls), "polls": polls})
            return {"ok": True, "avail_mb": round(a, 1), "floor_mb": floor_mb,
                    "waited_ms": waited, "polls_n": len(polls),
                    "avail_start_mb": round(start_avail, 1), "polls": polls}
        if elapsed >= max_wait_s:
            waited = round(elapsed * 1000.0, 1)
            _timeline(stage, a, floor_mb, False, waited,
                      {"polls_n": len(polls), "polls": polls})
            return {"ok": False, "avail_mb": round(a, 1), "floor_mb": floor_mb,
                    "waited_ms": waited, "polls_n": len(polls),
                    "avail_start_mb": round(start_avail, 1), "polls": polls}
        sleeper(interval_s)


def startup_mem_gate(sampler=None, sleeper=None, clock=None) -> dict:
    """Pre-boot gate: avail >= 7500MB, bounded 10s x <=120s."""
    return wait_avail(STARTUP_AVAIL_FLOOR_MB, stage="startup",
                      sampler=sampler, sleeper=sleeper, clock=clock)


def case_mem_gate(sampler=None, sleeper=None, clock=None) -> dict:
    """Per-case gate: avail >= 6144MB, bounded 10s x <=120s (hard, not bypassable)."""
    return wait_avail(AVAIL_FLOOR_MB, stage="pre_case",
                      sampler=sampler, sleeper=sleeper, clock=clock)


def restart_mem_gate(sampler=None, sleeper=None, clock=None) -> dict:
    """Pre-restart gate: avail >= 7200MB, bounded 10s x <=120s."""
    return wait_avail(RESTART_AVAIL_FLOOR_MB, stage="pre_restart",
                      sampler=sampler, sleeper=sleeper, clock=clock)


# ---------------------------------------------------------------- CDP HTTP face
def cdp_version_once(timeout: float = CDP_GATE_TIMEOUT_S) -> dict:
    """ONE read of /json/version. Never raises."""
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
    """/json/version `consecutive` consecutive OK (2s interval) within max_wait_s."""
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
    """Bounded post-failure recovery: poll /json/version every 2s for at most max_s."""
    t0 = time.monotonic()
    reads = []
    while True:
        one = cdp_version_once()
        reads.append(one)
        if one["ok"]:
            return {"ok": True, "recovered": True, "reads_n": len(reads),
                    "waited_ms": round((time.monotonic() - t0) * 1000, 1),
                    "last": one}
        if time.monotonic() - t0 >= max_s:
            return {"ok": False, "recovered": False, "reads_n": len(reads),
                    "waited_ms": round((time.monotonic() - t0) * 1000, 1),
                    "last": one}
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
    """WS-only liveness (no /json): open_cdp() from the cache + eval('location.href')."""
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
        t1, href = _WS_LOOP.run_until_complete(
            asyncio.wait_for(_run(), timeout=40.0))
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
    """Own child process only (adapter timeout). Never used for stack teardown."""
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
    """Static guard: every port we may restart must be the dev-70 OWN stack port."""
    want = {"vite": 5243, "cdp": 9403, "api": 23403, "bridge": 8781, "kernel": 23342}
    checks = {k: int(PORTS.get(k) or -1) == v for k, v in want.items()}
    clash = {k: p for k, p in PORTS.items() if p in SHARED_FORBIDDEN_PORTS}
    checks["no_shared_port"] = not clash
    checks["cherry_db_is_userData_70"] = "userData-70" in CHERRY_DB
    checks["truth_db_is_kernel_data_70"] = "kernel-data-70" in TRUTH_DB
    return {"ok": all(checks.values()), "checks": checks, "shared_port_clash": clash}


def readiness() -> dict:
    """Read-only dev-70 readiness. No /json usage (CDP is judged by the gate)."""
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
    # RUNTIME-V4: third readiness face -- shard owner / port consistency (not only
    # /healthz + /session). The kernel must own >=1 live shard with a LISTEN port;
    # this catches the "kernel alive but shards orphaned" drift that killed V15.
    kpid = _kernel_pid_from_healthz(kb if isinstance(kb, dict) else None)
    if kpid:
        KNOWN_KERNEL_PIDS.add(kpid)
    shard_rows = _scan_shard_workers() if kpid else []
    shard_assess = assess_shard_ownership(kpid, shard_rows)
    out["detail"]["kernel_shard_owner"] = {
        "kernel_pid": kpid, "owned_n": shard_assess["owned_n"],
        "reason": shard_assess["reason"], "owned": shard_assess["owned"],
        "all_shards_n": len(shard_rows),
        "orphan_shards_n": sum(1 for r in shard_rows
                               if not r["alive_parent"] and r["established"] == 0)}
    out["checks"]["kernel_shard_owner"] = bool(shard_assess["ok"])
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


# ------------------------------------------------------------------ shard hygiene
# aep.shard_worker children are spawned by the kernel (their ppid). When a kernel dies
# without taskkill /T, its shard children are orphaned (ppid dead) and leak forever --
# the V15 kerneldied run left 246 of them. These helpers let the runner reap ONLY
# truly-unowned shards: parent dead AND zero ESTABLISHED connections (unreachable, so
# no live branch depends on them). A shard whose parent is alive is always kept.
KNOWN_KERNEL_PIDS: set = set()
# Aggregated runtime-stability counters surfaced in SUMMARY.json.
RUNTIME_EXTRA = {"orphan_reaped_total": 0, "orphan_reap_events": [],
                 "kernel_dropout_n": 0,
                 "tree_children_env": os.environ.get("R17_TREE_CHILDREN")}


def plan_orphan_reap(workers, restricted_parent_pids=None) -> list:
    """Pure decision: which shard pids are safe to reap.

    workers: iterable of {"pid","ppid","alive_parent"(bool),"established"(int)}.
    A pid is reapable iff its parent is dead, it has no ESTABLISHED connection, and
    (when restricted_parent_pids is given) its ppid is in that recorded-kernel set.
    """
    restrict = None
    if restricted_parent_pids is not None:
        restrict = {int(x) for x in restricted_parent_pids if x}
    out = []
    for w in workers:
        try:
            pid = int(w.get("pid"))
            ppid = int(w.get("ppid") or 0)
            alive_parent = bool(w.get("alive_parent"))
            established = int(w.get("established") or 0)
        except (TypeError, ValueError):
            continue
        if alive_parent:
            continue
        if established > 0:
            continue
        if restrict is not None and ppid not in restrict:
            continue
        out.append(pid)
    return sorted(set(out))


def _scan_shard_workers() -> list:
    """Snapshot aep.shard_worker processes with ppid / listen port / established count."""
    import psutil
    listen_by_pid: dict = {}
    established_by_pid: dict = {}
    try:
        for c in psutil.net_connections(kind="inet"):
            if not c.pid:
                continue
            if c.status == psutil.CONN_LISTEN and c.laddr:
                listen_by_pid.setdefault(c.pid, []).append(c.laddr.port)
            elif c.status == psutil.CONN_ESTABLISHED:
                established_by_pid[c.pid] = established_by_pid.get(c.pid, 0) + 1
    except Exception:  # noqa: BLE001
        pass
    rows = []
    for p in psutil.process_iter(["pid", "ppid", "cmdline"]):
        try:
            cl = p.info.get("cmdline") or []
            if not any("aep.shard_worker" in str(x) for x in cl):
                continue
            pid = p.info["pid"]
            ppid = int(p.info.get("ppid") or 0)
            try:
                alive_parent = bool(ppid and psutil.Process(ppid).is_running())
            except Exception:  # noqa: BLE001 - parent absent => dead
                alive_parent = False
            ports = listen_by_pid.get(pid) or []
            rows.append({"pid": pid, "ppid": ppid, "alive_parent": alive_parent,
                         "established": int(established_by_pid.get(pid, 0)),
                         "listen": (ports[0] if ports else None)})
        except Exception:  # noqa: BLE001
            continue
    return rows


def reap_orphan_shards(parent_pids=None, label="") -> dict:
    """Kill only unowned shards (parent dead + no ESTABLISHED). Returns an audit record."""
    import psutil
    rows = _scan_shard_workers()
    plan = plan_orphan_reap(rows, restricted_parent_pids=parent_pids)
    killed, errors = [], []
    for pid in plan:
        try:
            psutil.Process(pid).kill()
            killed.append(pid)
        except Exception as exc:  # noqa: BLE001
            errors.append({"pid": pid, "error": "%s:%s" % (type(exc).__name__, str(exc)[:80])})
    if killed:
        time.sleep(0.5)
    alive_after = []
    for pid in killed:
        try:
            if psutil.Process(pid).is_running():
                alive_after.append(pid)
        except Exception:  # noqa: BLE001
            pass
    kept = [r for r in rows if r["pid"] not in killed]
    record = {"label": label, "rows_n": len(rows),
              "restricted_parent_pids": (sorted(int(x) for x in parent_pids if x)
                                         if parent_pids is not None else None),
              "reaped_n": len(killed), "reaped_pids": killed,
              "alive_after": alive_after, "errors": errors,
              "kept_n": len(kept),
              "kept_alive_parent_n": sum(1 for r in kept if r["alive_parent"]),
              "kept_established_n": sum(1 for r in kept if r["established"] > 0)}
    try:
        RUNTIME_EXTRA["orphan_reaped_total"] += len(killed)
        RUNTIME_EXTRA["orphan_reap_events"].append(
            {"label": label, "reaped_n": len(killed),
             "kept_alive_parent_n": record["kept_alive_parent_n"],
             "kept_established_n": record["kept_established_n"],
             "reaped_pids": killed[:64]})
    except Exception:  # noqa: BLE001
        pass
    return record


def assess_shard_ownership(kernel_pid, workers) -> dict:
    """Pure readiness predicate: the kernel must own >=1 live shard with a listen port.

    Healthz/`/session` alone can pass while the kernel's shards are orphaned/unhealthy;
    this is the third readiness face ('shard owner / port consistency') the V15 kerneldied
    run was missing.
    """
    try:
        kp = int(kernel_pid or 0)
    except (TypeError, ValueError):
        kp = 0
    owned = []
    if kp > 0:
        for w in workers or []:
            try:
                if int(w.get("ppid") or 0) == kp:
                    owned.append({"pid": int(w.get("pid")),
                                  "listen": w.get("listen"),
                                  "alive_parent": bool(w.get("alive_parent")),
                                  "established": int(w.get("established") or 0)})
            except (TypeError, ValueError):
                continue
    reasons = []
    if kp <= 0:
        reasons.append("no_kernel_pid")
    if kp > 0 and not owned:
        reasons.append("no_owned_shard")
    for w in owned:
        if not w.get("alive_parent"):
            reasons.append("owned_shard_parent_dead:%s" % w.get("pid"))
        if not w.get("listen"):
            reasons.append("owned_shard_no_listen_port:%s" % w.get("pid"))
    return {"ok": not reasons, "kernel_pid": kp, "owned_n": len(owned),
            "owned": owned, "reason": (None if not reasons else ",".join(reasons))}


def _kernel_pid_from_healthz(kb) -> int:
    try:
        return int((kb or {}).get("pid") or 0)
    except (TypeError, ValueError):
        return 0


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
    _kc0, _kb0 = _http_json(KERNEL_BASE + "/healthz")
    rec["before"] = {"runtime_ports_pid": rt_before.get("pid"),
                     "kernel_pid": _kernel_pid_from_healthz(
                         _kb0 if isinstance(_kb0, dict) else None),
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
    # RUNTIME-V4: reap THIS run's orphaned shards before/around the kernel (re)start.
    # Restrict to kernel pids we have recorded (pidfile + last healthz); parent-alive
    # shards are always kept, so a reused healthy kernel is untouched.
    _kp = _read_json(KERNEL_PIDFILE) or {}
    for _pid in (_kp.get("pid"), (rec.get("before") or {}).get("kernel_pid")):
        try:
            if _pid:
                KNOWN_KERNEL_PIDS.add(int(_pid))
        except (TypeError, ValueError):
            pass
    rec["steps"]["reap_orphan_shards_pre_kernel"] = reap_orphan_shards(
        parent_pids=sorted(KNOWN_KERNEL_PIDS), label="restart_pre_kernel")
    rec["steps"]["kernel"] = ensure_kernel(env, seg_dir, force=False)
    _krec = rec["steps"]["kernel"] or {}
    if (_krec.get("healthy_before") is False
            and int(rec.get("before", {}).get("kernel_pid") or 0) > 0):
        RUNTIME_EXTRA["kernel_dropout_n"] = RUNTIME_EXTRA.get("kernel_dropout_n", 0) + 1
        rec["kernel_dropout"] = True
    rec["steps"]["reap_orphan_shards_post_kernel"] = reap_orphan_shards(
        parent_pids=sorted(KNOWN_KERNEL_PIDS), label="restart_post_kernel")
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


def ensure_ready_or_restart_memgated(segment: int, trigger: str,
                                     force_restart: bool = False) -> dict:
    """V13: a controlled restart needs avail >= 7200MB after a bounded wait.

    If the floor is not reached the restart is SKIPPED (`restart_skipped_low_mem`)
    and the CURRENT stack is reused (no new process is stacked on top of a memory
    peak). If the current stack CDP is not usable either, the batch stops with
    BLOCKED(restart_skipped_cdp_down). Adopted-ready is unchanged.
    """
    seg_dir = os.path.join(SEG_EVIDENCE_ROOT, "seg-%02d" % segment)
    pre = readiness()
    will_restart = bool(force_restart or not pre.get("ok"))
    if not will_restart:
        rec = ensure_ready_or_restart(segment, trigger, force_restart=False)
        rec["restart_skipped_low_mem"] = False
        rec["restart_mem_gate"] = {"ok": True, "skipped": "adopted_ready"}
        return rec
    gate = restart_mem_gate()
    if gate.get("ok"):
        rec = restart_instance(seg_dir, trigger)
        rec["segment"] = segment
        rec["restart_used"] = True
        rec["restart_skipped_low_mem"] = False
        rec["restart_mem_gate"] = gate
        rec["pre_readiness"] = {"ok": bool(pre.get("ok")), "checks": pre.get("checks")}
        try:
            _write_json(os.path.join(seg_dir, "restart.json"), rec)
        except Exception:  # noqa: BLE001
            pass
        return rec
    # floor not reached -> skip the restart, reuse the current stack only if its CDP is up
    cdp_now = cdp_gate()
    cur = readiness()
    cdp_ok = bool(cdp_now.get("ok"))
    rec = {"trigger": "restart_skipped_low_mem", "segment": segment,
           "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "restart_used": False, "restart_skipped_low_mem": True,
           "restart_mem_gate": gate, "avail_mb": gate.get("avail_mb"),
           "cdp_ok": cdp_ok, "cdp_gate": cdp_now,
           "pre_readiness": {"ok": bool(pre.get("ok")), "checks": pre.get("checks")},
           "current_readiness": {"ok": bool(cur.get("ok")), "checks": cur.get("checks")},
           "after_pids": _pids_from_detail(
               (cur.get("detail") if cur.get("ok") else pre.get("detail")) or {}),
           "ok": cdp_ok,
           "skipped_reason": "avail=%sMB < %dMB after %sms bounded wait"
                             % (gate.get("avail_mb"), RESTART_AVAIL_FLOOR_MB,
                                gate.get("waited_ms"))}
    os.makedirs(seg_dir, exist_ok=True)
    try:
        _write_json(os.path.join(seg_dir, "restart.json"), rec)
    except Exception:  # noqa: BLE001
        pass
    _log("SEG %02d restart SKIPPED low mem avail=%sMB (<%dMB); cdp_ok=%s"
         % (segment, gate.get("avail_mb"), RESTART_AVAIL_FLOOR_MB, cdp_ok))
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
        "--script-arg", "--mode", "--script-arg", "root-stop",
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
    # RUNTIME-V4: cut the live tree's connection peak (13 -> 10 sessions). 1 root +
    # 3 child + 6 grandchild = 10 nodes, still >= NODE_MIN(10). The stop_pilot_r17
    # harness reads R17_TREE_CHILDREN (clamped 3..6); default here keeps it explicit.
    env.setdefault("R17_TREE_CHILDREN", "3")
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
    s.update({"case_id": case_id, "arm": "root", "reason": reason,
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
    if rec.get("mode") == "child-stop":
        s = _mk_empty_sample(case_id, "child_stop_record_excluded", sp_path)
        s["record_mode"] = "child-stop"
        return s
    return V4.extract_sample(rec, case_id, sp_path, "root")


def _finalize_sample(sample: dict, segment: int) -> dict:
    judged = V4.validate_sample(sample, "root")
    sample["valid"] = bool(judged["valid"])
    sample["invalid_reason"] = judged["invalid_reason"]
    sample["invalid_class"] = (None if judged["valid"]
                               else V4.classify_invalid(sample))
    # FLIP55: authoritative short-tree flag from the FINAL invalid reason (reporting only).
    sample["tree_short"] = bool((not judged["valid"])
                                and str(judged["invalid_reason"] or "") == "tree_short_model")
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
def _count(values) -> dict:
    """Histogram of hashable values; None is bucketed as 'none'."""
    out = {}
    for v in values:
        k = "none" if v is None else str(v)
        out[k] = out.get(k, 0) + 1
    return out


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
    anomalies = [s for s in samples if V4.product_anomaly(s, "root")]
    return {
        "schema": "r17rerunv4.root_stop_n21.v1",
        "arm": "root-stop",
        "ts": _utc_stamp(),
        "instance": {"tag": INSTANCE_TAG, "offset": OFFSET, "ports": PORTS},
        "recipe_id": "r17add_ui_normal_stop",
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
        "excluded_child_stop_n": sum(1 for s in samples
                                     if s.get("record_mode") == "child-stop"),
        # completed bucket (human-ruled C): natural completions are counted SEPARATELY and
        # are excluded from valid_n (root-stop KPI) and from the DOM-flip gap tally.
        "natural_completion_n": sum(1 for s in samples if V4.is_natural_completion(s)),
        "natural_completion_cases": [s.get("case_id") for s in samples
                                     if V4.is_natural_completion(s)],
        "natural_completion_note": (
            "root truth terminal reason==completed (pre-stop or observed) => natural "
            "completion; not a root-stop KPI sample, not a DOM-flip gap"),
        # leaf FLIP55 (41s -> 55s flip window) reporting. All informational; the frozen valid
        # predicate / four-value merge are unchanged.
        "flip_window_s": sorted({s.get("flip_window_s") for s in samples
                                 if s.get("flip_window_s") is not None}),
        "flip_wait_ms": V4.dist_stats([s.get("flip_wait_ms") for s in samples]),
        "flip_early_exit_reason_n": _count([s.get("flip_early_exit_reason") for s in samples]),
        "flip_late_rescued_n": sum(1 for s in samples
                                   if s.get("flip_late_rescued") is True),
        "flip_late_rescued_cases": [s.get("case_id") for s in samples
                                    if s.get("flip_late_rescued") is True],
        "dom_succeeded_vs_interrupted_n": sum(
            1 for s in samples if s.get("dom_succeeded_vs_interrupted") is True),
        "dom_succeeded_vs_interrupted_cases": [
            s.get("case_id") for s in samples
            if s.get("dom_succeeded_vs_interrupted") is True],
        "tree_short_n": sum(1 for s in samples if s.get("tree_short") is True),
        "tree_short_rate": (round(sum(1 for s in samples if s.get("tree_short") is True)
                                  / float(len(samples)), 3) if samples else None),
        # YIELD3: in-segment WS reseed/reconnect telemetry (informational only).
        "in_segment_reconnects": {
            "n_cases": len(samples),
            "total": sum(int(s.get("in_segment_reconnects") or 0) for s in samples),
            "cases_with_reconnect": sum(1 for s in samples
                                        if int(s.get("in_segment_reconnects") or 0) > 0),
            "max": max([int(s.get("in_segment_reconnects") or 0) for s in samples] or [0]),
            "by_case": [{"case_id": s.get("case_id"),
                         "n": int(s.get("in_segment_reconnects") or 0)}
                        for s in samples
                        if int(s.get("in_segment_reconnects") or 0) > 0],
        },
        "case_seconds": V4.dist_stats([s.get("wall_actual_s") for s in samples]),
        "flip55_note": (
            "flip_late_rescued = flip observed at 41s < t <= 55s; "
            "dom_succeeded_vs_interrupted = DOM ended succeeded but kernel interrupted "
            "(not a stop, stays invalid); tree_short = invalid_reason==tree_short_model"),
        "product_anomaly_n": len(anomalies),
        "product_anomaly_cases": [s.get("case_id") for s in anomalies],
        "segments_n": len(segments),
        "segments": segments,
        "cache_fail_n": cache_fails,
        "cdp_dead_segments_consecutive": cdp_dead_segments,
        # ---- RUNTIME-V4 runtime-stability accounting (informational; KPI unchanged) ----
        "tree_children_env": RUNTIME_EXTRA.get("tree_children_env"),
        "orphan_shard_reaped_total": RUNTIME_EXTRA.get("orphan_reaped_total", 0),
        "orphan_reap_events": RUNTIME_EXTRA.get("orphan_reap_events", []),
        "kernel_dropout_n": RUNTIME_EXTRA.get("kernel_dropout_n", 0),
        # ---- V13 restart-memory gate reporting (test-side only) ----
        "restart_skipped_low_mem_n": sum(
            1 for s in segments
            if s.get("restart_skipped_low_mem")
            or (s.get("restart") or {}).get("restart_skipped_low_mem")),
        "restart_skipped_low_mem_segments": [
            s.get("segment") for s in segments
            if s.get("restart_skipped_low_mem")
            or (s.get("restart") or {}).get("restart_skipped_low_mem")],
        "startup_mem_gate": (resources or {}).get("startup_mem_gate"),
        "avail_wait_ms_total": (resources or {}).get("avail_wait_ms_total"),
        "resource_timeline_file": RESOURCE_TIMELINE_PATH,
        "resource_gates": {"startup_floor_mb": STARTUP_AVAIL_FLOOR_MB,
                           "pre_case_floor_mb": AVAIL_FLOOR_MB,
                           "restart_floor_mb": RESTART_AVAIL_FLOOR_MB,
                           "wait_interval_s": AVAIL_WAIT_INTERVAL_S,
                           "wait_max_s": AVAIL_WAIT_MAX_S},
        "D_total_ms": V4.dist_stats([s.get("D_total") for s in valid]),
        "identity_ms": V4.dist_stats([s.get("identity_ms") for s in valid]),
        "identity_scope": sorted({s.get("identity_scope") for s in valid
                                  if s.get("identity_scope")}),
        "max_node_ms": V4.dist_stats([s.get("max_node") for s in valid]),
        "verdict": stop.get("verdict"),
        "verdict_reason": stop.get("verdict_reason"),
        "valid_definition": (
            'verdict=="PASS" and pointer_mode=="real" and dom_click_used is False '
            'and trusted_n>=2 and hit.inAnchor is True and t_stop_from_trusted is True '
            'and terminal_count==1 and D_total is not None and max_node>=10 '
            'and identity_ms<=2 (CONTRACT_V4 §5)'),
        "no_latency_threshold": "root-stop reports the D_total distribution only; the "
                                "<300ms bar belongs to the P5 child-stop arm",
        "stop_conditions": STOP_CONDITIONS,
        "four_value_rule": {
            "PASS": "valid_n>=21",
            "FAIL": "instrument-established product anomaly (or, for P5, valid_n>=21 with "
                    "p50/p95>=300ms)",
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
        "note": "adapter_status/adapter_rc are diagnostic extras only; the four-value "
                "verdict is computed from the frozen VALID definition. /json is used by "
                "the pre-case gate and by one cache seed per segment; the case itself uses "
                "the WS-only bypass.",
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
    # ---- V13 startup memory gate: avail >= 7500MB (bounded 10s x <=120s) ----
    startup_gate = startup_mem_gate()
    resources = {"rss_peak_mb": _self_rss_mb(),
                 "avail_min_mb": startup_gate.get("avail_mb", _avail_mb()),
                 "avail_start_mb": None, "rss_start_mb": None,
                 "avail_wait_ms_total": int(startup_gate.get("waited_ms") or 0),
                 "startup_mem_gate": startup_gate}
    resources["avail_start_mb"] = resources["avail_min_mb"]
    resources["rss_start_mb"] = resources["rss_peak_mb"]
    if not startup_gate.get("ok"):
        pre0 = {"ok": False, "checks": {"startup_mem_floor": False,
                                        "own_stack_guard": _own_stack_guard()["ok"]},
                "detail": {"avail_mb": startup_gate.get("avail_mb"),
                           "floor_mb": STARTUP_AVAIL_FLOOR_MB},
                "startup_mem_gate": startup_gate,
                "args_effective": dict(ARGS_EFFECTIVE),
                "env_passthrough": env_passthrough_report(),
                "env_passthrough_note": ("keys + set/not-set only; values never recorded")}
        _write_json(os.path.join(OUT_ROOT, "preflight.json"), pre0)
        stop = {"code": "BLOCKED(resource_pressure)", "reason": "resource_pressure",
                "verdict": "BLOCKED(resource_pressure)",
                "verdict_reason": ("startup avail=%sMB < %dMB after %sms bounded wait; "
                                   "stack not started"
                                   % (startup_gate.get("avail_mb"),
                                      STARTUP_AVAIL_FLOOR_MB,
                                      startup_gate.get("waited_ms")))}
        summary = _build_summary(started, [], [], resources, stop, pre0, 0, 0)
        _write_json(SUMMARY_PATH, summary)
        _write_report(summary, [], [])
        _log("BLOCKED(resource_pressure) startup avail=%sMB < %dMB (waited %sms)"
             % (startup_gate.get("avail_mb"), STARTUP_AVAIL_FLOOR_MB,
                startup_gate.get("waited_ms")))
        return 1

    # RUNTIME-V4: one-time global shard-orphan reap (parent dead + no ESTABLISHED conn)
    # to clear the leaked backlog (V15 kerneldied left 246). Only unowned shards are
    # killed; every pid is recorded. Live-parent shards are always kept.
    _glob_orphan = reap_orphan_shards(parent_pids=None, label="batch_start_global")
    _write_json(os.path.join(OUT_ROOT, "orphan_reap_batch_start.json"), _glob_orphan)
    _log("ORPHAN_REAP batch_start reaped=%d kept=%d alive_after=%d"
         % (_glob_orphan.get("reaped_n"), _glob_orphan.get("kept_n"),
            len(_glob_orphan.get("alive_after") or [])))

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
            global_stop = _fs("target_met", "PASS", "valid_n=%d >= %d"
                              % (valid_n, TARGET_VALID))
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
        rr = ensure_ready_or_restart_memgated(seg, trigger, force_restart=(seg > 1))
        _rmg = rr.get("restart_mem_gate") or {}
        if isinstance(_rmg, dict) and _rmg.get("waited_ms"):
            resources["avail_wait_ms_total"] = (
                int(resources.get("avail_wait_ms_total") or 0) + int(_rmg["waited_ms"]))
            if _rmg.get("avail_mb") is not None:
                resources["avail_min_mb"] = min(resources["avail_min_mb"],
                                                _rmg["avail_mb"])
        seg_rec["restart_skipped_low_mem"] = bool(rr.get("restart_skipped_low_mem"))
        seg_rec["restart"] = {
            "trigger": rr.get("trigger"), "restart_used": rr.get("restart_used"),
            "restart_skipped_low_mem": bool(rr.get("restart_skipped_low_mem")),
            "restart_mem_gate": rr.get("restart_mem_gate"),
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
            if rr.get("restart_skipped_low_mem"):
                seg_rec["stop_reason"] = "restart_skipped_cdp_down"
                segments.append(seg_rec)
                _append_jsonl(SEGMENTS_PATH, seg_rec)
                global_stop = _fs(
                    "restart_skipped_cdp_down", "BLOCKED(restart_skipped_cdp_down)",
                    "restart skipped at avail=%sMB < %dMB and current stack CDP is down"
                    % (rr.get("avail_mb"), RESTART_AVAIL_FLOOR_MB))
                _log("SEG %02d BLOCKED(restart_skipped_cdp_down) avail=%sMB"
                     % (seg, rr.get("avail_mb")))
                break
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
            case_id = "R17ROOTV4-S%d-%02d-%s" % (seg, j + 1, _utc_stamp())
            avail = _avail_mb()
            rss = _self_rss_mb()
            _timeline("pre_case_initial", avail, AVAIL_FLOOR_MB, avail >= AVAIL_FLOOR_MB,
                      None, {"case_id": case_id, "segment": seg, "rss_mb": rss})
            resources["avail_min_mb"] = min(resources["avail_min_mb"], avail)
            resources["rss_peak_mb"] = max(resources["rss_peak_mb"], rss)
            if rss > RSS_LIMIT_MB:
                seg_stop = "resource"
                seg_rec["blocked_case_id"] = case_id
                seg_rec["resource_gate"] = {"rss_mb": rss, "rss_limit_mb": RSS_LIMIT_MB}
                global_stop = _fs("resource", "BLOCKED(resource)",
                                  "rss=%sMB > %sMB (case %s)"
                                  % (rss, RSS_LIMIT_MB, case_id))
                break
            if avail < AVAIL_FLOOR_MB:
                # V13: hard pre-case floor, bounded wait 10s x <=120s; never bypassable.
                gate = case_mem_gate()
                resources["avail_wait_ms_total"] = (
                    int(resources.get("avail_wait_ms_total") or 0)
                    + int(gate.get("waited_ms") or 0))
                resources["avail_min_mb"] = min(resources["avail_min_mb"],
                                                gate.get("avail_mb") or avail)
                seg_rec["resource_gate"] = dict(gate, case_id=case_id)
                avail = gate.get("avail_mb")
                if not gate.get("ok"):
                    seg_stop = "resource"
                    seg_rec["blocked_case_id"] = case_id
                    global_stop = _fs(
                        "resource_pressure", "BLOCKED(resource_pressure)",
                        "pre-case avail=%sMB < %dMB after %sms bounded wait (case %s)"
                        % (avail, AVAIL_FLOOR_MB, gate.get("waited_ms"), case_id))
                    _log("BLOCKED(resource_pressure) pre-case %s avail=%sMB < %dMB "
                         "waited=%sms" % (case_id, avail, AVAIL_FLOOR_MB,
                                          gate.get("waited_ms")))
                    break
                rss = _self_rss_mb()
                resources["rss_peak_mb"] = max(resources["rss_peak_mb"], rss)
            health = {"case_id": case_id, "segment": seg,
                      "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                      "avail_start_mb": avail, "rss_mb": rss}

            # ---- pre-case CDP gate (/json/version x2) ----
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
                _log("CASE %s cdp_not_ready_pre_case -> segment restart" % case_id)
                break

            # ---- WS page cache (bypass the DevTools HTTP wedge for the case) ----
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

            # ---- post-case: ONE read + bounded 45s recovery ----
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
            _log("CASE %s verdict=%s valid=%s class=%s raw=%s D_total=%s id=%s "
                 "adapter=%s wall=%ss post_cdp=%s"
                 % (case_id, sample.get("verdict"), sample.get("valid"),
                    sample.get("invalid_class"), sample.get("invalid_reason"),
                    sample.get("D_total"), sample.get("identity_ms"),
                    sample.get("adapter_status"), sample.get("adapter_wall_actual_s"),
                    post_ok))

            # pointer regression guard (instrument-level, same as V3)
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
            global_stop = _fs("target_met", "PASS",
                              "valid_n=%d >= %d" % (valid_n, TARGET_VALID))
            break
        if len(samples) >= MAX_ATTEMPTS:
            global_stop = _fs("attempts_budget")
            break
        if time.monotonic() - started >= WALL_BUDGET_S:
            global_stop = _fs("wall_budget")
            break

    anomalies = [s for s in samples if V4.product_anomaly(s, "root")]
    if global_stop and global_stop.get("verdict"):
        verdict = global_stop["verdict"]
        verdict_reason = global_stop.get("verdict_reason") or global_stop.get("reason")
    elif anomalies:
        verdict = "FAIL"
        verdict_reason = ("instrument-established product anomaly in %d case(s)"
                          % len(anomalies))
    elif valid_n >= TARGET_VALID:
        verdict = "PASS"
        verdict_reason = "valid_n=%d >= %d" % (valid_n, TARGET_VALID)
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
    _log("DONE verdict=%s valid_n=%d attempts=%d segments=%d cache_fails=%d "
         "cdp_dead=%d" % (verdict, valid_n, len(samples), len(segments), cache_fails,
                          cdp_dead_segments))
    return 0 if verdict == "PASS" else 1


def _write_report(summary: dict, samples: list, segments: list) -> None:
    lines = []
    lines.append("# R17 root-stop n>=21 sampling (R17-RERUN-V4 / leaf N runner)\n")
    lines.append("**Verdict: `%s`** — %s\n" % (summary["verdict"],
                                               summary["verdict_reason"]))
    lines.append("Instance `dev-70` (vite 5243 / cdp 9403 / api 23403 / bridge 8781 / "
                 "kernel 23342). Entry = F40 adapter, `--mdlt-gate hard`, manifest "
                 "`%s`, recipe `r17add_ui_normal_stop` 1.0.0, approval ref `%s`.\n"
                 % (summary["manifest"], APPROVAL_REF))
    lines.append("## Method\n")
    lines.append("- Segmented controlled restart of the dev-70 OWN stack only "
                 "(recorded PID / own tree). Never kills by name/port; never touches "
                 "shared kernel 4096/23336, shared bridge 8770, HSG 8779, Cherry 23333, dev-77.")
    lines.append("- Pre-case CDP gate = `/json/version` twice consecutively (5s timeout, "
                 "2s interval, <=60s). Post-case = ONE read + bounded 45s recovery.")
    lines.append("- One HTTP `/json/list` seeds the WS page cache per segment; the case "
                 "itself uses the WS-only bypass (`rp_v3.open_cdp`). Cache path is this "
                 "run's `cdp_page_cache.json` (R17_CDP_CACHE), not the V3 dir.")
    lines.append("- Segment cap 6 cases; global caps 8 segments / 60 attempts / 3600s "
                 "(code-level). One adapter retry is NOT automatic (blind retry is "
                 "forbidden); recovery is bounded and segment-scoped.")
    lines.append("- Root-stop action = composer pause via CDP trusted pointer; no "
                 "`element.click()` on the KPI path. DOM click never enters the KPI.\n")
    lines.append("## Criteria (frozen, CONTRACT_V4 §5)\n")
    lines.append("```text")
    lines.append(summary["valid_definition"])
    lines.append("```\n")
    lines.append("Identity semantics: `identity_ms` is cross-process "
                 "`|D_total-(A_main+B_render)|` when those fields exist; otherwise it is "
                 "the instrument-consistency value `|D_total-(t_ui-t_stop)|` and is "
                 "labelled `identity_scope=instrument_consistency`. It is NOT claimed as "
                 "a cross-process identity. Samples with no identity value are invalid "
                 "(`other:identity_missing`).\n")
    lines.append("Invalid classes: `invalid(pointer_not_real)` / `invalid(identity_exceeded)` "
                 "/ `invalid(wall_artifact)` / `invalid(dom_flip_missing)` / "
                 "`invalid(cdp_unstable)` / `invalid(gate_not_reached)` / "
                 "`invalid(other:<raw>)`. No `<300ms` threshold for root-stop.\n")
    lines.append("## Results\n")
    lines.append("- attempts: **%d**; segments: **%d**; valid_n: **%d**; cache_fail_n: %d; "
                 "cdp_dead_segments_consecutive: %d"
                 % (summary["count_attempted"], summary["segments_n"],
                    summary["valid_n"], summary["cache_fail_n"],
                    summary["cdp_dead_segments_consecutive"]))
    lines.append("- invalid_by_class: `%s`"
                 % json.dumps(summary["invalid_by_class"], ensure_ascii=False))
    lines.append("- invalid_raw_by_reason: `%s`"
                 % json.dumps(summary["invalid_raw_by_reason"], ensure_ascii=False))
    lines.append("- natural_completion bucket (not KPI, not flip gap): **%d** `%s`"
                 % (summary.get("natural_completion_n", 0),
                    json.dumps(summary.get("natural_completion_cases") or [],
                               ensure_ascii=False)))
    st = summary["D_total_ms"]
    lines.append("- D_total (ms, valid only, nearest-rank): n=%s p50=%s p95=%s min=%s "
                 "max=%s mean=%s" % (st["n"], st["p50"], st["p95"], st["min"], st["max"],
                                     st["mean"]))
    it = summary["identity_ms"]
    lines.append("- identity_ms (valid only): n=%s p50=%s max=%s; scope(s)=%s"
                 % (it["n"], it["p50"], it["max"],
                    json.dumps(summary["identity_scope"], ensure_ascii=False)))
    fwm = summary.get("flip_wait_ms") or {}
    cs = summary.get("case_seconds") or {}
    lines.append("- flip window (leaf FLIP55): %s s; flip_wait_ms(dist, all attempts): "
                 "n=%s p50=%s p95=%s max=%s mean=%s"
                 % (summary.get("flip_window_s"), fwm.get("n"), fwm.get("p50"),
                    fwm.get("p95"), fwm.get("max"), fwm.get("mean")))
    lines.append("- flip_late_rescued (41s<t<=55s): **%d** `%s`; early-exit reasons: `%s`"
                 % (summary.get("flip_late_rescued_n", 0),
                    json.dumps(summary.get("flip_late_rescued_cases") or [],
                               ensure_ascii=False),
                    json.dumps(summary.get("flip_early_exit_reason_n") or {},
                               ensure_ascii=False)))
    lines.append("- dom_succeeded_vs_interrupted (not a stop): **%d** `%s`; tree_short: "
                 "**%d** (rate %s)"
                 % (summary.get("dom_succeeded_vs_interrupted_n", 0),
                    json.dumps(summary.get("dom_succeeded_vs_interrupted_cases") or [],
                               ensure_ascii=False),
                    summary.get("tree_short_n", 0), summary.get("tree_short_rate")))
    lines.append("- mean per-case seconds (instrument wall, all attempts): %s (n=%s)"
                 % (cs.get("mean"), cs.get("n")))
    _isc = summary.get("in_segment_reconnects") or {}
    lines.append("- in_segment_reconnects (YIELD3 WS reseed/reconnect, informational): total=%s "
                 "cases_with_reconnect=%s max=%s"
                 % (_isc.get("total"), _isc.get("cases_with_reconnect"), _isc.get("max")))
    res = summary["resources"]
    lines.append("- resources (own): RSS peak=%sMB; avail min=%sMB (start %sMB)"
                 % (res["rss_peak_mb"], res["avail_min_mb"], res["avail_start_mb"]))
    rg = summary.get("resource_gates") or {}
    lines.append("- memory gates (V13, test-side): startup>=%sMB / pre-case>=%sMB / "
                 "restart>=%sMB; bounded wait %ss x<=%ss; restart_skipped_low_mem=%s %s; "
                 "avail_wait_total=%sms; timeline=%s"
                 % (rg.get("startup_floor_mb"), rg.get("pre_case_floor_mb"),
                    rg.get("restart_floor_mb"), rg.get("wait_interval_s"),
                    rg.get("wait_max_s"), summary.get("restart_skipped_low_mem_n"),
                    json.dumps(summary.get("restart_skipped_low_mem_segments") or []),
                    summary.get("avail_wait_ms_total"),
                    summary.get("resource_timeline_file")))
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
    lines.append("| # | seg | case_id | verdict | valid | class | D_total(ms) | id(ms) | "
                 "max_node | flip_wait(ms) | late_rescued | dom_succ_vs_int |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for idx, s in enumerate(samples, 1):
        lines.append("| %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |"
                     % (idx, s.get("segment"), s.get("case_id"), s.get("verdict"),
                        s.get("valid"), s.get("invalid_class") or "",
                        s.get("D_total"), s.get("identity_ms"), s.get("max_node"),
                        s.get("flip_wait_ms"), s.get("flip_late_rescued"),
                        s.get("dom_succeeded_vs_interrupted")))
    lines.append("")
    lines.append("## Residuals / boundary\n")
    lines.append("- Root-stop != P5 child-stop; not a child-stop baseline, and root-stop "
                 "samples never enter the P5 denominator (CONTRACT_V4 §3).")
    lines.append("- Only reports the D_total distribution; no `<300ms` gate for root-stop.")
    lines.append("- No product / F701-a / global closure claim. Independent comparison and "
                 "recompute belong to the comparison leaf.")
    lines.append("- Kernel/bridge data is never deleted; shared surfaces untouched.\n")
    lines.append("## Recompute\n")
    lines.append("```powershell")
    lines.append("python test_reports/_harness/test_entry_adapter.py "
                 "--script test_reports/r17/_harness/stop_pilot_r17.py "
                 "--script-arg --arm --script-arg clean --script-arg --mode "
                 "--script-arg root-stop --script-arg --case-id --script-arg <ID> "
                 "--script-arg --out-dir --script-arg <EVID>/run --case-id <ID> "
                 "--evidence-dir <EVID> --mdlt-gate hard --manifest "
                 ".opencode/skills/mdlt-machinery/references/manifests/"
                 "r17add_ui_normal_stop.md --case-timeout-s 120 "
                 "--whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 "
                 "--approved-overrun --approval-ref %s" % APPROVAL_REF)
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
        "v4_common_imported": V4.IDENTITY_TOL_MS == 2.0,
        "cache_under_v4": os.path.abspath(CACHE_PATH).startswith(os.path.abspath(OUT_ROOT)),
    }
    guard = _own_stack_guard()
    checks["own_stack_guard"] = guard["ok"]
    print(json.dumps({"check_only": True, "ok": all(checks.values()),
                      "checks": checks, "own_stack_guard": guard,
                      "batch_name": BATCH_NAME,
                      "out_root": OUT_ROOT, "cache_path": CACHE_PATH,
                      "approval_ref": APPROVAL_REF, "budgets": STOP_CONDITIONS,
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
                              args.extract_check, "root",
                              CHERRY_DB, TRUTH_DB)
        s = _finalize_sample(s, 0)
        print(json.dumps({"sample": s}, ensure_ascii=False, indent=1))
        return 0 if s.get("valid") else 1
    return run_batch()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
