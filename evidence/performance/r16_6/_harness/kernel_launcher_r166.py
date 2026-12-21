# -*- coding: utf-8 -*-
"""R15.5c isolated test kernel launcher (port 23341) - per-arm kernel-data.

Adapted from test_reports/r15/_harness/e14/kernel_launcher_e14.py (E14 original untouched).

Isolation (write face = test_reports/r16_6/arms/<arm>/kernel-data/**):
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
R166 = ROOT / "test_reports" / "r16_6"


def _arm_from_argv(argv):
    if "--arm" in argv:
        i = argv.index("--arm")
        if i + 1 < len(argv):
            a = argv[i + 1].strip().lower()
            if a in ("clean", "storm", "rep", "micro"):
                return a
    return "clean"


ARM = _arm_from_argv(sys.argv[1:])
ARM_ROOT = R166 / "arms" / ARM
DATA = ARM_ROOT / "kernel-data"
LOGDIR = DATA / "logs"
CFG = DATA / "kernel_config.json"
DB = DATA / "truth_eureka.db"
LOG = LOGDIR / "kernel_r155f.log"
SIDECAR = LOGDIR / "kernel_r155f.json"
PIDFILE = DATA / "kernel_pid.json"
LAUNCH_JSON = ARM_ROOT / "gate" / "kernel_launch.json"

PORT = 23341
OFFSET = 69
NO_WINDOW = 0x08000000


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
               "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
    if extra:
        payload.update(extra)
    write_json(ARM_ROOT / "gate" / "kernel_blocked.json", payload)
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


def stop():
    rec = read_json(PIDFILE, {}) or {}
    pid = rec.get("pid")
    owners = _port_owner_pids(PORT)
    out = {"value": "STOP", "arm": ARM, "recorded": rec, "killed": None,
           "port_owners": owners}
    # SAFETY: only kill the recorded PID when it actually owns OUR kernel port.
    if isinstance(pid, int) and pid > 0 and pid in owners:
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
    write_json(ARM_ROOT / "cleanup_kernel.json", out)
    print(json.dumps(out, ensure_ascii=False, indent=1), flush=True)
    return 0 if out["verdict"] == "PASS" else 1


def status():
    rec = read_json(PIDFILE, {}) or {}
    out = {"value": "STATUS", "arm": ARM, "recorded": rec, "port_open": port_open(PORT),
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

    provider = SD.read_provider_config()
    env = SD.build_prokaryon_kernel_env(
        os.environ.copy(), PORT, str(DB), provider,
        SD.PROKARYON_DEFAULT_CONTRACT, SD.PROKARYON_DEFAULT_MODEL_REF)
    env["EUREKA_AEP_SETTINGS_PATH"] = str(DATA / "settings.json")
    env["EUREKA_PROKARYON_LOG_DIR"] = str(LOGDIR)
    env["EUREKA_PROKARYON_SIDECAR"] = str(SIDECAR)
    env["EUREKA_INSTANCE_TAG"] = "dev-69"
    env["EUREKA_SPECTRUM_OFFSET"] = str(OFFSET)
    env["EUREKA_CDP_PORT"] = "9402"

    cfg = {"host": "127.0.0.1", "port": PORT, "db_path": str(DB),
           "instance_id": "kernel-r166-%s" % ARM, "instance_offset": OFFSET,
           "cdp_port": 9402, "kernel_port": PORT}
    write_json(CFG, cfg)

    startup = None
    if os.name == "nt":
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 0

    def spawn_fn():
        log_handle = open(LOG, "a", encoding="utf-8", errors="replace")
        try:
            return subprocess.Popen(
                [sys.executable, SD.PROKARYON_SERVER, "--host", "127.0.0.1",
                 "--port", str(PORT), "--config", str(CFG)],
                cwd=SD.PROKARYON_DIR, env=env, stdout=log_handle,
                stderr=subprocess.STDOUT, creationflags=NO_WINDOW, startupinfo=startup)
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
           "kernel": rec, "healthz": hz, "session_status": ss,
           "provider_key_injected": True, "key_persisted": False,
           "isolation_root": str(DATA),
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
