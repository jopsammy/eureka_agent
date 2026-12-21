# -*- coding: utf-8 -*-
"""R17 same-stack paired runner (copy-modify from R16.5; r16_5 originals untouched).

Stack (all owned by this leaf; nothing shared is started/stopped/restarted):
  * isolated test kernel        : modules/模块i_EurekaProkaryon/session/server.py --config
                                  (truth DB + settings + logs isolated under
                                   test_reports/r17/arms/<arm>/kernel-data-<offset>/**)
  * dedicated bridge            : modules/模块0_核适配层/u0_bridge_standalone.py
                                  (EUREKA_KERNEL_BASE_URL=http://127.0.0.1:<kernel port>)
  * dev-<offset>                : vite 5173+offset / cdp 9333+offset / api 23333+offset
                                  (+api+1), all env-overridable (R17_*)
  * record-only read-only       : shared bridge 8770 / shared kernel 23336 / Cherry 23333 / 4096
Real question set (guidance §1.1): Q1 trusted D_total, Q2 where it is spent, Q3 which notify
wakes the app root (C2), Q4 post-MO 224.7ms real-or-observer (PAINT-IND), Q5 R17 go/no-go.
Single test entry: test_reports/_harness/test_entry_adapter.py (F40).
  case<=120s / whole<=120s / step<=30s / stall<=30s; each batch loop bounded by BATCH_WALL_S.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import psutil

_no_proxy = (os.environ.get("NO_PROXY") or os.environ.get("no_proxy") or "")
for _h in ("127.0.0.1", "localhost"):
    if _h not in _no_proxy:
        _no_proxy = (_no_proxy + "," + _h) if _no_proxy else _h
os.environ["NO_PROXY"] = _no_proxy
os.environ["no_proxy"] = _no_proxy

HERE = Path(__file__).resolve().parent
ROOT = Path(r"D:\eureka_agent")
R17 = ROOT / "test_reports" / "r17"
ARMS_ROOT = R17 / "arms"
def _argv_arm():
    argv = sys.argv[1:]
    if "--arm" in argv:
        i = argv.index("--arm")
        if i + 1 < len(argv):
            val = argv[i + 1].strip().lower()
            if val in ("clean", "storm", "rep", "micro"):
                return val
    return None


ARM = (os.environ.get("R155F_ARM") or "").strip().lower() or _argv_arm() or None
ARM_ROOT = ARMS_ROOT / (ARM or "_unset")

OFFSET = int(os.environ.get("R17_OFFSET", "70"))
CDP_PORT = int(os.environ.get("R17_CDP_PORT", str(9333 + OFFSET)))
VITE_PORT = int(os.environ.get("R17_VITE_PORT", str(5173 + OFFSET)))
API_PORT = int(os.environ.get("R17_API_PORT", str(23333 + OFFSET)))
API_PLUS1 = int(os.environ.get("R17_API_PLUS1", str(API_PORT + 1)))
DEV_PORTS = (VITE_PORT, CDP_PORT, API_PORT)
BRIDGE_PORT = int(os.environ.get("R17_BRIDGE_PORT", "8781"))
KERNEL_PORT = int(os.environ.get("R17_KERNEL_PORT", "23342"))
INSTANCE_TAG = os.environ.get("R17_INSTANCE_TAG", "dev-%d" % OFFSET)


def _arm_user_data_dir():
    """Canonical per-offset userData (contract V2 §4.1); env override wins."""
    override = (os.environ.get("R17_USER_DATA_DIR") or "").strip()
    if override:
        return Path(override)
    return ARM_ROOT / ("userData-%d" % OFFSET)


def _arm_kernel_data_dir():
    """Canonical per-offset kernel-data (contract V2 §4.2); env override wins."""
    override = (os.environ.get("R17_KERNEL_DATA") or "").strip()
    if override:
        return Path(override)
    return ARM_ROOT / ("kernel-data-%d" % OFFSET)


def _load_shared_expected():
    """Read-only baseline owners (never starts anything); empty when not recorded."""
    p = ROOT / "test_reports" / "r17" / "shared" / "owners.json"
    try:
        obj = json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}
    out = {}
    for key, port in (("kernel", 23336), ("bridge", 8770)):
        owners = (obj.get(key) or {}).get("owners")
        if isinstance(owners, list):
            out[port] = owners
    return out


OUT_ROOT = ARM_ROOT / "out"
RAW_ROOT = ARM_ROOT / "raw"
TRACE_DIR = ARM_ROOT / "trace"
EVIDENCE_ROOT = ARM_ROOT / "f40"
CASES_DIR = ARM_ROOT / "cases"
INSTRUMENT = ARM_ROOT / "instrument"
GATE = ARM_ROOT / "gate"
SMOKE = ARM_ROOT / ("smoke_%d" % OFFSET)
STATE_PATH = ARM_ROOT / ("state_r17_%d.json" % OFFSET)
PREFLIGHT_PATH = ARM_ROOT / ("preflight_%d.json" % OFFSET)
ADAPTER = ROOT / "test_reports" / "_harness" / "test_entry_adapter.py"
PROBE = HERE / "probe_r17.py"
LAUNCHER = HERE / "launch_dev70_r17.py"
KERNEL_LAUNCHER = HERE / "kernel_launcher_r17.py"
LAUNCH_JSON = GATE / ("launch_dev70_%d.json" % OFFSET)
LEGACY_LAUNCH_JSON = GATE / "launch_dev70.json"
KERNEL_LAUNCH = GATE / ("kernel_launch_%d.json" % OFFSET)
DEV_LOG = ARM_ROOT / "logs" / ("dev70_stdout_%d.log" % OFFSET)
TRACE = HERE / "trace_sidecar_r17.py"
R11_DEFAULTS = HERE / "r11_defaults_r17.json"
U0_BRIDGE = ROOT / "modules" / "模块0_核适配层" / "u0_bridge_standalone.py"
MODULES = ROOT / "modules"
BRIDGE_MODULE = "模块0_核适配层.u0_bridge_standalone"

RECORD_ONLY = (8770, 23336, 23333, 8779, 4096)
EXTERNAL_RECORD = (5232, 9392, 23392, 23407)
# Shared-face owners observed at R17 kickoff (informational; drift is gated separately by
# shared_infra_r17.py --verify and by cleanup record_only_unchanged). NEVER restarted.
SHARED_EXPECTED = _load_shared_expected()
BRIDGE_GUARD = GATE / ("bridge_guard_%d.json" % OFFSET)
BRIDGE_SIDECAR = ROOT / "test_reports" / "instances" / INSTANCE_TAG / "logs" / "bridge_instance.json"
BRIDGE_LOG_DIR = ARM_ROOT / "bridge_logs"
BRIDGE_STDERR = ARM_ROOT / "logs" / ("bridge_stderr_%d.log" % BRIDGE_PORT)
BRIDGE_EVENTS = ARM_ROOT / "logs" / ("bridge_events_%d.log" % BRIDGE_PORT)
BRIDGE_STDOUT = ARM_ROOT / "logs" / ("bridge_guard_stdout_%d.log" % BRIDGE_PORT)
USER_DATA = _arm_user_data_dir()
KERNEL_DATA = _arm_kernel_data_dir()
TRUTH_DB = KERNEL_DATA / "truth_eureka.db"
CHERRY_DB = USER_DATA / "Data" / "agents.db"
RUNTIME_PORTS = ROOT / "test_reports" / ("runtime_ports_%s.json" % INSTANCE_TAG)
REGISTRY = ROOT / "test_reports" / "instances" / "OFFSET_REGISTRY.md"
DISK_GATE_MB = int(os.environ.get("R17_DISK_GATE_MB", "3072"))
DEV_LOG_CAP_MB = int(os.environ.get("R17_DEV_LOG_CAP_MB", "256"))

CASE_WALL_S = 120
WHOLE_WALL_S = 120
OUTER_WALL_S = 135
STEP_WALL_S = 30
STALL_WALL_S = 30
AVAIL_HARD_MB = 6144
AVAIL_TARGET_MB = 8192
SELF_RSS_LIMIT_MB = 1024
BATCH_WALL_S = 300
SMOKE_WALL_S = 285
NO_WINDOW = 0x08000000
DETACHED = 0x00000008
DEV_LOG_TAIL = 12 * 1024 * 1024

T0 = time.monotonic()


class Blocked(Exception):
    pass


def elapsed():
    return round(time.monotonic() - T0, 1)


def log(msg, **kw):
    payload = {"t": elapsed(), "msg": msg}
    payload.update(kw)
    print(json.dumps(payload, ensure_ascii=False), flush=True)


def write_json(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = str(path) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1, default=str)
    os.replace(tmp, str(path))


def read_json(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def now_ms():
    return int(time.time() * 1000)


def port_open(port):
    s = socket.socket()
    s.settimeout(0.4)
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()


def port_bindable(port):
    """True when we could bind 127.0.0.1:port right now (catches Bound-but-not-LISTEN holds)."""
    s = socket.socket()
    s.settimeout(0.5)
    try:
        s.bind(("127.0.0.1", port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def listeners(port):
    out = set()
    try:
        for c in psutil.net_connections(kind="inet"):
            if c.laddr and c.laddr.port == port and c.status == psutil.CONN_LISTEN and c.pid:
                out.add(c.pid)
    except Exception:  # noqa: BLE001
        return []
    return sorted(out)


def all_listeners(ports):
    return {str(p): listeners(p) for p in ports}


def avail_mb():
    return int(psutil.virtual_memory().available / (1024 * 1024))


def disk_free_mb(path=ROOT):
    import shutil
    return round(shutil.disk_usage(str(path)).free / (1024 * 1024))


def rotate_dev_log():
    """Bound the dev stdout log without deleting evidence: rename to a timestamped .old."""
    info = {"path": str(DEV_LOG), "cap_mb": DEV_LOG_CAP_MB, "rotated": False}
    try:
        if not DEV_LOG.exists():
            return info
        size_mb = DEV_LOG.stat().st_size / (1024 * 1024)
        info["size_mb"] = round(size_mb, 1)
        if size_mb < DEV_LOG_CAP_MB:
            return info
        stamp = time.strftime("%Y%m%dT%H%M%S")
        dest = DEV_LOG.with_name(DEV_LOG.name + ".old." + stamp)
        os.replace(str(DEV_LOG), str(dest))
        info.update({"rotated": True, "archived_to": str(dest)})
    except OSError as exc:
        info["error"] = "%s:%s" % (type(exc).__name__, str(exc)[:160])
    return info


def self_rss_mb():
    return round(psutil.Process().memory_info().rss / (1024 * 1024), 1)


def http_json(method, url, body=None, timeout=6.0):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=max(0.5, timeout)) as resp:
            raw = resp.read(400000).decode("utf-8", "replace")
            return int(resp.status), (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as exc:
        try:
            raw = exc.read(8000).decode("utf-8", "replace")
            return int(exc.code), (json.loads(raw) if raw else None)
        except Exception:  # noqa: BLE001
            return int(exc.code), None
    except Exception as exc:  # noqa: BLE001
        return "ERR", {"error": "%s: %s" % (type(exc).__name__, str(exc)[:200])}


def bridge_health():
    st, body = http_json("GET", "http://127.0.0.1:%d/healthz" % BRIDGE_PORT, timeout=5)
    data = (body or {}).get("data") if isinstance(body, dict) else {}
    data = data if isinstance(data, dict) else {}
    return {"status": st, "pid": data.get("pid"), "startedAt": data.get("startedAt"),
            "kernel_backend": data.get("kernel_backend"),
            "bridgeCounters": data.get("bridgeCounters"),
            "kernel_timing": data.get("kernel_timing")}


def kernel_health():
    st, body = http_json("GET", "http://127.0.0.1:%d/healthz" % KERNEL_PORT, timeout=5)
    return {"status": st, "body": body}


def kernel_session_status():
    st, body = http_json("GET", "http://127.0.0.1:%d/session/status?directory=%s"
                         % (KERNEL_PORT, urllib.parse.quote(str(ROOT))), timeout=5)
    return {"status": st, "body": body}


def kernel_busy_ids():
    st, body = http_json("GET", "http://127.0.0.1:%d/session/status?directory=%s"
                         % (KERNEL_PORT, urllib.parse.quote(str(ROOT))), timeout=4)
    ids = []
    if isinstance(body, dict):
        for sid, v in body.items():
            typ = v.get("type") if isinstance(v, dict) else v
            if typ == "busy":
                ids.append(sid)
    elif isinstance(body, list):
        ids = [x for x in body if isinstance(x, str)]
    return st, sorted(ids)


# ------------------------------------------------------------------ state
STATE = read_json(STATE_PATH, {}) or {}
STATE.setdefault("pids", {})
STATE.setdefault("cases", [])
STATE.setdefault("started_at", time.strftime("%Y-%m-%dT%H:%M:%S"))


def save_state():
    STATE["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    write_json(STATE_PATH, STATE)


REGISTRY_MARK = "| %d (" % OFFSET


def registry_note():
    return ("preflight FREE vite %d / cdp %d / api %d / api+1 %d / bridge %d / kernel %d; "
            "kernel data isolated under test_reports/r17/arms/<arm>/kernel-data-%d/**; "
            "shared 8770/23336/23333/4096 read-only attach, NOT restarted; "
            "dev-59 5232/9392/23392 untouched; evidence test_reports/r17/**"
            % (VITE_PORT, CDP_PORT, API_PORT, API_PLUS1, BRIDGE_PORT, KERNEL_PORT, OFFSET))


def registry_append(text):
    """Append-only: exactly ONE claim row is written (release evidence stays in arms/<arm>)."""
    row = ("%s | dev isolated instance (tag=%s) + DEDICATED bridge %d + "
           "ISOLATED kernel %d | R17 | **%s** | %s | - | %s |"
           % (REGISTRY_MARK.split(" | ", 1)[0], INSTANCE_TAG, BRIDGE_PORT, KERNEL_PORT,
              text.get("state", ""), text.get("ts", ""), text.get("note", "")))
    try:
        with open(REGISTRY, "a", encoding="utf-8") as fh:
            fh.write(row + "\n")
        return True
    except Exception:  # noqa: BLE001
        return False


def registry_has_offset_65():
    try:
        txt = REGISTRY.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    return REGISTRY_MARK in txt


def self_tree_pids():
    """PIDs this harness started / observed as its own instance tree (never by name)."""
    pids = set(STATE.get("pids", {}).get("related_pids") or [])
    for key in ("launcher_pid", "launcher_driver", "bridge_pid", "bridge_guard_pid",
                "bridge_guard_launcher", "kernel_pid"):
        val = STATE.get("pids", {}).get(key)
        if isinstance(val, int):
            pids.add(val)
    return {x for x in pids if isinstance(x, int) and x > 0}


def ownership_sources():
    rt = read_json(RUNTIME_PORTS, {}) or {}
    ports = {}
    for key in ("vite", "cdp", "api", "bridge", "kernel"):
        val = (rt.get("ports") or {}).get(key) if isinstance(rt.get("ports"), dict) else None
        ports[key] = val
    actual = {str(p): listeners(p) for p in DEV_PORTS}
    self_pids = self_tree_pids()
    subset = {}
    for p in DEV_PORTS:
        own = set(actual.get(str(p)) or [])
        subset[str(p)] = bool(own) and own <= self_pids
    return {
        "registry_line_present": registry_has_offset_65(),
        "runtime_ports": {"file": str(RUNTIME_PORTS), "ports": ports,
                          "vite_ok": ports.get("vite") == VITE_PORT,
                          "cdp_ok": ports.get("cdp") == CDP_PORT,
                          "api_ok": ports.get("api") == DEV_PORTS[2],
                          "bridge_ok": ports.get("bridge") == BRIDGE_PORT,
                          "kernel_ok": ports.get("kernel") == KERNEL_PORT},
        "actual_owners": actual,
        "self_pids": sorted(self_pids),
        "instance_owned": all((actual.get(str(p)) or []) for p in DEV_PORTS),
        "instance_owned_by_self_tree": subset,
        "instance_owner_subset_ok": all(subset.values()),
        "kernel_owner": listeners(KERNEL_PORT),
    }


def ownership_gate():
    src = ownership_sources()
    rt = src["runtime_ports"]
    ok = (src["registry_line_present"] and rt["vite_ok"] and rt["cdp_ok"] and rt["api_ok"]
          and rt["bridge_ok"] and rt["kernel_ok"] and src["instance_owned"]
          and src["instance_owner_subset_ok"])
    src["ok"] = bool(ok)
    src["why"] = ("ok" if ok else
                  "registry/runtime_ports/instance-owner-subset mismatch")
    write_json(GATE / "ownership.json", src)
    return src


# ------------------------------------------------------------------ preflight
def preflight(require_ownership=False):
    inst_open = {str(p): port_open(p) for p in DEV_PORTS}
    api_plus1_open = port_open(API_PLUS1)
    record = all_listeners(RECORD_ONLY)
    br = bridge_health()
    kh = kernel_health()
    ks = kernel_session_status()
    st_agent, body_agent = http_json("GET", "http://127.0.0.1:%d/api/session/status" % BRIDGE_PORT, timeout=6)
    counters = br.get("bridgeCounters") or {}
    pump_keys = [k for k in counters if k.startswith("terminalPump")]
    rt = read_json(RUNTIME_PORTS, {})
    pre = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "arm": ARM, "offset": OFFSET,
        "instance": {"tag": INSTANCE_TAG, "ports": list(DEV_PORTS), "ports_open": inst_open,
                     "runtime_ports_file": "test_reports/runtime_ports_%s.json" % INSTANCE_TAG,
                     "runtime_ports": rt},
        "record_only": {"ports": list(RECORD_ONLY), "owners": record,
                         "expected_owners": {str(k): v for k, v in SHARED_EXPECTED.items()},
                         "expected_match": {str(k): (record.get(str(k)) == v)
                                            for k, v in SHARED_EXPECTED.items()},
                         "note": "read-only attach; never started/stopped/restarted"},
        "api_plus1": {"port": API_PLUS1, "open": api_plus1_open,
                      "bindable": (True if api_plus1_open else None),
                      "note": "dev stack binds api+1; must be free before boot"},
        "bridge": br,
        "bridge_counters_readable": {
            "terminal_pump_keys": pump_keys,
            "terminalCanonicalEmitted": counters.get("terminalCanonicalEmitted"),
            "terminalNativeFrames": counters.get("terminalNativeFrames"),
            "terminalHistoricalSuppressed": counters.get("terminalHistoricalSuppressed"),
            "terminalProjectionUnavailable": counters.get("terminalProjectionUnavailable"),
            "ok": bool(pump_keys) and isinstance(counters.get("terminalCanonicalEmitted"), (int, float)),
        },
        "kernel": kh, "kernel_session_status": ks,
        "agent_api": {"status": st_agent, "body_head": str(body_agent)[:300]},
        "avail_mb": avail_mb(), "avail_target_mb": AVAIL_TARGET_MB,
        "avail_hard_mb": AVAIL_HARD_MB, "self_rss_mb": self_rss_mb(),
        "paths": {"user_data": str(USER_DATA), "kernel_data": str(KERNEL_DATA),
                  "cherry_db": str(CHERRY_DB), "dev_log": str(DEV_LOG),
                  "instance_user_data_link": str(
                      ROOT / "test_reports" / "instances" / INSTANCE_TAG / "userData")},
        "disk": {"path": str(ROOT), "free_mb": disk_free_mb(ROOT),
                 "gate_mb": DISK_GATE_MB, "ok": disk_free_mb(ROOT) >= DISK_GATE_MB},
        "ports_guard": {
            "vite": {"port": VITE_PORT, "owners": listeners(VITE_PORT)},
            "cdp": {"port": CDP_PORT, "owners": listeners(CDP_PORT)},
            "api": {"port": API_PORT, "owners": listeners(API_PORT)},
            "api_plus1": {"port": API_PLUS1, "owners": listeners(API_PLUS1)},
            "bridge": {"port": BRIDGE_PORT, "owners": listeners(BRIDGE_PORT)},
            "kernel": {"port": KERNEL_PORT, "owners": listeners(KERNEL_PORT)},
        },
        "external_record": {"ports": list(EXTERNAL_RECORD),
                            "owners": all_listeners(EXTERNAL_RECORD),
                            "note": "read-only attach; 23407 foreign is NEVER killed"},
        "kernel_isolation": {"truth_db": str(TRUTH_DB), "settings": str(KERNEL_DATA / "settings.json"),
                             "log_dir": str(KERNEL_DATA / "logs")},
    }
    # bind probe (only for ports that are not listening): catches third-party Bound holds
    pre["instance"]["ports_bindable"] = {
        str(p): (True if pre["instance"]["ports_open"][str(p)] else port_bindable(p))
        for p in DEV_PORTS}
    busy = [p for p in DEV_PORTS if pre["instance"]["ports_open"][str(p)]]
    unbindable = [p for p, ok in pre["instance"]["ports_bindable"].items() if not ok]
    pre["api_plus1"]["bindable"] = (True if api_plus1_open else port_bindable(API_PLUS1))
    pre["verdict"] = "PASS"
    if busy and not STATE.get("dev_running"):
        pre["verdict"] = "BLOCKED(instance_port_busy:%s)" % busy
    elif api_plus1_open and not STATE.get("dev_running"):
        pre["verdict"] = "BLOCKED(instance_api_plus1_busy:%s)" % API_PLUS1
    elif unbindable:
        pre["verdict"] = "BLOCKED(instance_port_not_bindable:%s)" % unbindable
    elif not pre["api_plus1"]["bindable"] and not STATE.get("dev_running"):
        pre["verdict"] = "BLOCKED(instance_api_plus1_not_bindable:%s)" % API_PLUS1
    elif pre["avail_mb"] < AVAIL_HARD_MB:
        pre["verdict"] = "BLOCKED(resource_avail_low:%s)" % pre["avail_mb"]
    elif pre["self_rss_mb"] > SELF_RSS_LIMIT_MB:
        pre["verdict"] = "BLOCKED(resource_self_rss_high:%s)" % pre["self_rss_mb"]
    elif pre["disk"]["free_mb"] < DISK_GATE_MB:
        pre["verdict"] = "BLOCKED(disk_low:%s<%s)" % (
            pre["disk"]["free_mb"], DISK_GATE_MB)
    elif br.get("status") != 200:
        pre["verdict"] = "BLOCKED(infra_absent:dedicated_bridge_not_healthy:%s)" % br.get("status")
    elif not pre["bridge_counters_readable"]["ok"]:
        pre["verdict"] = "BLOCKED(infra_absent:bridge_terminal_counters_unreadable)"
    elif kh.get("status") != 200 or ks.get("status") != 200:
        pre["verdict"] = "BLOCKED(infra_absent:isolated_kernel_not_ready:%s/%s)" % (
            kh.get("status"), ks.get("status"))
    elif ((br.get("kernel_backend") or {}).get("backend") != "prokaryon" or
          str((br.get("kernel_backend") or {}).get("base_url")).rstrip("/") != "http://127.0.0.1:%d" % KERNEL_PORT):
        pre["verdict"] = "BLOCKED(infra_mismatch:dedicated_bridge_wrong_kernel:%s)" % json.dumps(
            br.get("kernel_backend"), ensure_ascii=False)[:200]
    elif ((br.get("kernel_backend") or {}).get("default_model") != "deepseek:deepseek-flash"):
        pre["verdict"] = "BLOCKED(infra_mismatch:model_not_deepseek_flash:%s)" % (
            (br.get("kernel_backend") or {}).get("default_model"))
    elif st_agent != 200:
        pre["verdict"] = "BLOCKED(infra_absent:agent_api_not_ready:bridge=%s)" % st_agent
    if pre["verdict"] == "PASS" and require_ownership:
        own = ownership_gate()
        pre["ownership"] = own
        if not own.get("ok"):
            pre["verdict"] = "BLOCKED(ownership_three_source_mismatch)"
        elif not own.get("instance_owner_subset_ok"):
            pre["verdict"] = "BLOCKED(instance_owner_not_in_self_tree)"
    pre["avail_target_ok"] = pre["avail_mb"] >= AVAIL_TARGET_MB
    pre["record_baseline_owners"] = dict(record)
    STATE["baseline_record_only"] = dict(record)
    STATE["preflight"] = pre
    save_state()
    write_json(PREFLIGHT_PATH, pre)
    write_json(GATE / "preflight.json", pre)
    if pre["verdict"] != "PASS":
        raise Blocked(pre["verdict"])
    return pre


# ------------------------------------------------------------------ stack lifecycle
def start_kernel():
    if port_open(KERNEL_PORT):
        health = kernel_health()
        if health.get("status") == 200 and read_json(KERNEL_LAUNCH, {}).get("value") == "READY":
            log("kernel_already_ready", health=health.get("status"))
            return read_json(KERNEL_LAUNCH, {})
        raise Blocked("kernel_port_busy_foreign")
    before = KERNEL_LAUNCH.stat().st_mtime if KERNEL_LAUNCH.exists() else 0
    env = dict(os.environ)
    env.update({"R17_OFFSET": str(OFFSET), "R17_KERNEL_PORT": str(KERNEL_PORT),
                "R17_CDP_PORT": str(CDP_PORT), "R17_KERNEL_DATA": str(KERNEL_DATA),
                "R17_INSTANCE_TAG": INSTANCE_TAG})
    p = subprocess.run([sys.executable, str(KERNEL_LAUNCHER), "--arm", str(ARM or "clean")],
                       cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=150, creationflags=NO_WINDOW, env=env)
    payload = read_json(KERNEL_LAUNCH, {}) or {}
    if p.returncode != 0 or payload.get("value") != "READY":
        raise Blocked("kernel_start_failed:rc=%s:%s" % (p.returncode, (p.stderr or "")[-300:]))
    STATE["pids"]["kernel_pid"] = (payload.get("kernel") or {}).get("pid")
    save_state()
    log("kernel_ready", pid=STATE["pids"]["kernel_pid"], healthz=payload.get("healthz"),
        session_status=payload.get("session_status"))
    return payload


def start_bridge():
    health = bridge_health()
    if health.get("status") == 200 and (health.get("pid") or read_json(BRIDGE_GUARD, {}).get("pid")):
        kb = health.get("kernel_backend") or {}
        if kb.get("backend") == "prokaryon" and str(kb.get("base_url")).rstrip("/") == "http://127.0.0.1:%d" % KERNEL_PORT:
            log("bridge_already_ready", pid=health.get("pid"))
            STATE["pids"]["bridge_pid"] = health.get("pid")
            save_state()
            return health
    if port_open(BRIDGE_PORT):
        raise Blocked("bridge_port_busy_foreign")
    if BRIDGE_GUARD.exists():
        # D-T5 safety: port is free here, so any guard pidfile is stale. Archive it so a
        # later `--stop` can never taskkill a reused PID.
        try:
            stale = read_json(BRIDGE_GUARD, {}) or {}
            BRIDGE_GUARD.replace(BRIDGE_GUARD.with_suffix(".stale.json"))
            log("bridge_guard_stale_archived", pid=stale.get("pid"))
        except OSError:
            pass
    HERE.mkdir(parents=True, exist_ok=True)
    for _p in (BRIDGE_LOG_DIR, BRIDGE_STDOUT.parent, BRIDGE_STDERR.parent,
               BRIDGE_EVENTS.parent, BRIDGE_GUARD.parent, BRIDGE_SIDECAR.parent):
        _p.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-m", BRIDGE_MODULE, "--port", str(BRIDGE_PORT),
           "--guard-path", str(BRIDGE_GUARD), "--sidecar", str(BRIDGE_SIDECAR),
           "--log-dir", str(BRIDGE_LOG_DIR), "--stderr", str(BRIDGE_STDERR),
           "--events", str(BRIDGE_EVENTS),
           "--env", "EUREKA_KERNEL_BASE_URL=http://127.0.0.1:%d" % KERNEL_PORT,
           "--env", "EUREKA_KERNEL_PORT=%d" % KERNEL_PORT,
           "--env", "EUREKA_KERNEL_BACKEND=prokaryon",
           "--env", "EUREKA_KERNEL_DEFAULT_MODEL=deepseek:deepseek-flash",
           "--env", "EUREKA_BRIDGE_SIDECAR_PATH=%s" % BRIDGE_SIDECAR,
           "--env", "EUREKA_BRIDGE_LOG_DIR=%s" % BRIDGE_LOG_DIR]
    env = dict(os.environ)
    env["PYTHONPATH"] = str(MODULES) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    env.update({"R17_OFFSET": str(OFFSET), "R17_INSTANCE_TAG": INSTANCE_TAG,
                "R17_BRIDGE_PORT": str(BRIDGE_PORT), "R17_KERNEL_PORT": str(KERNEL_PORT),
                "EUREKA_SPECTRUM_OFFSET": str(OFFSET),
                "EUREKA_CDP_PORT": str(CDP_PORT)})
    logf = open(BRIDGE_STDOUT, "ab", buffering=0)
    p = subprocess.Popen(cmd, cwd=str(MODULES), env=env, stdout=logf, stderr=subprocess.STDOUT,
                         creationflags=DETACHED | NO_WINDOW)
    STATE["pids"]["bridge_guard_launcher"] = p.pid
    deadline = time.monotonic() + 90
    got = None
    while time.monotonic() < deadline:
        got = bridge_health()
        kb = got.get("kernel_backend") or {}
        if (got.get("status") == 200 and kb.get("backend") == "prokaryon"
                and str(kb.get("base_url")).rstrip("/") == "http://127.0.0.1:%d" % KERNEL_PORT):
            break
        time.sleep(1.0)
    if not got or got.get("status") != 200:
        raise Blocked("bridge_start_failed:%s" % json.dumps(got)[:300])
    guard = read_json(BRIDGE_GUARD, {}) or {}
    sidecar = read_json(BRIDGE_SIDECAR, {}) or {}
    STATE["pids"]["bridge_guard_pid"] = guard.get("pid")
    STATE["pids"]["bridge_pid"] = got.get("pid") or sidecar.get("pid")
    save_state()
    log("bridge_ready", pid=STATE["pids"]["bridge_pid"], guard=STATE["pids"]["bridge_guard_pid"],
        kernel=(got.get("kernel_backend") or {}).get("base_url"))
    return got


def _launch_candidates():
    """Per-offset launch json first; legacy name is a compatibility fallback only."""
    out = [LAUNCH_JSON]
    if LEGACY_LAUNCH_JSON != LAUNCH_JSON:
        out.append(LEGACY_LAUNCH_JSON)
    return out


def _launch_payload_ok(payload):
    if not isinstance(payload, dict):
        return False
    if payload.get("value") not in ("READY", "NOT_READY", "BLOCKED", "START_TIMEOUT"):
        return False
    off = payload.get("offset")
    if off is not None:
        try:
            if int(off) != OFFSET:
                return False
        except (TypeError, ValueError):
            return False
    tag = payload.get("instance_tag") or payload.get("tag")
    if tag and str(tag) != INSTANCE_TAG:
        return False
    return True


def _pick_launch_payload():
    for path in _launch_candidates():
        payload = read_json(path)
        if _launch_payload_ok(payload):
            return path, payload
    return None, None


def dev_ready():
    if not all(port_open(p) for p in DEV_PORTS):
        return None
    _, payload = _pick_launch_payload()
    if not payload or payload.get("value") != "READY":
        return None
    return payload


def start_dev(deadline_s=None):
    got = dev_ready()
    if got:
        log("dev_already_ready", launcher_pid=got.get("launcher_pid"))
        STATE["dev_running"] = True
        STATE["launch"] = got
        STATE["pids"]["launcher_pid"] = got.get("launcher_pid")
        STATE["pids"]["related_pids"] = got.get("related_pids")
        save_state()
        return got
    rotation = rotate_dev_log()
    if rotation.get("rotated"):
        log("dev_log_rotated", archived_to=rotation.get("archived_to"),
            size_mb=rotation.get("size_mb"))
    STATE["dev_log_rotation"] = rotation
    log("dev_prelaunch", disk_free_mb=disk_free_mb(ROOT), disk_gate_mb=DISK_GATE_MB,
        user_data=str(USER_DATA), kernel_data=str(KERNEL_DATA),
        instance_tag=INSTANCE_TAG, ports=list(DEV_PORTS),
        bridge_port=BRIDGE_PORT, kernel_port=KERNEL_PORT)
    before = {str(p): (p.stat().st_mtime if p.exists() else 0)
              for p in _launch_candidates()}
    DEV_LOG.parent.mkdir(parents=True, exist_ok=True)
    logf = open(DEV_LOG, "ab", buffering=0)
    env = dict(os.environ)
    env.update({"R17_OFFSET": str(OFFSET), "R17_INSTANCE_TAG": INSTANCE_TAG,
                "R17_USER_DATA_DIR": str(USER_DATA), "R17_KERNEL_DATA": str(KERNEL_DATA),
                "R17_VITE_PORT": str(VITE_PORT), "R17_CDP_PORT": str(CDP_PORT),
                "R17_API_PORT": str(API_PORT), "R17_API_PLUS1": str(API_PLUS1),
                "R17_BRIDGE_PORT": str(BRIDGE_PORT), "R17_KERNEL_PORT": str(KERNEL_PORT),
                "R17_LAUNCH_JSON": str(LAUNCH_JSON), "R17_GATE_DIR": str(GATE),
                "R17_DISK_GATE_MB": str(DISK_GATE_MB)})
    p = subprocess.Popen([sys.executable, str(LAUNCHER), "--arm", str(ARM or "clean")],
                         cwd=str(ROOT), stdout=logf, stderr=subprocess.STDOUT,
                         creationflags=DETACHED | NO_WINDOW, env=env)
    logf.close()
    STATE["pids"]["launcher_driver"] = p.pid
    wait_s = 280 if deadline_s is None else max(30, min(280, int(deadline_s)))
    deadline = time.monotonic() + wait_s
    payload = None
    while time.monotonic() < deadline:
        try:
            for cand_path in _launch_candidates():
                key = str(cand_path)
                if not cand_path.exists() or cand_path.stat().st_mtime <= before.get(key, 0):
                    continue
                cand = read_json(cand_path)
                if _launch_payload_ok(cand):
                    payload = cand
                    break
            if payload:
                break
        except OSError:
            pass
        time.sleep(2)
    if not payload:
        # capture the live tree BEFORE giving up so cleanup can kill exactly our children
        try:
            kids = [c.pid for c in psutil.Process(p.pid).children(recursive=True)]
        except Exception:  # noqa: BLE001
            kids = []
        STATE["pids"]["related_pids"] = sorted(set(kids) | {p.pid})
        save_state()
        raise Blocked("dev_launch_timeout:no_launch_json:wait_s=%s" % wait_s)
    if payload.get("value") == "BLOCKED":
        raise Blocked("dev_launcher_blocked:%s" % payload.get("reason"))
    if payload.get("value") != "READY":
        raise Blocked("dev_not_ready:%s" % payload.get("value"))
    try:
        children = [c.pid for c in psutil.Process(p.pid).children(recursive=True)]
    except Exception:  # noqa: BLE001
        children = []
    related = set(payload.get("related_pids") or []) | set(children) | {p.pid}
    STATE["pids"]["launcher_pid"] = payload.get("launcher_pid")
    STATE["pids"]["related_pids"] = sorted(x for x in related if isinstance(x, int))
    STATE["dev_running"] = True
    STATE["launch"] = payload
    save_state()
    write_json(GATE / "launch.json", payload)
    log("dev_ready", launcher_pid=payload.get("launcher_pid"),
        ports=payload.get("post_ports"), avail=avail_mb(),
        disk_free_mb=disk_free_mb(ROOT), user_data=str(USER_DATA))
    return payload


READINESS_JS = r"""(()=>{const root=document.querySelector('#root');return {
 root_present: !!root, root_children: root ? root.children.length : 0,
 api_present: !!(window.api), hash: location.hash,
 textareas: document.querySelectorAll('textarea').length,
 madoka_switch: !!document.querySelector('[data-madoka-switch]'),
 madoka_state: (document.querySelector('[data-madoka-switch]')||{getAttribute:()=>null}).getAttribute('data-madoka-state'),
 madoka_phase: (document.querySelector('[data-madoka-switch]')||{getAttribute:()=>null}).getAttribute('data-madoka-phase'),
 body_len: (document.body && document.body.innerText) ? document.body.innerText.length : 0
};})()"""

CLICK_MADOKA = r"""(()=>{const s=document.querySelector('[data-madoka-switch]');if(!s)return {ok:false,why:'no_switch'};const b=s.querySelector('[role="switch"]')||s;b.click();return {ok:true,tag:b.tagName};})()"""


async def _cdp_check():
    os.environ.setdefault("R9_CDP_PORT", str(CDP_PORT))
    os.environ.setdefault("R9_VITE_PORT", str(VITE_PORT))
    probes = str(ROOT / "test_reports" / "f27" / "r9" / "probes")
    if probes not in sys.path:
        sys.path.insert(0, probes)
    import cdp_common as C  # noqa: PLC0415

    page = C.find_page(8)
    async with C.Cdp(page) as cdp:
        js = {}
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            js = await cdp.eval(READINESS_JS, timeout=8) or {}
            if js.get("root_children", 0) > 0 and js.get("body_len", 0) > 100 and js.get("api_present"):
                break
            await asyncio.sleep(1.0)
        await cdp.eval("(location.hash='#/agents', true)", timeout=8)
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            js = await cdp.eval(READINESS_JS, timeout=8) or {}
            if js.get("textareas", 0) > 0 and js.get("madoka_switch"):
                break
            await asyncio.sleep(1.0)
        madoka = {"before": js.get("madoka_state"), "phase": js.get("madoka_phase"),
                  "clicked": False}
        if js.get("madoka_switch") and js.get("madoka_state") != "eureka":
            await cdp.eval(CLICK_MADOKA, timeout=8)
            madoka["clicked"] = True
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline:
                await asyncio.sleep(0.5)
                cur = await cdp.eval(READINESS_JS, timeout=8) or {}
                if cur.get("madoka_state") == "eureka" and cur.get("madoka_phase") == "idle":
                    js = cur
                    break
                js = cur
            madoka["after"] = js.get("madoka_state")
        return page, js, madoka


def readiness_gate():
    out = {"cdp": None, "error": None}
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d/json/version" % CDP_PORT, timeout=5) as resp:
            out["cdp_http"] = int(resp.status)
            out["version"] = json.loads(resp.read().decode("utf-8", "replace"))
    except Exception as exc:  # noqa: BLE001
        out["error"] = "cdp_http:%s" % str(exc)[:160]
        out["ok"] = False
        return out
    try:
        page, js, madoka = asyncio.run(_cdp_check())
        out["page"] = {"url": page.get("url"), "type": page.get("type")}
        out["js"] = js
        out["madoka"] = madoka
    except Exception as exc:  # noqa: BLE001
        out["error"] = "cdp_page:%s" % str(exc)[:200]
        out["ok"] = False
        return out
    br = bridge_health()
    kb = br.get("kernel_backend") or {}
    ks = kernel_session_status()
    out["bridge"] = {"status": br.get("status"), "pid": br.get("pid"),
                     "default_model": kb.get("default_model"), "backend": kb.get("backend"),
                     "base_url": kb.get("base_url")}
    st_b, _ = http_json("GET", "http://127.0.0.1:%d/api/session/status" % BRIDGE_PORT, timeout=6)
    js = out["js"] or {}
    out["checks"] = {
        "cdp_ok": out["cdp_http"] == 200,
        "store_ready": bool(js.get("root_children", 0) > 0 and js.get("api_present")),
        "route_agents": js.get("hash") in ("#/agents", "#/agents/"),
        "input_ok": int(js.get("textareas") or 0) > 0,
        "madoka_eureka": js.get("madoka_state") == "eureka",
        "model_pinned": kb.get("default_model") == "deepseek:deepseek-flash",
        "agent_api": st_b == 200,
        "kernel_session_status": ks.get("status") == 200,
    }
    out["ok"] = all(out["checks"].values())
    return out


# ------------------------------------------------------------------ F40 / probe
def run_f40(script, script_args, sub, extra_env=None, ev_root=None):
    ev = (ev_root or EVIDENCE_ROOT) / sub
    ev.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, str(ADAPTER), "--script", str(script)]
    for k, v in script_args:
        cmd += ["--script-arg", str(k), "--script-arg", str(v)]
    cmd += ["--case-timeout-s", str(CASE_WALL_S), "--whole-timeout-s", str(WHOLE_WALL_S),
            "--step-timeout-s", str(STEP_WALL_S), "--stall-s", str(STALL_WALL_S),
            "--avail-floor-mb", str(AVAIL_HARD_MB), "--evidence-dir", str(ev)]
    env = dict(os.environ)
    env["R13_OUT"] = str(OUT_ROOT)
    env["R13_FRAME_LOG"] = str(DEV_LOG)
    env["R9_CDP_PORT"] = str(CDP_PORT)
    env["R9_VITE_PORT"] = str(VITE_PORT)
    env["R155F_ARM"] = str(ARM)
    env["R155F_AGENTS_DB"] = str(CHERRY_DB)
    if extra_env:
        env.update(extra_env)
    t0 = time.time()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=OUTER_WALL_S, creationflags=NO_WINDOW, env=env)
        rc = p.returncode
    except subprocess.TimeoutExpired:
        rc = "TIMEOUT"
    row = {"sub": sub, "rc": rc, "wall_s": round(time.time() - t0, 1),
           "evidence": str(ev), "script": Path(script).name}
    s = read_json(ev / "summary.json", {}) or {}
    c = (s.get("cases") or [{}])[0] if isinstance(s, dict) else {}
    row.update(f40_status=c.get("status"), f40_exit=c.get("exit_code"),
               f40_reason=c.get("reason"), f40_avail=(s.get("preflight") or {}).get("avail_mb"))
    return row


def probe_env():
    return {"F34_KERNEL_BACKEND": "prokaryon",
            "F34_KERNEL_BASE": "http://127.0.0.1:%d" % KERNEL_PORT,
            "F34_KERNEL_DB": str(TRUTH_DB),
            "R9_CDP_PORT": str(CDP_PORT), "R9_VITE_PORT": str(VITE_PORT)}


def probe_args(sub, samples=1, extra_args=None, observer="off", paint_ind=False,
               instr=False, synthetic_postmo=0, root_mode="new", root_session_id="",
               cluster_fullscreen="off", anchor_budget_s=8.0):
    args = []
    d = read_json(R11_DEFAULTS, {}) or {}
    for k, v in d.items():
        args.append((k, v))
    args += [("--tier", "single"), ("--samples", str(samples)), ("--out-subdir", sub),
             ("--tag", "r155f_%s" % (ARM or "na")), ("--frame-log", str(DEV_LOG)),
             ("--case-deadline-s", "100"),
             # marks are mandatory: without this D_commit/D_DOM are null for both arms.
             ("--instrument", "on"),
             # R17 switches (default OFF = product baseline).
             ("--observer", "on" if observer == "on" else "off"),
             ("--paint-ind", "on" if paint_ind else "off"),
             ("--instr", "on" if instr else "off"),
             ("--synthetic-postmo", str(int(synthetic_postmo or 0))),
             ("--truth-db", str(TRUTH_DB)),
             # R17 existing-root mode (arm-agnostic; default new keeps legacy).
             ("--root-mode", "existing" if root_mode == "existing" else "new"),
             ("--root-session-id", str(root_session_id or "")),
             ("--cluster-fullscreen", "on" if cluster_fullscreen == "on" else "off"),
             ("--anchor-budget-s", str(float(anchor_budget_s or 8.0)))]
    # R15.5g B（人类裁决）：产品默认 N++ = ON；本 harness 不再强注入 off。
    # 需要显式 OFF 对照时用 --probe-arg "--arm=__eureka_r13_nplus=off"（last-wins）。
    # R15.5c L5 D_DOM ablation: per-arm renderer switches appended AFTER the frozen
    # r11 defaults so argparse last-wins gives the arm its own switch value.
    for k, v in (extra_args or []):
        args.append((k, v))
    return args


def start_tracer(sub, interval_ms=100, sse=False):
    d = TRACE_DIR / sub
    d.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, str(TRACE), "--out-dir", str(d),
           "--duration-s", str(CASE_WALL_S + 15), "--interval-ms", str(interval_ms),
           "--kernel-base", "http://127.0.0.1:%d" % KERNEL_PORT,
           "--bridge", "http://127.0.0.1:%d" % BRIDGE_PORT]
    if sse:
        cmd.append("--sse")
    outf = open(d / "sidecar.out.log", "ab", buffering=0)
    ps = subprocess.Popen(cmd, cwd=str(ROOT), stdout=outf, stderr=subprocess.STDOUT,
                          creationflags=NO_WINDOW)
    return ps, d


def stop_tracer(ps, d):
    out = {"pid": getattr(ps, "pid", None), "dir": str(d)}
    try:
        ps.terminate()
        ps.wait(timeout=8)
        out["killed"] = "terminate"
    except Exception:  # noqa: BLE001
        try:
            subprocess.run(["taskkill", "/PID", str(ps.pid), "/T", "/F"], capture_output=True,
                           timeout=12, creationflags=NO_WINDOW)
            out["killed"] = "taskkill"
        except Exception as exc:  # noqa: BLE001
            out["killed"] = "error:%s" % str(exc)[:120]
    out["meta"] = read_json(d / "meta.json", {}) or {}
    return out


# ------------------------------------------------------------------ raw parsing
_FRAME_BLOCK_RE = re.compile(r"F20 terminal frame emitted \{(.*?)\}", re.S)
_FRAME_CHILD_RE = re.compile(r"childSessionId:\s*'([^']+)'")
_FRAME_ATMS_RE = re.compile(r"atMs:\s*(\d+)")
_DIAG_RE = re.compile(r"F20-MIRROR-DIAG (evt|seed|probe)")


def _tri(v):
    if v is True or v == "true":
        return "true"
    if v is False or v == "false":
        return "false"
    if v == "unknown":
        return "unknown"
    return str(v)


def parse_slice(raw, sid_kernel, sid_cherry, t_decide, t_frame_emit):
    text = raw.decode("utf-8", "replace") if isinstance(raw, (bytes, bytearray)) else str(raw)
    stages = []
    diag = []
    for line in text.splitlines():
        i = line.find("F02R9B ")
        if i >= 0:
            try:
                stages.append(json.loads(line[i + 7:].strip()))
            except Exception:  # noqa: BLE001
                pass
        if _DIAG_RE.search(line):
            diag.append(line.strip()[:600])
    diag_blocks = []
    for m in re.finditer(r"F20-MIRROR-DIAG (evt|seed|probe) \{(.*?)\}", text, re.S):
        block = m.group(2)
        if sid_kernel and sid_kernel in block:
            diag_blocks.append((m.group(1) + " {" + block + "}")[:900])
    frames = []
    for m in _FRAME_BLOCK_RE.finditer(text):
        block = m.group(1)
        c = _FRAME_CHILD_RE.search(block)
        a = _FRAME_ATMS_RE.search(block)
        frames.append({"child": c.group(1) if c else None,
                       "atMs": int(a.group(1)) if a else None})

    def relate(st):
        sid = st.get("sid")
        ch = st.get("childSessionId")
        kid = st.get("kernelSessionId")
        return bool((sid_kernel and (sid == sid_kernel or kid == sid_kernel))
                    or (sid_cherry and ch == sid_cherry)
                    or (sid_cherry and sid == sid_cherry))

    mine = [s for s in stages if relate(s)]
    polls = sorted([s for s in mine if s.get("stage") == "confirm_poll_end"], key=lambda x: x.get("t") or 0)
    probes = sorted([s for s in mine if s.get("stage") == "mirror_probe"], key=lambda x: x.get("t") or 0)
    evs = sorted([s for s in mine if s.get("stage") == "mirror_event"], key=lambda x: x.get("t") or 0)
    terminal_clear = [e for e in evs if e.get("status") == "terminal"
                      and e.get("source") in ("terminal", "idle_terminal")]
    if isinstance(t_decide, (int, float)):
        terminal_clear = [e for e in terminal_clear if (e.get("t") or 0) >= t_decide - 5000]
    first_poll = polls[0] if polls else None
    post_idle = None
    if first_poll and isinstance(t_frame_emit, (int, float)):
        post_idle = round(t_frame_emit - float(first_poll.get("t") or 0), 1)
    settlement_probe = None
    if probes:
        upto = [p for p in probes if not isinstance(t_frame_emit, (int, float)) or (p.get("t") or 0) <= t_frame_emit + 100]
        settlement_probe = (upto or probes)[-1]
    return {
        "stages_n": len(stages), "mine_n": len(mine), "diag_n": len(diag),
        "frames": frames, "polls": [{"t": p.get("t"), "d": p.get("d"),
                                     "result": _tri(p.get("result")),
                                     "sid": p.get("sid")} for p in polls],
        "poll_results": [_tri(p.get("result")) for p in polls],
        "post_idle": post_idle,
        "first_poll_t": first_poll.get("t") if first_poll else None,
        "branch": (settlement_probe or {}).get("branch"),
        "age_ms": (settlement_probe or {}).get("ageMs"),
        "mirror_probes_n": len(probes),
        "terminal_clear": [{"t": e.get("t"), "source": e.get("source"), "seq": e.get("seq"),
                            "busy": e.get("busy")} for e in terminal_clear],
        "mirror_events": [{"t": e.get("t"), "status": e.get("status"), "busy": e.get("busy"),
                           "source": e.get("source"), "seeding": e.get("seeding")}
                          for e in evs[-40:]],
        "diag": diag[-80:],
        "diag_blocks": diag_blocks[-80:],
    }


def truth_probe(sid, needle=None, since_ms=None):
    import sqlite3
    out = {"sid": sid, "rows": [], "terminal": None, "types": [],
           "needle_found": None, "error": None}
    if not sid or not Path(TRUTH_DB).is_file():
        out["error"] = "db_missing_or_sid_missing"
        return out
    try:
        con = sqlite3.connect("file:%s?mode=ro" % str(TRUTH_DB).replace("\\", "/"), uri=True)
        try:
            rows = list(con.execute(
                "select seq,type,data,appended_at_ms from event where aggregate_id=? order by seq", (sid,)))
            out["types"] = [r[1] for r in rows]
            for seq, typ, data, ts in rows:
                try:
                    d = json.loads(data) if isinstance(data, str) else (data or {})
                except Exception:  # noqa: BLE001
                    d = {}
                if typ == "session.terminal" and out["terminal"] is None:
                    out["terminal"] = {"seq": seq, "t": ts, "reason": d.get("reason"),
                                       "terminal_seq": d.get("terminal_seq")}
                out["rows"].append({"seq": seq, "type": typ, "t": ts,
                                    "data_head": str(data)[:240]})
            if needle:
                like = "%" + needle + "%"
                q = "select count(*) from event where type='message.user' and data like ?"
                params = [like]
                if since_ms:
                    q += " and appended_at_ms >= ?"
                    params.append(int(since_ms))
                out["needle_found"] = list(con.execute(q, params))[0][0]
        finally:
            con.close()
    except Exception as exc:  # noqa: BLE001
        out["error"] = "%s:%s" % (type(exc).__name__, str(exc)[:160])
    return out


def kernel_clear_ms(trace_dir, sid, t_decide):
    p = Path(trace_dir) / "kernel_status.jsonl"
    if not p.is_file() or not isinstance(t_decide, (int, float)):
        return None
    try:
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None
    for ln in lines:
        try:
            d = json.loads(ln)
        except Exception:  # noqa: BLE001
            continue
        t = d.get("t")
        ids = d.get("ids")
        if not isinstance(t, (int, float)) or not isinstance(ids, list):
            continue
        if t < t_decide:
            continue
        if sid not in ids:
            return round(t - t_decide, 1)
    return None


# ------------------------------------------------------------------ case
METRIC_REQUIRED = ("D_total", "A_main", "B_render", "D_commit", "D_DOM")


def _metric_value(cell):
    """Accept either {value, null_reason} cells or bare numbers; never bool."""
    v = cell.get("value") if isinstance(cell, dict) else cell
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def metrics_complete(metrics):
    """All five campaign components present as numbers (never bool / None)."""
    return all(_metric_value((metrics or {}).get(k)) is not None for k in METRIC_REQUIRED)


def case_valid(c):
    """R15.5c validity: five metrics + 4 instrument checks (F02R9B stages may be off)."""
    inst = c.get("instrument") or {}
    obs = inst.get("observation") or {}
    m_ok = metrics_complete(c.get("metrics") or {})
    obs_ok = (obs.get("raw_bytes", 0) > 0) and (obs.get("stages_n", 0) > 0 or m_ok)
    return bool(c.get("sample_status") not in ("UNDECIDABLE", "TIMEOUT", "BLOCKED")
                and m_ok and obs_ok
                and (inst.get("dom") or {}).get("ok")
                and (inst.get("injection") or {}).get("ok")
                and (inst.get("process") or {}).get("ok"))


COUNTER_KEYS = (
    "readCoalesceLeaders", "readCoalesceCacheHits", "readCoalesceJoined",
    "readCoalesceFreshRequests", "readCoalesceFreshBypasses",
    "accepted", "rejected", "sseWriteFrames",
    "terminalNativeFrames", "terminalCanonicalEmitted", "terminalLegacyEdgeEmitted",
    "terminalProjectionUnavailable", "terminalDuplicateSuppressed", "terminalHistoricalSuppressed",
    "terminalPumpConnects", "terminalPumpReconnects", "terminalPumpGaveUp",
    "terminalPumpBackfills", "terminalPumpSubscribers",
)


def run_case(idx, trace=True, trace_sse=True, interval_ms=100,
             case_prefix="", extra_args=None, observer="off", paint_ind=False,
             instr=False, synthetic_postmo=0, variant=None, order_index=None,
             root_mode="new", root_session_id="", cluster_fullscreen="off", anchor_budget_s=8.0):
    sub = "%sc%02d" % (case_prefix or "", idx)
    before = bridge_health()
    lb0 = DEV_LOG.stat().st_size if DEV_LOG.exists() else 0
    tracer = start_tracer(sub, interval_ms=interval_ms, sse=trace_sse) if trace else None
    row = run_f40(PROBE, probe_args(sub, 1, extra_args, observer=observer,
                                    paint_ind=paint_ind, instr=instr,
                                    synthetic_postmo=synthetic_postmo,
                                    root_mode=root_mode, anchor_budget_s=anchor_budget_s,
                                    root_session_id=root_session_id,
                                    cluster_fullscreen=cluster_fullscreen),
                  sub, extra_env=probe_env())
    if tracer:
        row["trace"] = stop_tracer(*tracer)
    lb1 = DEV_LOG.stat().st_size if DEV_LOG.exists() else 0
    after = bridge_health()
    try:
        raw = DEV_LOG.read_bytes()[lb0:lb1]
    except Exception:  # noqa: BLE001
        raw = b""
    if len(raw) > 64 * 1024 * 1024:
        raw = raw[-64 * 1024 * 1024:]
    RAW_ROOT.mkdir(parents=True, exist_ok=True)
    (RAW_ROOT / (sub + ".frame_delta.log")).write_bytes(raw)

    tl = read_json(OUT_ROOT / sub / "timeline.json", {}) or {}
    samples = tl.get("samples") or []
    s = samples[0] if samples else {}
    sid_k = s.get("child_kernel")
    sid_c = s.get("child_cherry")
    inputs = ((s.get("r13_metrics") or {}).get("inputs") or {})
    metrics = ((s.get("r13_metrics") or {}).get("metrics") or {})
    parsed = parse_slice(raw, sid_k, sid_c, inputs.get("t_decide"), inputs.get("t_frame_emit"))
    tr = truth_probe(sid_k, needle=s.get("nonce"), since_ms=(now_ms() - 300000))

    b = (before.get("bridgeCounters") or {})
    a = (after.get("bridgeCounters") or {})
    delta = {}
    for k in COUNTER_KEYS:
        if isinstance(a.get(k), (int, float)) and isinstance(b.get(k), (int, float)):
            delta[k] = a[k] - b[k]

    owners = {str(p): listeners(p) for p in DEV_PORTS}
    self_pids = set(STATE.get("pids", {}).get("related_pids") or [])
    for v in owners.values():
        self_pids.update(v or [])
    process_ok = all((owners.get(str(p)) or []) and set(owners[str(p)]) <= self_pids for p in DEV_PORTS)
    dom_hits = s.get("dom_hits")
    injection_ok = tr.get("needle_found") is not None and tr.get("needle_found") > 0
    metrics_ok = metrics_complete(metrics)
    # A_clean runs with EUREKA_F02R9B_INSTRUMENT=0 (CONTRACT §2) => the F02R9B mirror stage
    # lines do NOT exist; post_idle/branch are legitimately unavailable. Observation validity
    # must therefore rest on the raw slice + the seven-metric faces, not on F02R9B stages.
    observation_ok = (len(raw) > 0 and (parsed["stages_n"] > 0 or metrics_ok))
    post_idle_null_reason = None
    if parsed["post_idle"] is None:
        post_idle_null_reason = ("f02r9b_instrument_off" if parsed["stages_n"] == 0
                                 else "no_confirm_poll_in_slice")
    instrument = {
        "injection": {"needle": s.get("nonce"), "needle_found": tr.get("needle_found"),
                      "ok": bool(injection_ok)},
        "dom": {"hits": dom_hits, "ok": bool(isinstance(dom_hits, int) and dom_hits > 0)},
        "process": {"instance_port_owners": owners, "self_pids": sorted(self_pids),
                    "ok": bool(process_ok)},
        "observation": {"stages_n": parsed["stages_n"], "diag_n": parsed["diag_n"],
                        "raw_bytes": len(raw), "metrics_complete": bool(metrics_ok),
                        "ok": bool(observation_ok)},
    }

    # ---- R17 C3: three co-collected metrics (D_DOM_MO / D_DOM_paint /
    # t_first_feedback_visible) + identity/counts + instrument self-check. Missing faces
    # stay null+null_reason (never a fabricated 0). A failed self-check => UNDECIDABLE.
    import c3_metrics_r17 as C3
    c3 = C3.compute_c3(s)
    truth_terminal_n = sum(1 for r in (tr.get("rows") or [])
                           if r.get("type") == "session.terminal")
    c3_selfcheck = C3.selfcheck(c3, instrument, delta, truth_terminal_n,
                                observer_mode=observer)
    c3_ok = c3_selfcheck.get("verdict") == "PASS"

    status = s.get("status")
    valid = (status not in ("UNDECIDABLE", "TIMEOUT", "BLOCKED") and metrics_ok
             and instrument["dom"]["ok"] and injection_ok and observation_ok
             and process_ok and c3_ok)
    case = {
        "case": sub, "idx": idx, "f40": row, "timeline": str(OUT_ROOT / sub / "timeline.json"),
        "raw": str(RAW_ROOT / (sub + ".frame_delta.log")),
        "observer_mode": observer, "variant": variant, "order_index": order_index,
        "root_mode": root_mode, "root_session_id": root_session_id,
        "cluster_fullscreen": cluster_fullscreen,
        "node_count_pre": ((s.get("layout") or {}).get("node_count_pre")
                           if isinstance(s.get("layout"), dict) else None),
        "label_count_pre": ((s.get("layout") or {}).get("label_count_pre")
                            if isinstance(s.get("layout"), dict) else None),
        "switches": {"observer": observer, "paint_ind": bool(paint_ind),
                     "instr": bool(instr), "synthetic_postmo_ms": int(synthetic_postmo or 0),
                     "root_mode": root_mode, "root_session_id": root_session_id,
                     "cluster_fullscreen": cluster_fullscreen},
        "sample_status": status, "sample_reason": s.get("reason"),
        "sid_kernel": sid_k, "sid_cherry": sid_c, "nonce": s.get("nonce"),
        "t_decide": inputs.get("t_decide"), "t_frame_emit": inputs.get("t_frame_emit"),
        "t_kernel": inputs.get("t_kernel"), "t_commit": inputs.get("t_commit"),
        "t_ui": inputs.get("t_ui"),
        "metrics": {k: ((metrics.get(k) or {}).get("value") if isinstance(metrics.get(k), dict) else None)
                    for k in ("A_main", "B_render", "D_commit", "D_DOM", "D_total", "D_abort")},
        "metrics_c3": {"D_DOM_MO": (c3.get("D_DOM_MO") or {}).get("value"),
                       "D_DOM_paint": (c3.get("D_DOM_paint") or {}).get("value"),
                       "t_paint_ind": (c3.get("t_paint_ind") or {}).get("value"),
                       "t_first_feedback_visible": (c3.get("t_first_feedback_visible") or {}).get("value")},
        "c3": c3,
        "c3_selfcheck": c3_selfcheck,
        "paint_ind": s.get("paint_ind"),
        "instr": s.get("instr"),
        "t_first_feedback_visible": c3.get("t_first_feedback_visible"),
        "metrics_complete": bool(metrics_ok),
        "post_idle_null_reason": post_idle_null_reason,
        "layout": s.get("layout"), "longtask": s.get("longtask"), "route": s.get("route"),
        "parsed": {k: parsed[k] for k in ("post_idle", "poll_results", "first_poll_t", "branch", "diag_blocks",
                                          "age_ms", "mirror_probes_n", "terminal_clear",
                                          "frames")},
        "bridge_delta": delta,
        "instrument": instrument,
        "valid": bool(valid),
        "kernel_clear_ms": kernel_clear_ms(TRACE_DIR / sub, sid_k, inputs.get("t_decide")),
    }
    cdir = CASES_DIR / sub
    cdir.mkdir(parents=True, exist_ok=True)
    write_json(cdir / "case.json", case)
    write_json(cdir / "instrument.json", instrument)
    write_json(cdir / "instr.json", {
        "case": sub, "observer_mode": observer, "variant": variant,
        "order_index": order_index,
        "instr": s.get("instr"),
        "paint_ind": s.get("paint_ind"),
        "selfcheck": ((s.get("instr") or {}).get("selfcheck")
                      if isinstance(s.get("instr"), dict) else None),
        "null_contract": "every field is either a value or null + null_reason (never 0/False)",
    })
    write_json(cdir / "truth.json", tr)
    if (OUT_ROOT / sub / "timeline.json").is_file():
        (cdir / "timeline.json").write_text(
            (OUT_ROOT / sub / "timeline.json").read_text(encoding="utf-8"), encoding="utf-8")
    with open(cdir / "frames.jsonl", "w", encoding="utf-8") as fh:
        for d in parsed["diag"]:
            fh.write(json.dumps({"kind": "diag_header", "line": d}, ensure_ascii=False) + "\n")
        for d in parsed.get("diag_blocks") or []:
            fh.write(json.dumps({"kind": "diag_block", "line": d}, ensure_ascii=False) + "\n")
        for f in parsed["frames"]:
            fh.write(json.dumps({"kind": "frame_emit", **f}, ensure_ascii=False) + "\n")
        for p in parsed["polls"]:
            fh.write(json.dumps({"kind": "confirm_poll", **p}, ensure_ascii=False) + "\n")
    STATE["cases"] = [c for c in STATE.get("cases", []) if c.get("case") != sub] + [case]
    save_state()
    log("case_done", case=sub, f40=row.get("f40_status"), status=status,
        valid=valid, post_idle=parsed["post_idle"], branch=parsed["branch"],
        age=parsed["age_ms"], polls=len(parsed["poll_results"]), wall=row.get("wall_s"),
        canonical=delta.get("terminalCanonicalEmitted"),
        pump_connects=delta.get("terminalPumpConnects"),
        pump_gave_up=delta.get("terminalPumpGaveUp"),
        hist_suppressed=delta.get("terminalHistoricalSuppressed"))
    return case


# ------------------------------------------------------------------ aggregate
def _attribution(c, v):
    """Attribute a >=100ms post_idle sample to a segment INSIDE
    [first_confirm_poll_end, t_frame_emit].

    Absolute anchors: kernel_clear_abs = t_decide + kernel_clear_ms (direct kernel
    /session/status bypass tracer), terminal_clear_abs = parsed.terminal_clear[0].t.
    Renderer long tasks are NOT in this window (t_frame_emit is main-process), so they
    are never used as the cause unless no other evidence exists.
    """
    kc = c.get("kernel_clear_ms")
    fp = c["parsed"].get("first_poll_t")
    fe = c.get("t_frame_emit")
    td = c.get("t_decide")
    delta = c.get("bridge_delta") or {}
    terminal = (c.get("parsed") or {}).get("terminal_clear") or []
    term_t = terminal[0].get("t") if terminal else None
    kernel_abs = (float(td) + float(kc)) if isinstance(kc, (int, float)) and isinstance(td, (int, float)) else None
    in_window = (isinstance(kernel_abs, (int, float)) and isinstance(fp, (int, float))
                 and isinstance(fe, (int, float)) and fp <= kernel_abs <= fe)
    if in_window:
        return "kernel_busy_clear", {
            "kernel_clear_ms": kc, "kernel_clear_abs": kernel_abs,
            "d_poll_to_kernel_clear": round(kernel_abs - fp, 1),
            "d_kernel_clear_to_frame": round(fe - kernel_abs, 1),
            "terminal_clear_after_frame_ms": (round(term_t - fe, 1) if isinstance(term_t, (int, float)) else None)}
    if isinstance(term_t, (int, float)) and isinstance(fp, (int, float)) and isinstance(fe, (int, float)) \
            and fp <= term_t <= fe:
        return "kernel_sse_delivery", {"terminal_clear_t": term_t,
                                       "d_poll_to_terminal": round(term_t - fp, 1),
                                       "d_terminal_to_frame": round(fe - term_t, 1)}
    if delta.get("readCoalesceFreshRequests", 0) >= 1:
        return "main_process_fresh_recheck", {
            "fresh_requests": delta.get("readCoalesceFreshRequests"),
            "fresh_bypasses": delta.get("readCoalesceFreshBypasses"),
            "canonical_delta": delta.get("terminalCanonicalEmitted"),
            "kernel_clear_ms": kc, "kernel_clear_outside_window": (kernel_abs if kernel_abs is not None else None),
            "terminal_clear_after_frame_ms": (round(term_t - fe, 1) if isinstance(term_t, (int, float)) else None)}
    if not terminal:
        return "bridge_pump_or_cursor", {
            "terminal_clear_n": 0, "canonical_delta": delta.get("terminalCanonicalEmitted"),
            "pump_connects": delta.get("terminalPumpConnects"),
            "pump_reconnects": delta.get("terminalPumpReconnects"),
            "pump_backfills": delta.get("terminalPumpBackfills"),
            "pump_gave_up": delta.get("terminalPumpGaveUp")}
    return "main_poll_interval", {"kernel_clear_ms": kc, "terminal_clear_n": len(terminal)}


def revalidate():
    """Recompute case validity with the R15.5c rule and persist it (records the old value).

    Needed because the first cases were judged with E14's rule that demanded F02R9B
    `confirm_poll_end` stages (post_idle), which A_clean intentionally disables.
    """
    results = []
    cases = []
    for cdir in sorted(CASES_DIR.glob("c*")):
        p = cdir / "case.json"
        if not p.is_file():
            continue
        c = read_json(p, {}) or {}
        old = c.get("valid")
        inst = c.get("instrument") or {}
        obs = inst.setdefault("observation", {})
        obs["metrics_complete"] = metrics_complete(c.get("metrics") or {})
        obs["ok"] = (obs.get("raw_bytes", 0) > 0
                     and (obs.get("stages_n", 0) > 0 or obs["metrics_complete"]))
        obs["validity_rule"] = ("raw_bytes>0 AND (stages_n>0 OR metrics_complete); "
                                "F02R9B stages may be absent in A_clean")
        c["instrument"] = inst
        c["valid_before_harness_fix"] = old
        c["valid"] = case_valid(c)
        if c.get("parsed", {}).get("post_idle") is None and not c.get("post_idle_null_reason"):
            c["post_idle_null_reason"] = ("f02r9b_instrument_off"
                                          if obs.get("stages_n", 0) == 0
                                          else "no_confirm_poll_in_slice")
        c["revalidated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        write_json(p, c)
        write_json(cdir / "instrument.json", inst)
        results.append({"case": c.get("case"), "valid_before": old, "valid_after": c["valid"],
                        "metrics_complete": obs["metrics_complete"]})
        cases.append(c)
    STATE["cases"] = cases
    save_state()
    out = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "arm": ARM, "cases": results,
           "valid": sum(1 for r in results if r["valid_after"]), "attempted": len(results)}
    write_json(ARM_ROOT / "revalidate.json", out)
    return out


def _ddom_of(c):
    m = (c.get("metrics") or {}).get("D_DOM")
    return m if isinstance(m, (int, float)) and not isinstance(m, bool) else None


def _c3_val(c, field):
    """Numeric value of a C3 metric cell (missing/null -> None; never coerced to 0)."""
    cell = (c.get("c3") or {}).get(field)
    if isinstance(cell, dict):
        v = cell.get("value")
        return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None
    return None


def _c3_summary(cases):
    import redfirst_r17 as RF
    out = {}
    for field in ("D_DOM_MO", "D_DOM_paint", "t_paint_ind",
                  "t_first_feedback_visible"):
        vals = [v for v in (_c3_val(c, field) for c in cases) if v is not None]
        out[field] = {"n": len(vals), "p50": RF.percentile(vals, 50),
                      "p95": RF.percentile(vals, 95),
                      "min": (min(vals) if vals else None),
                      "max": (max(vals) if vals else None)}
    ident = []
    for c in cases:
        i = (c.get("c3") or {}).get("identity") or {}
        if i.get("evaluable"):
            ident.append(i)
    out["identity"] = {"n": len(ident),
                       "ok": (all(i.get("ok") for i in ident) if ident else None),
                       "max_abs_err": (max(i.get("abs_err") or 0.0 for i in ident) if ident else None),
                       "tol_ms": 2.0}
    out["selfcheck_pass"] = sum(1 for c in cases
                                if (c.get("c3_selfcheck") or {}).get("verdict") == "PASS")
    out["surfaces"] = {}
    for c in cases:
        s = ((c.get("c3") or {}).get("t_first_feedback_visible") or {}).get("surface")
        out["surfaces"][str(s)] = out["surfaces"].get(str(s), 0) + 1
    return out


def _variant_of(c):
    return c.get("variant") or ("obs_" + str(c.get("observer_mode") or "unknown"))


def _variant_summaries(cases):
    """Per-variant stats. Observer ON/OFF MUST NOT be pooled into one p50 (H-O)."""
    import redfirst_r17 as RF
    groups = {}
    for c in cases:
        groups.setdefault(_variant_of(c), []).append(c)
    out = {}
    for name, cs in sorted(groups.items()):
        vs = [c for c in cs if case_valid(c)]
        dt = [(c.get("metrics") or {}).get("D_total") for c in vs]
        dt = [v for v in dt if isinstance(v, (int, float)) and not isinstance(v, bool)]
        mo = [v for v in (_c3_val(c, "D_DOM_MO") for c in vs) if v is not None]
        out[name] = {"attempted": len(cs), "valid": len(vs),
                     "observer_modes": sorted({str(c.get("observer_mode")) for c in cs}),
                     "D_total": {"n": len(dt), "p50": RF.percentile(dt, 50),
                                 "p95": RF.percentile(dt, 95),
                                 "min": min(dt) if dt else None,
                                 "max": max(dt) if dt else None},
                     "D_DOM_MO": {"n": len(mo), "p50": RF.percentile(mo, 50),
                                  "p95": RF.percentile(mo, 95)}}
    return out


def _primary_variant(cases):
    names = sorted({_variant_of(c) for c in cases if case_valid(c)})
    for n in names:
        if str(n).lower().endswith("off") or n.lower() in ("c0", "obs_off"):
            return n
    return names[0] if names else None


def aggregate(pair=None):
    """Aggregate one arm; emit the R17 analysis/ bundle in addition to the legacy view."""
    import redfirst_r17 as RF
    import r17_analysis as A
    cases = [c for c in (STATE.get("cases") or [])
             if str(c.get("case", "")).startswith("c")]
    valid = [c for c in cases if case_valid(c)]
    observers = sorted({str(c.get("observer_mode")) for c in cases})
    mixed_observers = len(observers) > 1
    primary = _primary_variant(cases)
    primary_valid = [c for c in valid if _variant_of(c) == primary] if primary else valid
    ddom_vals = [v for v in (_ddom_of(c) for c in primary_valid) if v is not None]
    arm_verdict = RF.judge_arm(ARM, ddom_vals)
    post_idle_vals = [(c.get("parsed") or {}).get("post_idle") for c in valid
                      if c["parsed"].get("post_idle") is not None]
    rows = []
    for c in cases:
        rows.append({
            "case": c["case"], "valid": case_valid(c),
            "observer_mode": c.get("observer_mode"), "variant": c.get("variant"),
            "order_index": c.get("order_index"),
            "sample_status": c.get("sample_status"), "sample_reason": c.get("sample_reason"),
            "D_DOM": _ddom_of(c), "D_commit": (c.get("metrics") or {}).get("D_commit"),
            "D_DOM_MO": _c3_val(c, "D_DOM_MO"),
            "D_DOM_paint": _c3_val(c, "D_DOM_paint"),
            "t_paint_ind": _c3_val(c, "t_paint_ind"),
            "t_first_feedback_visible": _c3_val(c, "t_first_feedback_visible"),
            "feedback_surface": (((c.get("c3") or {}).get("t_first_feedback_visible") or {})
                                 .get("surface")),
            "commit_seq": (((c.get("c3") or {}).get("counts") or {}).get("commit_seq") or {})
                          .get("value"),
            "root_commit_count": ((((c.get("instr") or {}).get("root_commit_count")) or {})
                                  .get("value")),
            "subtree_commit_count": ((((c.get("instr") or {}).get("subtree_commit_count")) or {})
                                     .get("value")),
            "c3_identity": (c.get("c3") or {}).get("identity"),
            "c3_selfcheck": c.get("c3_selfcheck"),
            "A_main": (c.get("metrics") or {}).get("A_main"),
            "B_render": (c.get("metrics") or {}).get("B_render"),
            "D_total": (c.get("metrics") or {}).get("D_total"),
            "post_idle": (c.get("parsed") or {}).get("post_idle"),
            "longtask_max": ((c.get("longtask") or {}).get("max_ms")),
            "longtask_n": ((c.get("longtask") or {}).get("n")),
            "instrument": c.get("instrument"),
            "f40": (c.get("f40") or {}).get("f40_status"),
            "case_json": str(CASES_DIR / c["case"] / "case.json"),
        })
    # ---- R17 analysis bundle (valid-only denominators; invalid never counted) ------
    analysis_dir = ARM_ROOT / "analysis"
    identity = A.identity_report(valid)
    strata = A.strata_report(cases)
    paint = A.paint_report(valid)
    instr = A.instr_report(cases)
    paired = (A.paired_report(cases, pair[0], pair[1]) if pair else A.paired_report(cases))
    observer_pair = A.paired_report(cases, "C0-OFF", "C0-ON",
                                    thresholds={"D_total_gain_ms": None,
                                                "D_DOM_MO_gain_ms": None})
    c2_pair = A.paired_report(cases, "C0", "C2",
                              thresholds={"D_total_gain_ms": A.C2_TOTAL_GAIN_MS,
                                          "D_DOM_MO_gain_ms": A.C2_DDOM_GAIN_MS})
    obs_gate = A.observer_gate(observer_pair.get("D_total_diff_p50"),
                               observer_pair.get("n_pairs"))
    write_json(analysis_dir / "identity.json", identity)
    write_json(analysis_dir / "strata.json", strata)
    write_json(analysis_dir / "paint.json", paint)
    write_json(analysis_dir / "instr_summary.json", instr)
    write_json(analysis_dir / "invalid_strata.json", strata)
    write_json(analysis_dir / "paired.json",
               {"auto": paired, "observer": {"pair": observer_pair, "gate": obs_gate},
                "c2": c2_pair})
    # ---- R17 run parameters (existing-root mode; arm-agnostic) ---------------------
    run_params = STATE.get("run_params") if isinstance(STATE.get("run_params"), dict) else {}
    if not run_params and cases:
        last = cases[-1]
        run_params = {"root_mode": last.get("root_mode", "new"),
                      "root_session_id": last.get("root_session_id", ""),
                      "cluster_fullscreen": last.get("cluster_fullscreen", "off")}
    run_params = {"root_mode": run_params.get("root_mode", "new"),
                  "root_session_id": run_params.get("root_session_id", ""),
                  "cluster_fullscreen": run_params.get("cluster_fullscreen", "off")}
    write_json(analysis_dir / "run_params.json", run_params)
    summary = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "arm": ARM, "offset": OFFSET, "instance": INSTANCE_TAG,
        "attempted": len(cases), "valid": len(valid),
        "run_params": run_params,
        "observer_modes": observers, "mixed_observer_pooling": bool(mixed_observers),
        "pool_policy": ("FORBIDDEN_MIXED_OBSERVER (see variants)" if mixed_observers
                        else "single_observer_mode"),
        "primary_variant": primary,
        "invalid": [{"case": c["case"], "status": c.get("sample_status"),
                     "reason": c.get("sample_reason")} for c in cases if not case_valid(c)],
        "variants": _variant_summaries(cases),
        "D_DOM": arm_verdict,
        "post_idle": {"n": len(post_idle_vals),
                      "p50": RF.percentile(post_idle_vals, 50),
                      "p95": RF.percentile(post_idle_vals, 95)},
        "rows": rows,
        "manifest": {
            "sample_to_file": {c["case"]: {"case": str(CASES_DIR / c["case"] / "case.json"),
                                           "instr": str(CASES_DIR / c["case"] / "instr.json"),
                                           "timeline": c.get("timeline"), "raw": c.get("raw"),
                                           "trace": str(TRACE_DIR / c["case"]),
                                           "f40": (c.get("f40") or {}).get("evidence")}
                               for c in cases},
            "recompute": ("python test_reports/r17/_harness/run_r17.py "
                          "--arm %s --aggregate" % (ARM or "clean")),
            "metrics": {"D_DOM": "t_ui - t_commit (renderer epoch marks)",
                        "D_total": "t_ui - t_decide (product KPI, first screen)",
                        "p50/p95": "linear-interpolation percentile (redfirst_r17.percentile)"},
            "analysis": {"identity": str(analysis_dir / "identity.json"),
                         "strata": str(analysis_dir / "strata.json"),
                         "paint": str(analysis_dir / "paint.json"),
                         "instr": str(analysis_dir / "instr_summary.json"),
                         "paired": str(analysis_dir / "paired.json"),
                         "run_params": str(analysis_dir / "run_params.json")},
        },
        "c3": _c3_summary(valid),
        "analysis_digest": {"identity_ok": identity.get("ok"),
                            "identity_max_abs_err": identity.get("max_abs_err"),
                            "paint_gate": paint.get("gate"),
                            "observer_gate": obs_gate,
                            "paired_auto_verdict": paired.get("verdict"),
                            "c2_paired_verdict": c2_pair.get("verdict")},
        "evidence_root": str(ARM_ROOT),
    }
    write_json(ARM_ROOT / "aggregate.json", summary)
    ab = {"ts": summary["ts"], "arms": {}}
    for a in ("clean", "storm", "rep", "micro"):
        got = read_json(ARMS_ROOT / a / "aggregate.json")
        if isinstance(got, dict):
            ab["arms"][a] = {"valid": got.get("valid"), "attempted": got.get("attempted"),
                             "D_DOM": got.get("D_DOM")}
    ab["comparable"] = all(a in ab["arms"] for a in ("clean", "storm"))
    write_json(ARMS_ROOT.parent / "ab_summary.json", ab)
    log("aggregate", arm=ARM, n=arm_verdict.get("n"), p50=arm_verdict.get("p50"),
        p95=arm_verdict.get("p95"), verdict=arm_verdict.get("verdict"),
        reason=arm_verdict.get("reason"))
    return summary


# ------------------------------------------------------------------ cleanup
def collect_dev_pids():
    pids = set()
    for x in STATE.get("pids", {}).get("related_pids") or []:
        if isinstance(x, int):
            pids.add(x)
    for p in DEV_PORTS:
        pids.update(listeners(p))
    return sorted(x for x in pids if x > 0)


def stop_pid(pid, label):
    try:
        if not psutil.pid_exists(pid):
            return {"label": label, "pid": pid, "alive": False}
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True,
                       timeout=15, creationflags=NO_WINDOW)
        return {"label": label, "pid": pid, "killed": True}
    except Exception as exc:  # noqa: BLE001
        return {"label": label, "pid": pid, "error": str(exc)[:160]}


def _bridge_stop():
    out = {}
    try:
        p = subprocess.run([sys.executable, "-m", BRIDGE_MODULE, "--stop", "--port", str(BRIDGE_PORT),
                           "--guard-path", str(BRIDGE_GUARD)],
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=30, creationflags=NO_WINDOW, cwd=str(MODULES))
        out = {"rc": p.returncode, "stdout_head": (p.stdout or "")[:800]}
    except Exception as exc:  # noqa: BLE001
        out = {"error": str(exc)[:200]}
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline and port_open(BRIDGE_PORT):
        time.sleep(0.25)
    out["port_free"] = not port_open(BRIDGE_PORT)
    return out


def _kernel_stop():
    out = {}
    try:
        env = dict(os.environ)
        env.update({"R17_OFFSET": str(OFFSET), "R17_KERNEL_PORT": str(KERNEL_PORT),
                    "R17_CDP_PORT": str(CDP_PORT), "R17_KERNEL_DATA": str(KERNEL_DATA),
                    "R17_INSTANCE_TAG": INSTANCE_TAG})
        p = subprocess.run([sys.executable, str(KERNEL_LAUNCHER), "--stop", "--arm", str(ARM or "clean")],
                           capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=45, creationflags=NO_WINDOW, env=env)
        out = {"rc": p.returncode, "stdout_head": (p.stdout or "")[:800]}
    except Exception as exc:  # noqa: BLE001
        out = {"error": str(exc)[:200]}
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline and port_open(KERNEL_PORT):
        time.sleep(0.25)
    out["port_free"] = not port_open(KERNEL_PORT)
    return out


def cleanup(evidence_dir=None):
    ev = Path(evidence_dir) if evidence_dir else ARM_ROOT
    ev.mkdir(parents=True, exist_ok=True)
    write_json(ev / "bridge_health_final.json", bridge_health())
    protected = set()
    for v in (STATE.get("baseline_record_only") or {}).values():
        protected.update(v or [])
    protected.update({os.getpid(), os.getppid()})
    kills = []
    for pid in collect_dev_pids():
        if pid in protected:
            continue
        kills.append(stop_pid(pid, "dev"))
    for pid in [STATE.get("pids", {}).get("launcher_driver")]:
        if isinstance(pid, int) and pid not in protected:
            kills.append(stop_pid(pid, "launcher_driver"))
    for _ in range(80):
        if not any(port_open(p) for p in DEV_PORTS):
            break
        time.sleep(0.25)
    free = {str(p): not port_open(p) for p in DEV_PORTS}
    bridge_stop = _bridge_stop()
    kernel_stop = _kernel_stop()
    after_record = all_listeners(RECORD_ONLY)
    record_unchanged = {str(p): (after_record.get(str(p)) == (STATE.get("baseline_record_only") or {}).get(str(p)))
                        for p in RECORD_ONLY}
    ancestors = set(protected)
    try:
        ancestors.update(p.pid for p in psutil.Process().parents())
    except Exception:  # noqa: BLE001
        pass
    residue = []
    for proc in psutil.process_iter(["pid", "cmdline"]):
        try:
            pid = proc.info.get("pid")
            cl = " ".join(proc.info.get("cmdline") or [])
        except Exception:  # noqa: BLE001
            continue
        if pid in ancestors:
            continue
        # D-T2 fix (R17 N2): the shared bridge/kernel started by N1 live under
        # test_reports/r17/shared/**, so a bare "r17" match falsely flags the SHARED
        # face as our residue. Only OUR stack counts: dev-<offset> tag, isolated kernel
        # instance id, our launcher name, or our arms/** paths — never the shared subtree.
        _dev_tag = "dev-%d" % OFFSET
        _dev_tag_compact = "dev%d" % OFFSET
        _ours = ((INSTANCE_TAG in cl or _dev_tag in cl or _dev_tag_compact in cl
                  or "kernel-r17" in cl or LAUNCHER.name in cl
                  or "r17\\arms" in cl or "r17/arms" in cl)
                 and ("r17\\shared" not in cl and "r17/shared" not in cl))
        if _ours:
            residue.append({"pid": pid, "cmdline": cl[:200]})
    all_ports = DEV_PORTS + (BRIDGE_PORT, KERNEL_PORT)
    all_free = {str(p): not port_open(p) for p in all_ports}
    # scope discipline (D-T2/FALSE-RED): only ports WE started may gate the verdict.
    started_bridge = bool(STATE.get("pids", {}).get("bridge_pid")
                          or STATE.get("pids", {}).get("bridge_guard_pid")
                          or STATE.get("pids", {}).get("bridge_guard_launcher"))
    started_kernel = bool(STATE.get("pids", {}).get("kernel_pid"))
    scope_ports = list(DEV_PORTS) + ([BRIDGE_PORT] if started_bridge else []) \
        + ([KERNEL_PORT] if started_kernel else [])
    scope_free = {str(p): all_free.get(str(p)) for p in scope_ports}
    verdict = "PASS" if (all(free.values())
                         and (bridge_stop.get("port_free") or not started_bridge)
                         and (kernel_stop.get("port_free") or not started_kernel)
                         and all(scope_free.values())
                         and all(record_unchanged.values())
                         and not residue) else "FAIL"
    live_owners = {str(p): listeners(p) for p in all_ports}
    out = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "arm": ARM, "killed": kills,
           "instance_ports_free": free, "all_ports_free": all_free,
           "scope_ports_free": scope_free,
           "started": {"bridge": started_bridge, "kernel": started_kernel},
           "bridge_stop": bridge_stop, "kernel_stop": kernel_stop,
           "record_only_after": after_record, "record_only_unchanged": record_unchanged,
           "recorded_pids": STATE.get("pids"), "live_owners": live_owners,
           "residue": residue, "verdict": verdict, "avail_mb": avail_mb(),
           "registry_release_row": "deferred (registry write face = ONE claim row only)"}
    STATE["cleanup"] = out
    STATE["dev_running"] = False
    save_state()
    write_json(ev / "cleanup.json", out)
    write_json(ev / "cleanup_final.json", out)
    return out


# ------------------------------------------------------------------ smoke
def smoke():
    """Boot + readiness + preflight + stop for ONE arm. No measurement case is run.

    Code-level walls only: SMOKE_WALL_S deadline checked before every phase; the
    F40 adapter is not used because no probe script / measurement case executes here.
    Any failure is reported as BLOCKED(<reason>) - never as a product red/green.
    """
    ev = SMOKE
    ev.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + SMOKE_WALL_S
    target_ports = list(DEV_PORTS) + [BRIDGE_PORT, KERNEL_PORT]
    owners_before = {"record_only": all_listeners(RECORD_ONLY),
                     "target_ports": {str(p): listeners(p) for p in target_ports},
                     "avail_mb": avail_mb(), "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
    write_json(ev / "owners_before.json", owners_before)
    if not STATE.get("baseline_record_only"):
        STATE["baseline_record_only"] = dict(owners_before["record_only"])
        save_state()
    state = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "arm": ARM, "phases": []}
    err = None
    rd = own = pre = None

    def phase(name, fn):
        if time.monotonic() > deadline:
            raise Blocked("smoke_wall_exceeded_before:%s" % name)
        t0 = time.monotonic()
        out = fn()
        state["phases"].append({"phase": name, "ok": True,
                                "s": round(time.monotonic() - t0, 1)})
        return out

    try:
        # pre-gate (no side effects): a FOREIGN bridge on 8781 must BLOCK before any spawn.
        hb = bridge_health()
        kb = hb.get("kernel_backend") or {}
        ours = (hb.get("status") == 200 and kb.get("backend") == "prokaryon"
                and str(kb.get("base_url")).rstrip("/") == "http://127.0.0.1:%d" % KERNEL_PORT)
        state["bridge_pregate"] = {"port_open": port_open(BRIDGE_PORT), "health": hb,
                                   "points_to_kernel_port": bool(ours)}
        if port_open(BRIDGE_PORT) and not ours:
            raise Blocked("dedicated_bridge_port_busy_foreign:%d pid=%s target=%s"
                          % (BRIDGE_PORT, hb.get("pid"), kb.get("base_url")))
        if not registry_has_offset_65():
            registry_append({
                "state": "IN USE",
                "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                "note": registry_note()})
        phase("kernel", start_kernel)
        phase("bridge", start_bridge)
        _remain = deadline - time.monotonic()
        phase("dev", lambda: start_dev(deadline_s=max(45, _remain - 90)))
        rd = phase("readiness", readiness_gate)
        write_json(ev / "readiness.json", rd)
        if not rd.get("ok"):
            raise Blocked("smoke_readiness_not_ok:%s" % (rd.get("error") or rd.get("checks")))
        own = phase("ownership", ownership_gate)
        write_json(ev / "ownership.json", own)
        pre = phase("preflight", lambda: preflight(require_ownership=True))
        write_json(ev / "preflight.json", pre)
    except Exception as exc:  # noqa: BLE001
        err = "%s:%s" % (type(exc).__name__, str(exc)[:300])
        log("smoke_error", error=err)
    cl = {}
    try:
        cl = cleanup(evidence_dir=ev)
    except Exception as exc:  # noqa: BLE001
        cl = {"verdict": "FAIL", "error": "%s:%s" % (type(exc).__name__, str(exc)[:200])}
    after = cl.get("record_only_after") or {}
    unchanged = {str(p): (after.get(str(p)) == (owners_before["record_only"] or {}).get(str(p)))
                 for p in RECORD_ONLY}
    checks = {
        "readiness_ok": bool(rd and rd.get("ok")),
        "preflight_pass": bool(pre and pre.get("verdict") == "PASS"),
        "ownership_ok": bool(own and own.get("ok")),
        "cleanup_pass": cl.get("verdict") == "PASS",
        "all_ports_free": (bool(cl.get("scope_ports_free"))
                           and all(cl["scope_ports_free"].values())),
        "shared_owners_unchanged": all(unchanged.values()),
        "no_residue": not (cl.get("residue") or []),
        "within_wall": time.monotonic() <= deadline,
    }
    ok = err is None and all(checks.values())
    reason = None
    if err:
        reason = err
    elif not ok:
        reason = "failed_checks:" + ",".join(k for k, v in checks.items() if not v)
    out = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "arm": ARM,
           "verdict": "PASS" if ok else "BLOCKED(%s)" % reason,
           "error": err, "checks": checks, "phases": state["phases"],
           "owners_before": owners_before,
           "owners_after": {"live_owners": cl.get("live_owners"),
                            "record_only": after},
           "shared_unchanged": unchanged,
           "cleanup": {"verdict": cl.get("verdict"), "killed": cl.get("killed"),
                       "started": cl.get("started"),
                       "scope_ports_free": cl.get("scope_ports_free"),
                       "bridge_stop": cl.get("bridge_stop"),
                       "kernel_stop": cl.get("kernel_stop"),
                       "all_ports_free": cl.get("all_ports_free"),
                       "residue": cl.get("residue"), "error": cl.get("error")},
           "wall_s": round(time.monotonic() - T0, 1), "wall_cap_s": SMOKE_WALL_S,
           "evidence": str(ev)}
    write_json(ev / "smoke.json", out)
    log("smoke", verdict=out["verdict"], checks=checks)
    return out


# ------------------------------------------------------------------ variants
# A "variant" is a per-case renderer/observer switch, NOT a data arm: OFF/ON and C2 share
# one instance, one build, one owner and one input script (same-stack paired, §2-3).
VARIANT_MAP = {
    "C0-OFF": {"observer": "off", "paint_ind": False, "instr": False, "extra": [],
               "slug": "c0off"},
    "C0-ON": {"observer": "on", "paint_ind": False, "instr": False, "extra": [],
              "slug": "c0on"},
    "C0": {"observer": None, "paint_ind": False, "instr": False, "extra": [], "slug": "c0"},
    "C2": {"observer": None, "paint_ind": False, "instr": False,
           "extra": [("--arm", "__eureka_r17_c2=on")], "slug": "c2"},
    "C2-CTRL": {"observer": None, "paint_ind": False, "instr": False,
                "extra": [("--arm", "__eureka_r17_c2=off")], "slug": "c2ctrl"},
    "PAINT-IND": {"observer": "off", "paint_ind": True, "instr": False, "extra": [],
                  "slug": "paintind"},
    "INSTR": {"observer": "off", "paint_ind": False, "instr": True, "extra": [],
              "slug": "instr"},
}


def _parse_pair(spec):
    if not spec:
        return None
    parts = [p.strip() for p in str(spec).split(",") if p.strip()]
    if len(parts) != 2:
        raise Blocked("pair_needs_two_variants:%r" % spec)
    for p in parts:
        if p not in VARIANT_MAP:
            raise Blocked("unknown_pair_variant:%r (known=%s)"
                          % (p, sorted(VARIANT_MAP)))
    return (parts[0], parts[1])


def _resolve_variant(name):
    if not name:
        return None
    key = str(name).strip()
    if key.upper() in VARIANT_MAP:
        key = key.upper()
    if key not in VARIANT_MAP:
        raise Blocked("unknown_variant:%r (known=%s)" % (name, sorted(VARIANT_MAP)))
    cfg = dict(VARIANT_MAP[key])
    cfg["name"] = key
    return cfg


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=["clean", "storm", "rep", "micro"], default=None)
    ap.add_argument("--provision", action="store_true")
    ap.add_argument("--preflight-only", action="store_true")
    ap.add_argument("--start", action="store_true")
    ap.add_argument("--start-kernel", action="store_true")
    ap.add_argument("--start-bridge", action="store_true")
    ap.add_argument("--start-dev", action="store_true")
    ap.add_argument("--readiness", action="store_true")
    ap.add_argument("--claim", action="store_true")
    ap.add_argument("--cases", type=int, default=0)
    ap.add_argument("--case-start", type=int, default=1)
    # R15.5c L5 D_DOM ablation: isolate new evidence from the frozen L3/L4 case dirs
    # (c01..c11) and pass one renderer switch arm per batch.
    ap.add_argument("--case-prefix", default="")
    ap.add_argument("--probe-arg", action="append", default=[],
                    help="extra probe flag as KEY=VALUE (appended after r11 defaults)")
    ap.add_argument("--trace-interval-ms", type=int, default=100)
    ap.add_argument("--min-avail-mb", type=int, default=0)
    ap.add_argument("--no-trace", action="store_true")
    ap.add_argument("--aggregate", action="store_true")
    ap.add_argument("--revalidate", action="store_true")
    ap.add_argument("--stop", action="store_true")
    ap.add_argument("--redfirst", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--smoke", action="store_true")
    # ---- R17 arm switches / paired sampling ----------------------------------
    ap.add_argument("--observer", choices=["off", "on"], default="off",
                    help="H-O: off = product baseline (default); on = C3 observer arm")
    ap.add_argument("--paint-ind", action="store_true",
                    help="H-8: independent screenshot paint observer (PAINT-IND arm)")
    ap.add_argument("--instr", action="store_true",
                    help="H-5: read-only commit / notify / seq instrumentation (INSTR arm)")
    ap.add_argument("--synthetic-postmo", type=int, default=0, metavar="MS",
                    help="H-A: post-MO busy block in the MO callback (0 = off)")
    ap.add_argument("--paired-order", default="",
                    help="interleaved variant list, e.g. 'C0-OFF,C0-ON' or 'C0,C2'")
    ap.add_argument("--pair", default="",
                    help="explicit 'A,B' variant pair for analysis/paired.json")
    # ---- R17 existing-root mode (arm-agnostic; default keeps legacy new mode) --
    ap.add_argument("--root-mode", choices=["new", "existing"], default="new",
                    help="new = legacy fresh/root switch; existing = measure on --root-session-id")
    ap.add_argument("--root-session-id", default="",
                    help="existing mode: representative root (cherry session id)")
    ap.add_argument("--anchor-budget-s", type=float, default=8.0,
                    help="R17 U5: bounded anchor wait seconds (default 8.0)")
    ap.add_argument("--cluster-fullscreen", choices=["on", "off"], default="off",
                    help="existing mode: enter cluster fullscreen before the H-T gate")
    a = ap.parse_args()

    if ARM is not None and a.arm is not None and ARM != a.arm:
        print(json.dumps({"value": "BLOCKED",
                          "reason": "arm_env_conflict:%s!=%s (unset R155F_ARM)" % (ARM, a.arm)},
                         ensure_ascii=False))
        return 2

    if a.redfirst:
        import redfirst_r17 as RF
        r = RF.run_all()
        write_json(HERE / "redfirst.json", r)
        if ARM:
            write_json(ARM_ROOT / "redfirst.json", r)
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return 0 if r.get("ok") else 1
    if a.selftest:
        import selftest_r17 as ST
        r = ST.run_all()
        write_json(HERE / "selftest.json", r)
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return 0 if r.get("ok") else 1
    if a.aggregate and not ARM:
        print(json.dumps({"value": "BLOCKED", "reason": "arm_required_for_aggregate"},
                         ensure_ascii=False))
        return 2
    if a.stop and not ARM:
        print(json.dumps({"value": "BLOCKED", "reason": "arm_required_for_stop"},
                         ensure_ascii=False))
        return 2
    if a.stop:
        out = cleanup()
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0 if out.get("verdict") == "PASS" else 1
    if a.revalidate and not ARM:
        print(json.dumps({"value": "BLOCKED", "reason": "arm_required_for_revalidate"},
                         ensure_ascii=False))
        return 2
    if a.revalidate:
        out = revalidate()
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0
    if a.aggregate:
        try:
            pair = _parse_pair(a.pair)
        except Blocked as exc:
            print(json.dumps({"value": "BLOCKED", "reason": str(exc)},
                             ensure_ascii=False, indent=1))
            return 2
        summary = aggregate(pair=pair)
        print(json.dumps({"arm": summary["arm"], "valid": summary["valid"],
                          "attempted": summary["attempted"], "D_DOM": summary["D_DOM"],
                          "observer_modes": summary.get("observer_modes"),
                          "analysis_digest": summary.get("analysis_digest")},
                         ensure_ascii=False, indent=1))
        return 0

    try:
        if not ARM and (a.provision or a.smoke or a.preflight_only or a.start or a.cases
                        or a.start_kernel or a.start_bridge or a.start_dev or a.readiness):
            raise Blocked("arm_required: pass --arm clean|storm|rep|micro")
        if a.provision:
            import provision_arm_r17 as provision_arm
            try:
                out = provision_arm.provision(ARM)
            except provision_arm.Blocked as exc:
                raise Blocked(str(exc)) from exc
            print(json.dumps(out, ensure_ascii=False, indent=1))
            return 0 if out.get("value") == "PROVISIONED" else 2
        if a.smoke:
            out = smoke()
            print(json.dumps(out, ensure_ascii=False, indent=1))
            return 0 if out.get("verdict") == "PASS" else 2
        if a.preflight_only:
            pre = preflight(require_ownership=bool(STATE.get("dev_running")))
            print(json.dumps({"value": "PREFLIGHT_OK", "pre": pre}, ensure_ascii=False, indent=1))
            return 0
        if a.start_kernel:
            out = start_kernel()
            print(json.dumps(out, ensure_ascii=False, indent=1))
            return 0 if out.get("value") == "READY" else 3
        if a.start_bridge:
            out = start_bridge()
            print(json.dumps({"value": "READY", "bridge": out}, ensure_ascii=False, indent=1))
            return 0
        if a.start_dev:
            out = start_dev()
            print(json.dumps({"value": out.get("value"), "launch": out}, ensure_ascii=False, indent=1))
            return 0 if out.get("value") == "READY" else 3
        if a.claim:
            ok = False
            if not registry_has_offset_65():
                ok = registry_append({
                    "state": "IN USE",
                    "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                    "note": registry_note()})
            print(json.dumps({"value": "CLAIMED" if ok else "ALREADY_OR_FAILED", "ok": ok},
                             ensure_ascii=False))
            return 0 if ok else 2
        if a.readiness:
            rd = readiness_gate()
            write_json(GATE / "readiness.json", rd)
            own = ownership_gate()
            pre = preflight(require_ownership=True)
            print(json.dumps({"readiness": rd, "ownership": own, "preflight": pre["verdict"]},
                             ensure_ascii=False, indent=1))
            return 0 if rd.get("ok") else 2
        if a.start:
            if not registry_has_offset_65():
                registry_append({
                    "state": "IN USE",
                    "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                    "note": registry_note()})
            start_kernel()
            start_bridge()
            start_dev()
            rd = readiness_gate()
            write_json(GATE / "readiness.json", rd)
            own = ownership_gate()
            pre = preflight(require_ownership=True)
            log("readiness", ok=rd.get("ok"), checks=rd.get("checks"), error=rd.get("error"),
                ownership=own.get("ok"))
            print(json.dumps({"readiness": rd, "ownership": own, "preflight": pre["verdict"]},
                             ensure_ascii=False, indent=1))
            return 0 if rd.get("ok") else 2
        if a.cases:
            pre = preflight(require_ownership=True)
            import redfirst_r17 as RF
            rf = RF.run_all()
            write_json(ARM_ROOT / "redfirst.json", rf)
            if not rf.get("ok"):
                raise Blocked("redfirst_not_ok")
            if a.root_mode == "existing" and not str(a.root_session_id or "").strip():
                raise Blocked("root_session_id_required_for_existing")
            STATE["run_params"] = {"root_mode": a.root_mode,
                                   "root_session_id": str(a.root_session_id or "").strip(),
                                   "cluster_fullscreen": a.cluster_fullscreen}
            save_state()
            t_batch = time.monotonic()
            ran = 0
            _extra = []
            for spec in (a.probe_arg or []):
                _k, _, _v = str(spec).partition("=")
                if _k.strip():
                    _extra.append((_k.strip(), _v.strip()))
            order = [p.strip() for p in str(a.paired_order or "").split(",") if p.strip()]
            if order:
                for name in order:
                    _resolve_variant(name)  # fail loud before any sample is spent
            for idx in range(a.case_start, a.case_start + a.cases):
                if time.monotonic() - t_batch > BATCH_WALL_S - 70:
                    log("batch_wall_reached", idx=idx, elapsed=round(time.monotonic() - t_batch, 1))
                    break
                if a.min_avail_mb and avail_mb() < a.min_avail_mb:
                    log("resource_pending", idx=idx, avail=avail_mb(), need=a.min_avail_mb)
                    write_json(GATE / ("resource_pending_c%02d.json" % idx),
                               {"case": "c%02d" % idx, "avail_mb": avail_mb(),
                                "need_mb": a.min_avail_mb,
                                "ts": time.strftime("%Y-%m-%dT%H:%M:%S")})
                    break
                order_index = idx - a.case_start
                vname = order[order_index % len(order)] if order else None
                vcfg = _resolve_variant(vname) if vname else None
                observer = (vcfg.get("observer") if (vcfg and vcfg.get("observer"))
                            else a.observer)
                paint_ind = bool(a.paint_ind or (vcfg or {}).get("paint_ind"))
                instr = bool(a.instr or (vcfg or {}).get("instr"))
                prefix = ((vcfg["slug"] + "_") if vcfg else a.case_prefix)
                extra = _extra + list((vcfg or {}).get("extra") or [])
                variant = (vcfg.get("name") if vcfg else ("obs_%s" % observer))
                run_case(idx, trace=not a.no_trace, interval_ms=a.trace_interval_ms,
                         case_prefix=prefix, extra_args=extra, observer=observer,
                         paint_ind=paint_ind, instr=instr,
                         synthetic_postmo=a.synthetic_postmo, variant=variant,
                         order_index=order_index,
                         root_mode=a.root_mode, anchor_budget_s=a.anchor_budget_s,
                         root_session_id=str(a.root_session_id or "").strip(),
                         cluster_fullscreen=a.cluster_fullscreen)
                ran += 1
            log("batch_done", elapsed=round(time.monotonic() - t_batch, 1), ran=ran,
                avail=avail_mb())
            return 0
        print(json.dumps({"value": "NOOP",
                          "hint": ("--provision|--start|--preflight-only|--cases|"
                                   "--aggregate|--stop|--redfirst|--smoke")},
                         ensure_ascii=False))
        return 0
    except Blocked as exc:
        payload = {"value": "BLOCKED", "reason": str(exc), "arm": ARM,
                   "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
        log("blocked", reason=str(exc))
        write_json((ARM_ROOT if ARM else HERE) / "blocked.json", payload)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
