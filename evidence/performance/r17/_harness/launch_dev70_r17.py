# -*- coding: utf-8 -*-
"""R17 per-offset dev launcher (Lane B / 2026-11-20 rewrite).

Topology (hard boundary):
  * dev instance ports = offset spectrum / env overrides (vite / cdp / api / api+1).
  * DEDICATED bridge (default 8781) -> ISOLATED test kernel (default 23342).
  * record-only read-only attach: shared bridge 8770 / shared kernel 23336 /
    human Cherry 23333 / legacy 4096 / protected faces (dev-59, HSG 8779, 23407).
    This launcher never talks to them, never restarts them, never kills them.

V2 semantics (contract: test_reports/start_dev/w4/GROUP_CONTRACT_V2.md):
  L1 cache gate trusts the TARGET offset, not a stale cache: the target userData
     (`R17_USER_DATA_DIR` or `arms/<arm>/userData-<offset>`) has its
     `api-server-config-cache.json` port/host validated and, when needed, rewritten
     in place to api/127.0.0.1 (all other fields, incl. apiKey, preserved verbatim;
     the key is never printed or copied into evidence).
  L2 every path/port is parameterized; defaults are per-offset
     (`userData-<offset>` / `kernel-data-<offset>`); the plan is printed every run.
  L3 reconcile test defaults delay=20000ms / attempts=10
     (`R17_RECONCILE_DELAY_MS` / `R17_RECONCILE_MAX_ATTEMPTS` override).
  L4 start_dev is spawned with `--foreground --require-provider --no-kill`
     (CREATE_NO_WINDOW, NO DETACHED_PROCESS); parent->start_dev, dev pid and port
     owners are recorded; cleanup only uses the recorded PID tree.
  L5 four values PASS / FAIL / BLOCKED / UNDECIDABLE (`verdict`), never exit=0 => PASS;
     classes: provider_absent / port_occupied / singleton_lock / dev_not_ready /
     infra_absent (+ resource_avail_low / cache_mismatch / user_data_*).
  L6 busy/bindable covers vite/cdp/api/api+1; 23407 is read-only observed
     (owner recorded, never killed); conflict => BLOCKED(port_occupied).

CLI:
  --arm clean|storm|rep|micro   (required)
  --preflight-only              run every gate + cache repair, no spawn
  --dry-run                     print the plan (argv/ports/cache/reconcile), no spawn
  (default)                     gate -> spawn start_dev --foreground -> wait ready

Exit: 0 PASS / PREFLIGHT_OK / DRY_RUN, 2 BLOCKED, 3 FAIL(dev_not_ready).
"""
import json
import os
import pathlib
import socket
import subprocess
import sys
import time
import urllib.request

import psutil

_no_proxy = (os.environ.get("NO_PROXY") or os.environ.get("no_proxy") or "")
for _h in ("127.0.0.1", "localhost"):
    if _h not in _no_proxy:
        _no_proxy = (_no_proxy + "," + _h) if _no_proxy else _h
os.environ["NO_PROXY"] = _no_proxy
os.environ["no_proxy"] = _no_proxy

HERE = pathlib.Path(__file__).resolve().parent
ROOT = pathlib.Path(r"D:\eureka_agent")
R17 = ROOT / "test_reports" / "r17"


def _argv_get(argv, name, default=None):
    if name in argv:
        i = argv.index(name)
        if i + 1 < len(argv):
            return argv[i + 1]
    return default


def _arm_from_argv(argv):
    a = _argv_get(argv, "--arm")
    if a and a.strip().lower() in ("clean", "storm", "rep", "micro"):
        return a.strip().lower()
    raise SystemExit("--arm clean|storm|rep|micro required")


def _env_int(name, default):
    raw = os.environ.get(name)
    if raw is None or str(raw).strip() == "":
        return int(default)
    return int(str(raw).strip())


def _env_str(name):
    raw = os.environ.get(name)
    return raw.strip() if isinstance(raw, str) and raw.strip() else None


ARM = _arm_from_argv(sys.argv[1:])
ARM_ROOT = R17 / "arms" / ARM
OFFSET = _env_int("R17_OFFSET", 70)
INST = (_env_int("R17_VITE_PORT", 5173 + OFFSET),
        _env_int("R17_CDP_PORT", 9333 + OFFSET),
        _env_int("R17_API_PORT", 23333 + OFFSET))
API_PLUS1 = _env_int("R17_API_PLUS1", INST[2] + 1)
CHECK_PORTS = (INST[0], INST[1], INST[2], API_PLUS1)
DEDICATED_BRIDGE = _env_int("R17_BRIDGE_PORT", 8781)
KERNEL_PORT = _env_int("R17_KERNEL_PORT", 23342)
INSTANCE_TAG = _env_str("R17_INSTANCE_TAG") or ("dev-%d" % OFFSET)

RECORD_ONLY = (8770, 23336, 23333, 4096)
# read-only observation of the protected faces (never started/stopped/killed)
PROTECTED_OBSERVE = (5232, 9392, 23392, 23188, 10508, 11108, 8779, 23333)
FORBIDDEN_PORTS = (23407,)
FORBIDDEN_OFFSETS = (74,)

_USER_DATA_ENV = _env_str("R17_USER_DATA_DIR")
_KERNEL_DATA_ENV = _env_str("R17_KERNEL_DATA")
USER_DATA = pathlib.Path(_USER_DATA_ENV) if _USER_DATA_ENV else (ARM_ROOT / ("userData-%d" % OFFSET))
KERNEL_DATA = (pathlib.Path(_KERNEL_DATA_ENV) if _KERNEL_DATA_ENV
               else (ARM_ROOT / ("kernel-data-%d" % OFFSET)))
USER_DATA_OVERRIDE = bool(_USER_DATA_ENV)

INSTANCE_DIR = ROOT / "test_reports" / "instances" / INSTANCE_TAG
UD_LINK = INSTANCE_DIR / "userData"
STATE_PATH = INSTANCE_DIR / "start_dev_state.json"
_GATE_ENV = _env_str("R17_GATE_DIR")
GATE = pathlib.Path(_GATE_ENV) if _GATE_ENV else (ARM_ROOT / "gate")
_LAUNCH_JSON_ENV = _env_str("R17_LAUNCH_JSON")
LOG = ARM_ROOT / "logs" / ("dev%d_stdout.log" % OFFSET)
DEDICATED_SIDECAR = str(INSTANCE_DIR / "logs" / "bridge_instance.json")
START_DEV = str(ROOT / "start_dev.py")
PROJECT_ROOT = str(ROOT)

RECONCILE_DELAY_MS = _env_int("R17_RECONCILE_DELAY_MS", 20000)
RECONCILE_MAX_ATTEMPTS = _env_int("R17_RECONCILE_MAX_ATTEMPTS", 10)

AVAIL_FLOOR_MB = 6144
START_WINDOW_S = _env_int("R17_START_WINDOW_S", 240)
CREATE_NO_WINDOW = 0x08000000


# --------------------------------------------------------------------------- io
def write_json(path, payload):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = str(path) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2, default=str)
    os.replace(tmp, str(path))


def read_json(path, default=None):
    try:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


# ---------------------------------------------------------------------- process
def avail_mb():
    return int(psutil.virtual_memory().available / (1024 * 1024))


def disk_free_mb():
    try:
        return int(psutil.disk_usage(str(ROOT)).free / (1024 * 1024))
    except Exception:  # noqa: BLE001
        return None


def port_open(port):
    s = socket.socket()
    s.settimeout(0.5)
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()


def port_bindable(port):
    s = socket.socket()
    s.settimeout(0.5)
    try:
        s.bind(("127.0.0.1", port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def http_json(url, timeout=4.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return int(resp.status), json.loads(resp.read().decode("utf-8", "replace"))
    except Exception as exc:  # noqa: BLE001
        return "ERR:%s" % type(exc).__name__, None


def http_status(url, timeout=4.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return int(resp.status)
    except Exception as exc:  # noqa: BLE001
        return "ERR:%s" % type(exc).__name__


def owners(ports):
    out = {}
    try:
        conns = psutil.net_connections(kind="inet")
    except Exception:  # noqa: BLE001
        return {str(p): [] for p in ports}
    for c in conns:
        if c.laddr and c.laddr.port in ports and c.status == psutil.CONN_LISTEN:
            try:
                name = psutil.Process(c.pid).name()
            except Exception:  # noqa: BLE001
                name = "?"
            out.setdefault(str(c.laddr.port), []).append({"pid": c.pid, "name": name})
    for k in list(out):
        seen = {}
        for row in out[k]:
            seen[row["pid"]] = row
        out[k] = sorted(seen.values(), key=lambda r: r["pid"])
    for p in ports:
        out.setdefault(str(p), [])
    return out


def _pid_alive(pid):
    if not isinstance(pid, int) or pid <= 0:
        return False
    try:
        return psutil.pid_exists(pid) and psutil.Process(pid).is_running()
    except Exception:  # noqa: BLE001
        return False


def _descendants(pid):
    try:
        return [c.pid for c in psutil.Process(int(pid)).children(recursive=True)]
    except Exception:  # noqa: BLE001
        return []


def parent_child(pid, expected_ppid=None):
    expected = os.getpid() if expected_ppid is None else expected_ppid
    try:
        proc = psutil.Process(int(pid))
        ppid = proc.ppid()
        return {"pid": pid, "ppid": ppid, "expected_ppid": expected,
                "parent_ok": ppid == expected,
                "cmdline": " ".join(proc.cmdline())[:300]}
    except Exception as exc:  # noqa: BLE001
        return {"pid": pid, "ppid": None, "expected_ppid": expected,
                "parent_ok": False, "error": type(exc).__name__}


def spawn_child(argv, env, log_path):
    """Spawn a supervised child (foreground start_dev or a synthetic test child).

    CREATE_NO_WINDOW only: NO DETACHED_PROCESS, so the launcher is the live parent
    and the recorded PID tree is the real one.
    """
    log_path = pathlib.Path(log_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    logf = open(log_path, "ab", buffering=0)
    try:
        return subprocess.Popen(argv, cwd=PROJECT_ROOT, env=env, stdout=logf,
                                stderr=subprocess.STDOUT, creationflags=CREATE_NO_WINDOW)
    finally:
        logf.close()


def kill_recorded(pids, timeout_s=8.0):
    """Kill ONLY the recorded PIDs (plus their descendants). Never by name/port."""
    recorded = sorted({int(p) for p in pids if isinstance(p, int) and p > 0})
    targets = set(recorded)
    for pid in recorded:
        targets.update(_descendants(pid))
    out = {"recorded": recorded, "targets": sorted(targets), "terminated": [], "killed": [],
           "method": "psutil terminate->kill (recorded tree only)"}
    procs = []
    for pid in sorted(targets):
        try:
            proc = psutil.Process(pid)
            proc.terminate()
            procs.append(proc)
            out["terminated"].append(pid)
        except Exception:  # noqa: BLE001
            pass
    try:
        gone, alive = psutil.wait_procs(procs, timeout=timeout_s)
        out["gone"] = [p.pid for p in gone]
        for proc in alive:
            try:
                proc.kill()
                out["killed"].append(proc.pid)
            except Exception:  # noqa: BLE001
                pass
        psutil.wait_procs(alive, timeout=3.0)
    except Exception as exc:  # noqa: BLE001
        out["error"] = "%s:%s" % (type(exc).__name__, str(exc)[:120])
    out["alive_after"] = [p for p in sorted(targets) if _pid_alive(p)]
    out["ok"] = not out["alive_after"]
    return out


# ------------------------------------------------------------------- provider
_SD = None


def _load_start_dev():
    global _SD
    if _SD is not None:
        return _SD
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    import start_dev as sd  # noqa: PLC0415
    _SD = sd
    return sd


def probe_provider():
    """Read provider config only to test presence; never returns/prints the key."""
    try:
        sd = _load_start_dev()
    except Exception as exc:  # noqa: BLE001
        return {"status": "probe_error", "credential_present": False,
                "error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}
    try:
        sd.read_provider_config()
    except sd.ProviderCredentialAbsent:
        return {"status": "absent", "credential_present": False,
                "error_class": "ProviderCredentialAbsent"}
    except sd.ProviderConfigError as exc:
        return {"status": "malformed", "credential_present": False,
                "error_class": type(exc).__name__, "error": str(exc)[:160]}
    except Exception as exc:  # noqa: BLE001
        return {"status": "probe_error", "credential_present": False,
                "error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}
    return {"status": "present", "credential_present": True}


# ----------------------------------------------------------------------- cache
def _cache_path():
    return USER_DATA / "api-server-config-cache.json"


def inspect_api_cache(repair):
    """Validate (and optionally repair) the TARGET userData api cache.

    Only `port`/`host` are ever rewritten; every other field (incl. apiKey) is kept
    verbatim. The key value is never emitted - only its presence/length and the
    field names are recorded.
    """
    path = _cache_path()
    info = {"path": str(path), "target_port": INST[2], "target_host": "127.0.0.1",
            "repair": bool(repair)}
    if not path.is_file():
        info.update({"exists": False, "ok": False, "error": "cache_missing"})
        return info
    try:
        cache = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        info.update({"exists": True, "ok": False,
                     "error": "cache_unparsable:%s" % type(exc).__name__})
        return info
    if not isinstance(cache, dict):
        info.update({"exists": True, "ok": False, "error": "cache_not_object"})
        return info
    ak_before = cache.get("apiKey")
    before_port = cache.get("port")
    before_host = cache.get("host")
    info.update({
        "exists": True,
        "before_port": before_port, "before_host": before_host,
        "fields": sorted(cache.keys()),
        "api_key_present": isinstance(ak_before, str) and len(ak_before) > 0,
        "api_key_len_before": len(ak_before) if isinstance(ak_before, str) else None,
    })
    changed = (before_port != INST[2]) or (before_host != "127.0.0.1")
    err = None
    if changed and repair:
        try:
            cache["port"] = INST[2]
            cache["host"] = "127.0.0.1"
            tmp = str(path) + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(cache, fh, ensure_ascii=False, indent=2)
            os.replace(tmp, str(path))
        except Exception as exc:  # noqa: BLE001
            err = "%s:%s" % (type(exc).__name__, str(exc)[:120])
    try:
        after = json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        after = None
    after = after if isinstance(after, dict) else {}
    ak_after = after.get("apiKey")
    info.update({
        "after_port": after.get("port"), "after_host": after.get("host"),
        "after_fields": sorted(after.keys()),
        "api_key_len_after": len(ak_after) if isinstance(ak_after, str) else None,
        "changed_needed": bool(changed),
        "repaired": bool(changed and repair and err is None),
    })
    if err:
        info["error"] = err
        info["ok"] = False
        return info
    info["ok"] = (after.get("port") == INST[2] and after.get("host") == "127.0.0.1")
    if not info["ok"]:
        info["error"] = "cache_port_mismatch:%s!=%s" % (after.get("port"), INST[2])
    return info


# --------------------------------------------------------------- paths/singleton
def user_data_link_info():
    info = {"required": not USER_DATA_OVERRIDE, "link": str(UD_LINK),
            "expect": str(USER_DATA)}
    try:
        info["link_exists"] = os.path.lexists(str(UD_LINK))
        info["link_real"] = os.path.realpath(str(UD_LINK))
        info["expect_real"] = os.path.realpath(str(USER_DATA))
        info["ok"] = (os.path.normcase(info["link_real"])
                      == os.path.normcase(info["expect_real"]))
    except OSError as exc:  # noqa: BLE001
        info["link_exists"] = False
        info["ok"] = False
        info["error"] = type(exc).__name__
    return info


def singleton_risk():
    """Detect another LIVE instance whose userData resolves to ours (Electron lock)."""
    try:
        our = os.path.normcase(os.path.realpath(str(USER_DATA)))
    except OSError:
        our = None
    hits = []
    inst_root = ROOT / "test_reports" / "instances"
    if our and inst_root.is_dir():
        for d in sorted(inst_root.iterdir(), key=lambda p: p.name):
            if d.name == INSTANCE_TAG:
                continue
            u = d / "userData"
            if not u.exists():
                continue
            try:
                rp = os.path.normcase(os.path.realpath(str(u)))
            except OSError:
                continue
            if rp != our:
                continue
            st = read_json(d / "start_dev_state.json", {}) or {}
            dev_pid = (st.get("dev") or {}).get("pid")
            hits.append({"tag": d.name, "status": st.get("status"),
                         "dev_pid": dev_pid, "dev_alive": _pid_alive(dev_pid)})
    live = [h for h in hits if h.get("dev_alive")]
    return {"our_user_data": our, "hits": hits, "live_conflicts": live,
            "ok": not live}


# -------------------------------------------------------------------- preflight
def build_pre(repair_cache):
    cache = inspect_api_cache(repair=repair_cache)
    br_status, br_body = http_json("http://127.0.0.1:%d/healthz" % DEDICATED_BRIDGE)
    bd = (br_body or {}).get("data") if isinstance(br_body, dict) else {}
    bd = bd if isinstance(bd, dict) else {}
    kb = bd.get("kernel_backend") or {}
    open_now = {str(p): port_open(p) for p in CHECK_PORTS}
    checks = []
    for p in CHECK_PORTS:
        is_open = open_now[str(p)]
        checks.append({"port": p, "open": is_open,
                       "bindable": True if is_open else port_bindable(p)})
    protected_ports = tuple(PROTECTED_OBSERVE) + tuple(FORBIDDEN_PORTS)
    pre = {
        "arm": ARM, "offset": OFFSET, "instance_tag": INSTANCE_TAG,
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "avail_mb": avail_mb(), "d_free_mb": disk_free_mb(),
        "instance_ports": {"vite": INST[0], "cdp": INST[1], "api": INST[2],
                           "api_plus_1": API_PLUS1},
        "dedicated_bridge": DEDICATED_BRIDGE, "kernel_port": KERNEL_PORT,
        "port_checks": checks,
        "ports_open": open_now,
        "owners": owners(tuple(CHECK_PORTS) + (DEDICATED_BRIDGE, KERNEL_PORT)),
        "record_only_owners": owners(RECORD_ONLY),
        "protected_owners": owners(protected_ports),
        "forbidden_23407": {"port": 23407,
                            "owners": owners((23407,)).get("23407", []),
                            "instance_busy": 23407 in CHECK_PORTS},
        "api_config_cache": cache,
        "user_data": {"path": str(USER_DATA), "exists": USER_DATA.is_dir(),
                      "override": USER_DATA_OVERRIDE},
        "user_data_link": user_data_link_info(),
        "kernel_data": {"path": str(KERNEL_DATA), "exists": KERNEL_DATA.is_dir(),
                        "override": bool(_KERNEL_DATA_ENV)},
        "singleton": singleton_risk(),
        "provider": probe_provider(),
        "dedicated_bridge_status": br_status,
        "dedicated_bridge_kernel": kb,
        "dedicated_bridge_counters": bd.get("bridgeCounters"),
        "dedicated_sidecar": DEDICATED_SIDECAR,
        "kernel_status": http_status("http://127.0.0.1:%d/healthz" % KERNEL_PORT),
        "kernel_session_status": http_status(
            "http://127.0.0.1:%d/session/status" % KERNEL_PORT),
        "reconcile": {"delay_ms": RECONCILE_DELAY_MS,
                      "max_attempts": RECONCILE_MAX_ATTEMPTS,
                      "delay_env": "R17_RECONCILE_DELAY_MS",
                      "attempts_env": "R17_RECONCILE_MAX_ATTEMPTS"},
    }
    return pre


def evaluate(pre):
    """Return ordered blockers [(class, reason)] (first = reported reason)."""
    blockers = []

    def add(cls, reason):
        blockers.append((cls, reason))

    if pre["avail_mb"] < AVAIL_FLOOR_MB:
        add("resource_avail_low", "avail_mb=%d<%d" % (pre["avail_mb"], AVAIL_FLOOR_MB))
    if OFFSET in FORBIDDEN_OFFSETS:
        add("forbidden_offset", "offset %d is forbidden (23407 external owner)" % OFFSET)
    for p in CHECK_PORTS:
        if p in FORBIDDEN_PORTS:
            add("forbidden_port", "port %d is forbidden (read-only external)" % p)
    if not pre["user_data"]["exists"]:
        add("user_data_missing", "userData missing: %s" % USER_DATA)
    if pre["user_data_link"].get("required") and not pre["user_data_link"].get("ok"):
        add("user_data_not_linked", "%s -> %s" % (UD_LINK, USER_DATA))
    if not pre["api_config_cache"].get("ok"):
        add("cache_mismatch", pre["api_config_cache"].get("error")
            or "api cache port != %s" % INST[2])
    if not pre["singleton"].get("ok"):
        add("singleton_lock", "userData shared with live instance(s): %s"
            % pre["singleton"].get("live_conflicts"))
    busy = [c["port"] for c in pre["port_checks"] if c["open"]]
    if busy:
        add("port_occupied", "instance_port_busy: %s" % busy)
    unbindable = [c["port"] for c in pre["port_checks"] if not c["open"] and not c["bindable"]]
    if unbindable:
        add("port_occupied", "instance_port_not_bindable: %s" % unbindable)
    if pre["dedicated_bridge_status"] != 200:
        add("infra_absent", "dedicated_bridge_not_healthy:%d=%s"
            % (DEDICATED_BRIDGE, pre["dedicated_bridge_status"]))
    else:
        kb = pre["dedicated_bridge_kernel"] or {}
        want = "http://127.0.0.1:%d" % KERNEL_PORT
        if (kb.get("backend") != "prokaryon"
                or str(kb.get("base_url")).rstrip("/") != want):
            add("infra_absent", "dedicated_bridge_wrong_kernel:%s"
                % json.dumps(kb, ensure_ascii=False)[:200])
    if pre["kernel_status"] != 200 or pre["kernel_session_status"] != 200:
        add("infra_absent", "isolated_kernel_not_ready:%d=%s/%s" % (
            KERNEL_PORT, pre["kernel_status"], pre["kernel_session_status"]))
    return blockers


# ------------------------------------------------------------------ gate output
def _launch_payload_paths(payload=None):
    """Launch payload output paths (C's per-offset contract + legacy compatibility).

    R17_LAUNCH_JSON (absolute, or relative to ROOT) wins and is the only target.
    Otherwise: gate/launch_dev70_<offset>.json (C contract), gate/launch_dev<offset>.json
    (this launcher's historical name), gate/launch_state_<offset>.json, plus
    gate/launch_dev70.json only for offset 70 (never overwritten by 75/76).
    """
    if _LAUNCH_JSON_ENV:
        p = pathlib.Path(_LAUNCH_JSON_ENV)
        if not p.is_absolute():
            p = ROOT / p
        return [p]
    off = OFFSET
    if isinstance(payload, dict):
        try:
            off = int(payload.get("offset", OFFSET))
        except (TypeError, ValueError):
            off = OFFSET
    paths = [GATE / ("launch_dev70_%d.json" % off),
             GATE / ("launch_dev%d.json" % off),
             GATE / ("launch_state_%d.json" % off)]
    if off == 70:
        paths.append(GATE / "launch_dev70.json")
    return paths


def _preflight_paths():
    return [GATE / ("launch_preflight_%d.json" % OFFSET), GATE / "launch_preflight.json"]


def _blocked_paths():
    return [GATE / "launch_blocked.json", GATE / ("launch_blocked_%d.json" % OFFSET)]


def emit_blocked(reason_class, reason, pre, phase, extra=None):
    payload = {
        "value": "BLOCKED", "verdict": "BLOCKED", "reason_class": reason_class,
        "reason": reason, "phase": phase, "offset": OFFSET, "arm": ARM,
        "instance_tag": INSTANCE_TAG, "instance_ports": list(INST),
        "api_plus_1": API_PLUS1, "dedicated_bridge": DEDICATED_BRIDGE,
        "kernel_port": KERNEL_PORT, "user_data": str(USER_DATA),
        "kernel_data": str(KERNEL_DATA),
        "reconcile": {"delay_ms": RECONCILE_DELAY_MS,
                      "max_attempts": RECONCILE_MAX_ATTEMPTS},
        "pre": pre, "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    if extra:
        payload.update(extra)
    for path in _preflight_paths():
        write_json(path, payload)
    for path in _blocked_paths():
        write_json(path, payload)
    if phase == "launch":
        # run_r17 waits on the launch payload path; a pre-spawn refusal must be
        # visible there (value=BLOCKED), not only in launch_blocked*.json.
        for path in _launch_payload_paths(payload):
            write_json(path, payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2), flush=True)
    raise SystemExit(2)


# ------------------------------------------------------------------------- plan
def plan_payload(mode):
    return {
        "mode": mode,
        "offset": OFFSET, "arm": ARM, "instance_tag": INSTANCE_TAG,
        "ports": {"vite": INST[0], "cdp": INST[1], "api": INST[2],
                  "api_plus_1": API_PLUS1, "bridge": DEDICATED_BRIDGE,
                  "kernel": KERNEL_PORT},
        "check_ports": list(CHECK_PORTS),
        "user_data": str(USER_DATA), "user_data_override": USER_DATA_OVERRIDE,
        "kernel_data": str(KERNEL_DATA), "state_path": str(STATE_PATH),
        "log": str(LOG), "api_cache": {"path": str(_cache_path()), "target_port": INST[2]},
        "reconcile": {"delay_ms": RECONCILE_DELAY_MS,
                      "max_attempts": RECONCILE_MAX_ATTEMPTS,
                      "delay_env": "R17_RECONCILE_DELAY_MS",
                      "attempts_env": "R17_RECONCILE_MAX_ATTEMPTS"},
        "gate_dir": str(GATE),
        "gate_dir_env": _GATE_ENV,
        "launch_json_env": _LAUNCH_JSON_ENV,
        "launch_json_targets": [str(p) for p in _launch_payload_paths()],
        "start_dev_cmd": [sys.executable, START_DEV, "--foreground",
                          "--require-provider", "--no-kill"],
        "creationflags": CREATE_NO_WINDOW, "detached": False,
        "record_only_ports": list(RECORD_ONLY),
        "protected_observe_ports": list(PROTECTED_OBSERVE),
        "forbidden_ports": list(FORBIDDEN_PORTS),
    }


def build_env():
    env = dict(os.environ)
    env["EUREKA_SPECTRUM_OFFSET"] = str(OFFSET)
    env["EUREKA_INSTANCE_TAG"] = INSTANCE_TAG
    env["EUREKA_VITE_PORT"] = str(INST[0])
    env["EUREKA_CDP_PORT"] = str(INST[1])
    env["EUREKA_API_PORT"] = str(INST[2])
    env["EUREKA_BRIDGE_PORT"] = str(DEDICATED_BRIDGE)
    env["EUREKA_BRIDGE_BASE_URL"] = "http://127.0.0.1:%d" % DEDICATED_BRIDGE
    env["EUREKA_BRIDGE_SIDECAR_PATH"] = DEDICATED_SIDECAR
    env["EUREKA_BRIDGE_LOG_DIR"] = str(ARM_ROOT / "bridge_logs")
    env["EUREKA_BRIDGE_BIND_MODE"] = "shared"
    env["EUREKA_KERNEL_BACKEND"] = "prokaryon"
    env["EUREKA_KERNEL_BASE_URL"] = "http://127.0.0.1:%d" % KERNEL_PORT
    env["EUREKA_KERNEL_PORT"] = str(KERNEL_PORT)
    env["EUREKA_PROKARYON_PORT"] = str(KERNEL_PORT)
    env["EUREKA_TRUTH_DB"] = str(KERNEL_DATA / "truth_eureka.db")
    env["EUREKA_PROKARYON_LOG_DIR"] = str(KERNEL_DATA / "logs")
    env["EUREKA_PROKARYON_SIDECAR"] = str(KERNEL_DATA / "logs" / "kernel_r155f.json")
    env["EUREKA_AEP_SETTINGS_PATH"] = str(KERNEL_DATA / "settings.json")
    env["PYTHONPATH"] = str(ROOT / "modules")
    env.pop("PYTHONUTF8", None)
    env["EUREKA_F02_INSTRUMENT"] = "on"
    env["EUREKA_F02R9B_INSTRUMENT"] = "1" if ARM == "storm" else "0"
    env["EUREKA_F02R9B_SEQ"] = "on"
    env["EUREKA_KERNEL_MIRROR_RECONCILE_DELAY_MS"] = str(RECONCILE_DELAY_MS)
    env["EUREKA_KERNEL_MIRROR_RECONCILE_MAX_ATTEMPTS"] = str(RECONCILE_MAX_ATTEMPTS)
    env["EUREKA_KERNEL_MIRROR_HEAL_INTERVAL_MS"] = "3600000"
    env["EUREKA_KERNEL_MIRROR_PAGE_LIMIT"] = "100"
    env["EUREKA_KERNEL_MIRROR_MAX_PAGES"] = "1"
    env["EUREKA_KERNEL_MIRROR_RECONCILE_BUDGET_MS"] = "15000"
    return env


def _log_tail(limit=4000):
    try:
        with open(LOG, "rb") as fh:
            fh.seek(0, os.SEEK_END)
            size = fh.tell()
            fh.seek(max(0, size - limit))
            return fh.read().decode("utf-8", "replace")
    except OSError:
        return ""


_SINGLETON_MARKERS = ("singleton", "single instance", "singleinstance",
                      "error 32", "second-instance", "second instance",
                      "already running")


def _classify_dev_failure(dev_alive, status, ports_open, exit_code):
    if exit_code is not None and not dev_alive:
        tail = _log_tail().lower()
        if any(m in tail for m in _SINGLETON_MARKERS):
            return "singleton_lock"
        return "dev_not_ready"
    if status not in (None, "ready", "degraded"):
        tail = _log_tail().lower()
        if any(m in tail for m in _SINGLETON_MARKERS):
            return "singleton_lock"
    return "dev_not_ready"


# -------------------------------------------------------------------------- main
def main():
    argv = sys.argv[1:]
    dry_run = ("--dry-run" in argv) or (os.environ.get("R17_DRY_RUN") == "1")
    preflight_only = "--preflight-only" in argv
    mode = "dry_run" if dry_run else ("preflight" if preflight_only else "launch")

    plan = plan_payload(mode)
    print(json.dumps({"plan": plan}, ensure_ascii=False, indent=2), flush=True)

    if mode == "dry_run":
        cache = inspect_api_cache(repair=False)
        out = dict(plan)
        out.update({"value": "DRY_RUN", "verdict": "UNDECIDABLE",
                    "reason": "dry_run_no_spawn", "phase": mode,
                    "api_cache_actual": cache,
                    "ts": time.strftime("%Y-%m-%d %H:%M:%S")})
        write_json(GATE / ("launch_plan_%d.json" % OFFSET), out)
        print(json.dumps(out, ensure_ascii=False, indent=2), flush=True)
        return 0

    pre = build_pre(repair_cache=True)

    if mode == "preflight":
        blockers = evaluate(pre)
        if blockers:
            emit_blocked(blockers[0][0], blockers[0][1], pre, mode,
                         extra={"blockers": [{"class": c, "reason": r} for c, r in blockers]})
        out = {"value": "PREFLIGHT_OK", "verdict": "PASS", "phase": mode,
               "offset": OFFSET, "arm": ARM, "instance_tag": INSTANCE_TAG,
               "instance_ports": list(INST), "api_plus_1": API_PLUS1,
               "dedicated_bridge": DEDICATED_BRIDGE, "kernel_port": KERNEL_PORT,
               "user_data": str(USER_DATA), "kernel_data": str(KERNEL_DATA),
               "reconcile": {"delay_ms": RECONCILE_DELAY_MS,
                             "max_attempts": RECONCILE_MAX_ATTEMPTS},
               "pre": pre, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
        for path in _preflight_paths():
            write_json(path, out)
        print(json.dumps(out, ensure_ascii=False, indent=2), flush=True)
        return 0

    # ---- launch: provider is fail-closed BEFORE any spawn -------------------
    provider = pre["provider"]
    if provider.get("status") != "present":
        cls = {"absent": "provider_absent",
               "malformed": "provider_malformed"}.get(provider.get("status"),
                                                       "provider_probe_error")
        emit_blocked(cls, "provider_%s" % provider.get("status"), pre, mode,
                     extra={"provider": provider, "spawned": False})
    # launch requires the instance userData junction (Electron resolves it there)
    link = pre["user_data_link"]
    if not link.get("ok"):
        emit_blocked("user_data_not_linked", "%s -> %s" % (UD_LINK, USER_DATA),
                     pre, mode, extra={"spawned": False})
    blockers = evaluate(pre)
    if blockers:
        emit_blocked(blockers[0][0], blockers[0][1], pre, mode,
                     extra={"blockers": [{"class": c, "reason": r} for c, r in blockers],
                            "spawned": False})

    # ---- spawn foreground supervised start_dev ------------------------------
    env = build_env()
    try:
        (KERNEL_DATA / "logs").mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    start_cmd = [sys.executable, START_DEV, "--foreground",
                 "--require-provider", "--no-kill"]
    proc = spawn_child(start_cmd, env, LOG)
    start_dev_pid = proc.pid
    parent = parent_child(start_dev_pid)

    deadline = time.time() + START_WINDOW_S
    exit_code = None
    post_ports = {}
    state = {}
    while time.time() < deadline:
        rc = proc.poll()
        if rc is not None:
            exit_code = rc
            break
        state = read_json(STATE_PATH, {}) or {}
        post_ports = {str(p): port_open(p) for p in CHECK_PORTS}
        status = state.get("status")
        vite_up = post_ports.get(str(INST[0]))
        api_up = post_ports.get(str(INST[2])) or post_ports.get(str(API_PLUS1))
        if status in ("ready", "degraded") and vite_up and api_up:
            break
        time.sleep(2)

    state = read_json(STATE_PATH, {}) or state
    post_ports = {str(p): port_open(p) for p in CHECK_PORTS}
    dev_pid = (state.get("dev") or {}).get("pid")
    dev_alive = _pid_alive(dev_pid)
    child_alive = proc.poll() is None
    status = state.get("status")
    vite_up = bool(post_ports.get(str(INST[0])))
    api_up = bool(post_ports.get(str(INST[2])) or post_ports.get(str(API_PLUS1)))
    ready = bool(child_alive and status in ("ready", "degraded") and vite_up and api_up)

    verdict = "PASS" if ready else "FAIL"
    value = "READY" if ready else "NOT_READY"
    reason = None if ready else "dev_not_ready"
    reason_class = None
    cleanup = None
    related = sorted(set([start_dev_pid] + ([dev_pid] if isinstance(dev_pid, int) else [])
                         + _descendants(start_dev_pid)))
    if not ready:
        reason_class = _classify_dev_failure(dev_alive, status, post_ports, exit_code)
        reason = "%s (start_dev_exit=%s status=%s vite=%s api=%s)" % (
            reason_class, exit_code, status, vite_up, api_up)
        cleanup = kill_recorded([start_dev_pid, dev_pid])

    owner_map = owners(tuple(CHECK_PORTS))
    out = {
        "value": value, "verdict": verdict, "reason": reason,
        "reason_class": reason_class, "phase": mode,
        "offset": OFFSET, "arm": ARM, "instance_tag": INSTANCE_TAG,
        "instance_ports": list(INST), "api_plus_1": API_PLUS1,
        "dedicated_bridge": DEDICATED_BRIDGE, "kernel_port": KERNEL_PORT,
        "user_data": str(USER_DATA), "user_data_link": link,
        "kernel_data": str(KERNEL_DATA), "state_path": str(STATE_PATH),
        "log": str(LOG),
        "reconcile": {"delay_ms": RECONCILE_DELAY_MS,
                      "max_attempts": RECONCILE_MAX_ATTEMPTS},
        "start_dev_cmd": start_cmd, "creationflags": CREATE_NO_WINDOW,
        "detached": False, "start_dev_pid": start_dev_pid,
        "start_dev_parent": parent, "dev_pid": dev_pid, "dev_alive": dev_alive,
        "start_dev_state": state,
        "instance_port_owners": owner_map,
        "record_only_owners_observed": owners(RECORD_ONLY),
        "protected_owners": owners(tuple(PROTECTED_OBSERVE)
                                   + tuple(FORBIDDEN_PORTS)),
        "forbidden_23407": {"owners": owners((23407,)).get("23407", []),
                            "killed": False},
        "provider": provider, "api_config_cache": pre["api_config_cache"],
        "pre": pre, "post_ports": post_ports,
        "avail_mb_after_wait": avail_mb(), "related_pids": related,
        "cleanup": cleanup, "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    for path in _launch_payload_paths(out):
        write_json(path, out)
    print(json.dumps(out, ensure_ascii=False, indent=2), flush=True)
    return 0 if ready else 3


if __name__ == "__main__":
    raise SystemExit(main())
