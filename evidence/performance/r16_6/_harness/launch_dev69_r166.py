# -*- coding: utf-8 -*-
"""R15.5f dev-69 launcher (offset 69: vite 5242 / cdp 9402 / api 23402).

Adapted from test_reports/r15/_harness/e14/launch_dev64_e14.py (E14 original untouched).

Topology (hard boundary):
  * dev-69 instance ports 5242/9402/23402 (+api+1 23403) -- started here, killed by run_r166 cleanup
    (own PID tree only; never by name).
  * DEDICATED bridge 8780 (started by run_r166) -> ISOLATED test kernel 23341.
  * record-only read-only attach: shared bridge 8770 / shared kernel 23336 / human Cherry
    23333 / legacy 4096. This launcher never talks to them, never restarts them.

A/B integrity gate (BLOCKED, exit 2):
  * instances/dev-69/userData must resolve to test_reports/r16_6/arms/<arm>/userData;
  * avail >= 6144MB; instance ports free; dedicated bridge healthy and pointed at 23341;
  * isolated kernel 23341 healthy.

Arm env (frozen by CONTRACT.md):
  clean : EUREKA_F02R9B_INSTRUMENT=0
  storm : EUREKA_F02R9B_INSTRUMENT=1
  both  : EUREKA_F02_INSTRUMENT=on (renderer marks must stay available)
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
R166 = ROOT / "test_reports" / "r16_6"


def _arm_from_argv(argv):
    if "--arm" in argv:
        i = argv.index("--arm")
        if i + 1 < len(argv):
            a = argv[i + 1].strip().lower()
            if a in ("clean", "storm", "rep", "micro"):
                return a
    raise SystemExit("--arm clean|storm|rep|micro required")


ARM = _arm_from_argv(sys.argv[1:])
ARM_ROOT = R166 / "arms" / ARM
LOG = ARM_ROOT / "logs" / "dev69_stdout.log"
OFFSET = "69"
INST = (5242, 9402, 23402)
DEDICATED_BRIDGE = 8780
KERNEL_PORT = 23341
RECORD_ONLY = (8770, 23336, 23333, 4096)
ALLP = INST + (DEDICATED_BRIDGE, KERNEL_PORT) + RECORD_ONLY
AVAIL_FLOOR_MB = 6144
START_WINDOW_S = 240
DETACHED = 0x00000008
CREATE_NO_WINDOW = 0x08000000
START_DEV = str(ROOT / "start_dev.py")
PROJECT_ROOT = str(ROOT)
DEDICATED_SIDECAR = str(ROOT / "test_reports" / "instances" / "dev-69" / "logs" / "bridge_instance.json")
KERNEL_DATA = str(ARM_ROOT / "kernel-data")
UD_LINK = ROOT / "test_reports" / "instances" / "dev-69" / "userData"
UD_EXPECT = ARM_ROOT / "userData"


def avail_mb():
    return int(psutil.virtual_memory().available / (1024 * 1024))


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
    for c in psutil.net_connections(kind="inet"):
        if c.laddr and c.laddr.port in ports and c.status == psutil.CONN_LISTEN:
            try:
                proc = psutil.Process(c.pid)
                out.setdefault(str(c.laddr.port), []).append({"pid": c.pid, "name": proc.name()})
            except Exception:  # noqa: BLE001
                out.setdefault(str(c.laddr.port), []).append({"pid": c.pid, "name": "?"})
    for k in list(out):
        seen = {}
        for row in out[k]:
            seen[row["pid"]] = row
        out[k] = sorted(seen.values(), key=lambda r: r["pid"])
    return out


def user_data_link_ok():
    try:
        return (os.path.normcase(os.path.realpath(str(UD_LINK)))
                == os.path.normcase(os.path.realpath(str(UD_EXPECT))))
    except OSError:
        return False


def blocked(reason, extra=None):
    payload = {"value": "BLOCKED", "reason": reason, "offset": OFFSET, "arm": ARM,
               "instance_ports": list(INST), "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    if extra:
        payload.update(extra)
    try:
        (ARM_ROOT / "gate").mkdir(parents=True, exist_ok=True)
        (ARM_ROOT / "gate" / "launch_blocked.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass
    print(json.dumps(payload, ensure_ascii=False, indent=2), flush=True)
    raise SystemExit(2)


def gate():
    br_status, br_body = http_json("http://127.0.0.1:%d/healthz" % DEDICATED_BRIDGE)
    _bd = (br_body or {}).get("data") if isinstance(br_body, dict) else {}
    _bd = _bd if isinstance(_bd, dict) else {}
    kb = _bd.get("kernel_backend") or {}
    open_now = {str(p): port_open(p) for p in ALLP}
    api_cache = UD_EXPECT / "api-server-config-cache.json"
    api_cache_port = None
    try:
        api_cache_port = json.loads(api_cache.read_text(encoding="utf-8")).get("port")
    except Exception:  # noqa: BLE001
        api_cache_port = None
    pre = {"arm": ARM, "avail_mb": avail_mb(),
           "api_config_cache": {"path": str(api_cache), "port": api_cache_port,
                                "expected": INST[2],
                                "ok": api_cache_port == INST[2]},
           "ports": open_now,
           "instance_ports_bindable": {
               str(p): (True if open_now[str(p)] else port_bindable(p)) for p in INST},
           "owners": owners(ALLP),
           "user_data_link": {"link": str(UD_LINK), "expect": str(UD_EXPECT),
                              "ok": user_data_link_ok()},
           "dedicated_bridge_status": br_status,
           "dedicated_bridge_kernel": kb,
           "dedicated_bridge_counters": _bd.get("bridgeCounters"),
           "dedicated_sidecar": DEDICATED_SIDECAR,
           "kernel_23341_status": http_status("http://127.0.0.1:%d/healthz" % KERNEL_PORT),
           "kernel_23341_session_status": http_status("http://127.0.0.1:%d/session/status" % KERNEL_PORT)}
    if pre["avail_mb"] < AVAIL_FLOOR_MB:
        blocked("resource_avail_low: avail_mb=%d < %d" % (pre["avail_mb"], AVAIL_FLOOR_MB), {"pre": pre})
    if not pre["user_data_link"]["ok"]:
        blocked("user_data_not_linked_to_arm:%s -> %s" % (UD_LINK, UD_EXPECT), {"pre": pre})
    if not pre["api_config_cache"]["ok"]:
        blocked("api_config_cache_port_mismatch:%s!=%s (run --provision first)"
                % (api_cache_port, INST[2]), {"pre": pre})
    busy = [p for p in INST if pre["ports"][str(p)]]
    if busy:
        blocked("instance_port_busy: %s" % busy, {"pre": pre})
    unbindable = [p for p, ok in pre["instance_ports_bindable"].items() if not ok]
    if unbindable:
        blocked("instance_port_not_bindable: %s (third-party Bound hold; not ours)" % unbindable,
                {"pre": pre})
    if pre["dedicated_bridge_status"] != 200:
        blocked("dedicated_bridge_not_healthy:8780=%s" % pre["dedicated_bridge_status"], {"pre": pre})
    if (kb.get("backend") != "prokaryon"
            or str(kb.get("base_url")).rstrip("/") != "http://127.0.0.1:%d" % KERNEL_PORT):
        blocked("dedicated_bridge_wrong_kernel:%s" % json.dumps(kb, ensure_ascii=False)[:200],
                {"pre": pre})
    if pre["kernel_23341_status"] != 200 or pre["kernel_23341_session_status"] != 200:
        blocked("isolated_kernel_not_ready:23341=%s/%s" % (
            pre["kernel_23341_status"], pre["kernel_23341_session_status"]), {"pre": pre})
    return pre


def main():
    preflight_only = "--preflight-only" in sys.argv[1:]
    pre = gate()
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    (ARM_ROOT / "gate").mkdir(parents=True, exist_ok=True)
    if preflight_only:
        out = {"value": "PREFLIGHT_OK", "offset": OFFSET, "arm": ARM,
               "instance_ports": list(INST), "dedicated_bridge": DEDICATED_BRIDGE,
               "kernel_port": KERNEL_PORT, "record_only_ports": list(RECORD_ONLY),
               "pre": pre, "ts": ts}
        (ARM_ROOT / "gate" / "launch_preflight.json").write_text(
            json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(out, ensure_ascii=False, indent=2), flush=True)
        return 0

    env = dict(os.environ)
    env["EUREKA_SPECTRUM_OFFSET"] = OFFSET
    # 2026-11-18 (CONTRACT §4, plan A): offset-68 vite slot 5238 is held Bound by a
    # third-party service (EACCES 10013). `_rp.base('vite')` honours env-first, so only
    # the vite port moves; cdp/api/kernel/bridge/tag/offset stay frozen.
    env["EUREKA_VITE_PORT"] = str(INST[0])
    env["EUREKA_INSTANCE_TAG"] = "dev-69"
    env["EUREKA_BRIDGE_PORT"] = str(DEDICATED_BRIDGE)
    env["EUREKA_BRIDGE_BASE_URL"] = "http://127.0.0.1:%d" % DEDICATED_BRIDGE
    env["EUREKA_BRIDGE_SIDECAR_PATH"] = DEDICATED_SIDECAR
    env["EUREKA_BRIDGE_LOG_DIR"] = str(ARM_ROOT / "bridge_logs")
    env["EUREKA_BRIDGE_BIND_MODE"] = "shared"
    env["EUREKA_KERNEL_BACKEND"] = "prokaryon"
    env["EUREKA_KERNEL_BASE_URL"] = "http://127.0.0.1:%d" % KERNEL_PORT
    env["EUREKA_KERNEL_PORT"] = str(KERNEL_PORT)
    env["EUREKA_PROKARYON_PORT"] = str(KERNEL_PORT)
    env["EUREKA_TRUTH_DB"] = os.path.join(KERNEL_DATA, "truth_eureka.db")
    env["EUREKA_PROKARYON_LOG_DIR"] = os.path.join(KERNEL_DATA, "logs")
    env["EUREKA_PROKARYON_SIDECAR"] = os.path.join(KERNEL_DATA, "logs", "kernel_r155f.json")
    env["EUREKA_AEP_SETTINGS_PATH"] = os.path.join(KERNEL_DATA, "settings.json")
    env["PYTHONPATH"] = str(ROOT / "modules")
    env.pop("PYTHONUTF8", None)
    # frozen A/B env: ONLY F02R9B flips; every other E14 flag is preserved.
    env["EUREKA_F02_INSTRUMENT"] = "on"
    env["EUREKA_F02R9B_INSTRUMENT"] = "1" if ARM == "storm" else "0"
    env["EUREKA_F02R9B_SEQ"] = "on"
    env["EUREKA_KERNEL_MIRROR_RECONCILE_DELAY_MS"] = "3600000"
    env["EUREKA_KERNEL_MIRROR_RECONCILE_MAX_ATTEMPTS"] = "0"
    env["EUREKA_KERNEL_MIRROR_HEAL_INTERVAL_MS"] = "3600000"
    env["EUREKA_KERNEL_MIRROR_PAGE_LIMIT"] = "100"
    env["EUREKA_KERNEL_MIRROR_MAX_PAGES"] = "1"
    env["EUREKA_KERNEL_MIRROR_RECONCILE_BUDGET_MS"] = "15000"

    LOG.parent.mkdir(parents=True, exist_ok=True)
    (ARM_ROOT / "bridge_logs").mkdir(parents=True, exist_ok=True)
    logf = open(LOG, "ab", buffering=0)
    p = subprocess.Popen([sys.executable, START_DEV, "--no-kill"],
                         cwd=PROJECT_ROOT, env=env, stdout=logf, stderr=subprocess.STDOUT,
                         creationflags=DETACHED | CREATE_NO_WINDOW)

    deadline = time.time() + START_WINDOW_S
    states = {}
    while time.time() < deadline:
        states = {str(pp): port_open(pp) for pp in INST}
        if all(states.get(str(pp)) for pp in INST):
            break
        time.sleep(3)

    children = []
    try:
        children = [c.pid for c in psutil.Process(p.pid).children(recursive=True)]
    except Exception:  # noqa: BLE001
        pass

    related = set(children) | ({p.pid} if p.pid else set())
    instance_port_owners = {}
    listening = {}
    for c in psutil.net_connections(kind="inet"):
        if c.laddr and c.status == psutil.CONN_LISTEN:
            listening.setdefault(c.laddr.port, set()).add(c.pid)
    for pp in INST:
        pids = sorted(list(listening.get(pp) or []))
        instance_port_owners[str(pp)] = pids
        related.update(pids)
    record_owners = {str(pp): sorted(listening.get(pp) or []) for pp in RECORD_ONLY}

    ready = all(states.get(str(pp)) for pp in INST)
    br_status, br_body = http_json("http://127.0.0.1:%d/healthz" % DEDICATED_BRIDGE)
    out = {"value": "READY" if ready else "NOT_READY", "offset": OFFSET, "arm": ARM,
           "instance_ports": list(INST), "dedicated_bridge": DEDICATED_BRIDGE,
           "kernel_port": KERNEL_PORT, "dedicated_sidecar": DEDICATED_SIDECAR,
           "record_only_ports": list(RECORD_ONLY),
           "user_data_link": pre.get("user_data_link"),
           "launcher_pid": p.pid, "launcher_children": children,
           "related_pids": sorted(related),
           "instance_port_owners": instance_port_owners,
           "record_only_owners_observed": record_owners,
           "dedicated_bridge_status_after": br_status,
           "dedicated_bridge_counters_after": (((br_body or {}).get("data") or {}).get("bridgeCounters")),
           "dedicated_bridge_kernel_after": (((br_body or {}).get("data") or {}).get("kernel_backend")),
           "kernel_23341_status_after": http_status("http://127.0.0.1:%d/healthz" % KERNEL_PORT),
           "f02r9b_instrument": env["EUREKA_F02R9B_INSTRUMENT"],
           "pre": pre, "post_ports": states, "post_owners": owners(ALLP),
           "avail_mb_after_wait": avail_mb(), "log": str(LOG), "ts": ts,
           "start_window_s": START_WINDOW_S}
    (ARM_ROOT / "gate" / "launch_dev69.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2), flush=True)
    if not ready:
        print(json.dumps({"value": "START_TIMEOUT",
                          "reason": "dev-69 not ready within %ds" % START_WINDOW_S,
                          "post_ports": states}, ensure_ascii=False), flush=True)
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
