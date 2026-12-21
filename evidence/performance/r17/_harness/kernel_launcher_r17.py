# -*- coding: utf-8 -*-
"""R15.5c isolated test kernel launcher (port 23342) - per-arm kernel-data.

Adapted from test_reports/r15/_harness/e14/kernel_launcher_e14.py (E14 original untouched).

Isolation (write face = test_reports/r17/arms/<arm>/kernel-data/**):
  * truth DB      -> kernel-data/truth_eureka.db
  * settings.json -> kernel-data/settings.json   (EUREKA_AEP_SETTINGS_PATH)
  * kernel log    -> kernel-data/logs/kernel_r155f.log
  * kernel sidecar-> kernel-data/logs/kernel_r155f.json
  * launch config -> kernel-data/kernel_config.json  (passed via --config)
  * launch json   -> arms/<arm>/gate/kernel_launch.json

Hard boundary: never starts/stops/restarts shared bridge 8770, shared kernel 23336,
human Cherry 23333. Only the PID recorded by this launcher is ever killed.

CLI:
  --arm clean|storm|rep|micro  (required for start/stop; default clean)
  (default)    start kernel, wait /healthz 200, write launch json
  --status     read-only
  --stop       kill the exact recorded PID tree (taskkill /PID <pid> /T /F)
exit: 0 ok, 2 BLOCKED, 3 start timeout
"""
import json
import os
import pathlib
import socket
import subprocess
import sys
import time
import urllib.request

ROOT = pathlib.Path(r"D:\eureka_agent")
sys.path.insert(0, str(ROOT))
import start_dev as SD  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
R17 = ROOT / "test_reports" / "r17"


def _arm_from_argv(argv):
    if "--arm" in argv:
        i = argv.index("--arm")
        if i + 1 < len(argv):
            a = argv[i + 1].strip().lower()
            if a in ("clean", "storm", "rep", "micro"):
                return a
    return "clean"


ARM = _arm_from_argv(sys.argv[1:])
ARM_ROOT = R17 / "arms" / ARM
OFFSET = int(os.environ.get("R17_OFFSET", "70"))


def _kernel_data_dir():
    """Canonical per-offset kernel-data (contract V2 §4.2); env override wins."""
    override = (os.environ.get("R17_KERNEL_DATA") or "").strip()
    if override:
        return pathlib.Path(override)
    return ARM_ROOT / ("kernel-data-%d" % OFFSET)


DATA = _kernel_data_dir()
LOGDIR = DATA / "logs"
# every mutable artifact carries the offset so 75/76 can never overwrite each other
CFG = DATA / ("kernel_config_%d.json" % OFFSET)
DB = DATA / "truth_eureka.db"
LOG = LOGDIR / ("kernel_r155f_%d.log" % OFFSET)
SIDECAR = LOGDIR / ("kernel_r155f_%d.json" % OFFSET)
PIDFILE = DATA / ("kernel_pid_%d.json" % OFFSET)
LAUNCH_JSON = ARM_ROOT / "gate" / ("kernel_launch_%d.json" % OFFSET)
BLOCKED_JSON = ARM_ROOT / "gate" / ("kernel_blocked_%d.json" % OFFSET)
CLEANUP_JSON = ARM_ROOT / ("cleanup_kernel_%d.json" % OFFSET)

PORT = int(os.environ.get("R17_KERNEL_PORT", "23342"))
CDP_PORT = int(os.environ.get("R17_CDP_PORT", str(9333 + OFFSET)))
INSTANCE_TAG = os.environ.get("R17_INSTANCE_TAG", "dev-%d" % OFFSET)
NO_WINDOW = 0x08000000


def provider_presentation(provider):
    """Honest provider surface: never claim a key was injected when it was not."""
    present = bool(provider and provider.get("api_key"))
    return {
        "provider_key_injected": present,
        "provider_status": "present" if present else "absent",
        "provider_source": "start_dev.read_provider_config" if present else "none",
    }

# R17-A W7 (A2-4): sampling-window widening for the ISOLATED test kernel only.
# All knobs already exist in the source; this is env injection, not a source change.
# Window values are evidence-bearing: they are written into kernel_config.json AND
# read back from the live process env (window_readback).
# F701-a (human ruling 2026-11-21): tool-scheduling has NO fixed caps. Never inject
# EUREKA_TASK_MAX_DEPTH / EUREKA_MAX_TOOL_ROUNDS / EUREKA_MAX_MODEL_CALLS (code default = None).
WINDOW_ENV = {
    "EUREKA_LEASE_TTL_MS": "180000",   # default 30000; >30s structural lease readback
}
WINDOW_CFG = {
    "lease_ttl_ms": 180000,
}


def http_status(url, timeout=4.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return int(resp.status)
    except Exception as exc:  # noqa: BLE001
        return "ERR:%s" % type(exc).__name__


def port_open(port):
    s = socket.socket()
    s.settimeout(0.5)
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()


def write_json(path, payload):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = str(path) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1, default=str)
    os.replace(tmp, str(path))


def read_json(path, default=None):
    try:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def blocked(reason, extra=None):
    payload = {"value": "BLOCKED", "reason": reason, "port": PORT, "arm": ARM,
               "offset": OFFSET, "instance_tag": INSTANCE_TAG,
               "kernel_data": str(DATA),
               "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
    if extra:
        payload.update(extra)
    write_json(BLOCKED_JSON, payload)
    print(json.dumps(payload, ensure_ascii=False, indent=1), flush=True)
    raise SystemExit(2)


def _port_owner_pids(port):
    try:
        import psutil
        return sorted({c.pid for c in psutil.net_connections(kind="inet")
                       if c.laddr and c.laddr.port == port
                       and c.status == psutil.CONN_LISTEN and c.pid})
    except Exception:  # noqa: BLE001
        return []


def _pid_cmdline(pid):
    try:
        import psutil
        return " ".join(psutil.Process(int(pid)).cmdline())
    except Exception:  # noqa: BLE001
        return ""


def stop():
    rec = read_json(PIDFILE, {}) or {}
    pid = rec.get("pid")
    owners = _port_owner_pids(PORT)
    out = {"value": "STOP", "arm": ARM, "offset": OFFSET, "recorded": rec,
           "killed": None, "port_owners": owners}
    # SAFETY: only kill the recorded PID when it owns OUR kernel port, or when it is
    # our own still-starting kernel process (exact recorded PID + our --config path).
    _our_cfg = str(CFG) in _pid_cmdline(pid) if isinstance(pid, int) else False
    if isinstance(pid, int) and pid > 0 and (pid in owners or (_our_cfg and rec.get("status") == "starting")):
        try:
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"],
                           capture_output=True, timeout=20, creationflags=NO_WINDOW)
            out["killed"] = "taskkill:/T:/F"
        except Exception as exc:  # noqa: BLE001
            out["killed"] = "error:%s" % str(exc)[:120]
    elif isinstance(pid, int) and pid > 0:
        out["skipped"] = "recorded_pid_not_owner_of_%d (owners=%s) - refusing stale kill" % (
            PORT, owners)
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline and port_open(PORT):
        time.sleep(0.25)
    out["port_free"] = not port_open(PORT)
    out["ts"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    out["verdict"] = "PASS" if out["port_free"] else "FAIL"
    write_json(CLEANUP_JSON, out)
    print(json.dumps(out, ensure_ascii=False, indent=1), flush=True)
    return 0 if out["verdict"] == "PASS" else 1


def status():
    rec = read_json(PIDFILE, {}) or {}
    out = {"value": "STATUS", "arm": ARM, "offset": OFFSET, "recorded": rec,
           "kernel_data": str(DATA), "port_open": port_open(PORT),
           "healthz": http_status("http://127.0.0.1:%d/healthz" % PORT),
           "session_status": http_status("http://127.0.0.1:%d/session/status" % PORT)}
    print(json.dumps(out, ensure_ascii=False, indent=1), flush=True)
    return 0


def start():
    if port_open(PORT):
        # health 200 still counts as foreign reuse -> fail-loud (never hijack).
        blocked("kernel_port_busy_foreign",
                {"healthz": http_status("http://127.0.0.1:%d/healthz" % PORT)})
    if not DB.parent.exists():
        DB.parent.mkdir(parents=True, exist_ok=True)
    LOGDIR.mkdir(parents=True, exist_ok=True)

    try:
        provider = SD.read_provider_config()
    except SD.ProviderCredentialAbsent:
        # Empty key is a known, honest state: start the health-only kernel, but never
        # present a fabricated key. start_dev.build_prokaryon_kernel_env sets
        # EUREKA_PROVIDER_ABSENT=1 and strips DEEPSEEK_API_KEY when provider is None.
        provider = None
    except SD.ProviderConfigError as exc:
        blocked("provider_config_invalid:%s" % type(exc).__name__,
                {"provider_status": "config_invalid", "provider_key_injected": False})
        raise
    if provider and not provider.get("api_key"):
        provider = None
    env = SD.build_prokaryon_kernel_env(
        os.environ.copy(), PORT, str(DB), provider,
        SD.PROKARYON_DEFAULT_CONTRACT, SD.PROKARYON_DEFAULT_MODEL_REF)
    if provider is None:
        env["EUREKA_PROVIDER_ABSENT"] = "1"
        env.pop("DEEPSEEK_API_KEY", None)
    env["R17_OFFSET"] = str(OFFSET)
    env["R17_KERNEL_DATA"] = str(DATA)
    env["EUREKA_AEP_SETTINGS_PATH"] = str(DATA / "settings.json")
    env["EUREKA_PROKARYON_LOG_DIR"] = str(LOGDIR)
    env["EUREKA_PROKARYON_SIDECAR"] = str(SIDECAR)
    env["EUREKA_INSTANCE_TAG"] = INSTANCE_TAG
    env["EUREKA_SPECTRUM_OFFSET"] = str(OFFSET)
    env["EUREKA_CDP_PORT"] = str(CDP_PORT)
    env.update(WINDOW_ENV)  # A2-4: isolated-kernel sampling-window widening

    cfg = {"host": "127.0.0.1", "port": PORT, "db_path": str(DB),
           "instance_id": "kernel-r17-%s" % ARM, "instance_offset": OFFSET,
           "cdp_port": CDP_PORT, "kernel_port": PORT}
    cfg.update(WINDOW_CFG)  # same values via the --config path (ExecConfig)
    write_json(CFG, cfg)

    startup = None
    if os.name == "nt":
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 0

    def spawn_fn():
        log_handle = open(LOG, "a", encoding="utf-8", errors="replace")
        try:
            proc = subprocess.Popen(
                [sys.executable, SD.PROKARYON_SERVER, "--host", "127.0.0.1",
                 "--port", str(PORT), "--config", str(CFG), "--db", str(DB)],
                cwd=SD.PROKARYON_DIR, env=env, stdout=log_handle,
                stderr=subprocess.STDOUT, creationflags=NO_WINDOW, startupinfo=startup)
            # record the exact PID before the health wait, so a start timeout can still
            # be cleaned up by --stop without any name/port-wide kill.
            write_json(PIDFILE, {"pid": proc.pid, "port": PORT, "arm": ARM,
                                 "offset": OFFSET, "status": "starting",
                                 "cfg": str(CFG), "kernel_data": str(DATA)})
            return proc
        finally:
            log_handle.close()

    payload = SD.ensure_prokaryon_kernel(
        env, PORT, str(DB), str(LOG), str(SIDECAR), spawn_fn=spawn_fn,
        deadline_s=90.0, stall_s=30.0)
    rec = {"pid": payload.get("pid"), "port": PORT, "owned": payload.get("owned"),
           "arm": ARM, "truth_db": str(DB), "cfg": str(CFG), "log": str(LOG),
           "sidecar": str(SIDECAR), "settings": str(DATA / "settings.json"),
           "startedAt": payload.get("startedAt")}
    write_json(PIDFILE, rec)

    hz = http_status("http://127.0.0.1:%d/healthz" % PORT, timeout=6)
    ss = http_status("http://127.0.0.1:%d/session/status" % PORT, timeout=6)
    out = {"value": "READY" if (hz == 200 and ss == 200) else "NOT_READY", "arm": ARM,
           "offset": OFFSET, "instance_tag": INSTANCE_TAG,
           "kernel": rec, "healthz": hz, "session_status": ss,
           **provider_presentation(provider),
           "provider_absent_env": env.get("EUREKA_PROVIDER_ABSENT"),
           "key_persisted": False,
           "isolation_root": str(DATA),
           "kernel_data": str(DATA), "config": str(CFG), "pidfile": str(PIDFILE),
           "window_env": dict(WINDOW_ENV), "window_cfg": dict(WINDOW_CFG),
           "window_env_source": "env + --config (isolated test kernel only; no source change)",
           "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
    write_json(LAUNCH_JSON, out)
    print(json.dumps(out, ensure_ascii=False, indent=1), flush=True)
    return 0 if out["value"] == "READY" else 3


def main():
    argv = sys.argv[1:]
    if "--stop" in argv:
        return stop()
    if "--status" in argv:
        return status()
    return start()


if __name__ == "__main__":
    raise SystemExit(main())
