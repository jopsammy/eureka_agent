# -*- coding: utf-8 -*-
"""dev-58 PERSIST 启动（阶段 1/2）：默认 prokaryon，detached（适配器 case 树外）。

- 不传 --kernel-backend / --legacy-kernel（默认 prokaryon）。
- DUT（start_dev + electron dev）由中间 launcher 秒退拉成 detached，断开 case 树；
  本脚本只做前置门 + 启动 + 就绪等待 + **IN USE** 登记；**不做任何清理**（PERSIST）。
- stdout/stderr 落 test_reports/dev58_persist_start_dev.log(.stderr.log)，不前台阻塞。
退出码：0=OK / 1=启动失败 / 3=就绪超时 / 4=前置 BLOCKED。
"""

from __future__ import annotations

import argparse
import ctypes
import datetime
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OFFSET = 58
TAG = "dev-58"
VITE, CDP = 5231, 9391
APIS = (23391, 23392)
KERNEL, BRIDGE = 23336, 8770
F4096 = 4096
RECORD_ONLY = (4096, 23333, 5173, 9333)

REGISTRY = os.path.join(ROOT, "test_reports", "instances", "OFFSET_REGISTRY.md")
SIDECAR = os.path.join(ROOT, "test_reports", "logs", "prokaryon_kernel_dev-58.json")
KLOG = os.path.join(ROOT, "test_reports", "logs", "prokaryon_kernel_dev-58.log")
RPORTS = os.path.join(ROOT, "test_reports", "runtime_ports_dev-58.json")
BSIDE = os.path.join(ROOT, "test_reports", "instances", "dev-58", "logs", "bridge_instance.json")
SLOG = os.path.join(ROOT, "test_reports", "start_dev_dev-58.log")
DUT_OUT = os.path.join(ROOT, "test_reports", "dev58_persist_start_dev.log")
DUT_ERR = os.path.join(ROOT, "test_reports", "dev58_persist_start_dev.stderr.log")
PROVIDER_JSON = os.path.join(os.path.expanduser("~"), ".config", "opencode", "opencode.json")
CONTRACT = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "contracts", "provider_contract.json")
SERVER_PY = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "session", "server.py")

NO_WINDOW = 0x08000000
STEP_S, STALL_S = 30.0, 30.0
WAIT_READY_S = 100.0
T0 = time.monotonic()
PROGRESS_PATH = os.environ.get("TEST_WALL_PROGRESS_FILE") or ""


def now():
    return time.monotonic() - T0


def ts():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def emit(level, msg):
    print("[%7.2fs] [%s] %s" % (now(), level, msg), flush=True)


def progress(phase, extra=None):
    p = {"t": round(now(), 3), "phase": phase}
    if extra:
        p.update(extra)
    emit("PROGRESS", json.dumps(p, ensure_ascii=False))
    if PROGRESS_PATH:
        try:
            with open(PROGRESS_PATH, "a", encoding="utf-8") as f:
                f.write("PROGRESS " + json.dumps(p, ensure_ascii=False) + "\n")
        except OSError:
            pass


def write_json(path, obj):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            obj = json.load(f)
        return obj if isinstance(obj, dict) else None
    except (OSError, ValueError):
        return None


class MEM(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


def avail_mb():
    st = MEM()
    st.dwLength = ctypes.sizeof(MEM)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):
        return None
    return st.ullAvailPhys / 1048576.0


def self_rss_mb():
    try:
        import psutil
        return psutil.Process(os.getpid()).memory_info().rss / 1048576.0
    except Exception:  # noqa: BLE001
        return None


def listeners():
    out = {}
    try:
        cp = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,
                            timeout=STEP_S, creationflags=NO_WINDOW)
        text = cp.stdout or ""
    except Exception:  # noqa: BLE001
        text = ""
    for line in text.splitlines():
        parts = line.split()
        if len(parts) < 5 or parts[0].upper() != "TCP" or parts[3].upper() != "LISTENING":
            continue
        try:
            out.setdefault(int(parts[1].rsplit(":", 1)[1]), set()).add(int(parts[4]))
        except (ValueError, IndexError):
            continue
    return {p: sorted(v) for p, v in out.items()}


def pid_alive(pid):
    if not pid:
        return False
    try:
        import psutil
        return psutil.pid_exists(int(pid))
    except Exception:  # noqa: BLE001
        return False


def http_get(url, timeout_s=3.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout_s) as r:
            return {"status": int(r.status), "body": r.read(8192).decode("utf-8", "replace")}
    except urllib.error.HTTPError as exc:
        return {"status": int(exc.code), "body": ""}
    except Exception as exc:  # noqa: BLE001
        return {"status": None, "error": "%s: %s" % (type(exc).__name__, exc), "body": ""}


def mtime(path):
    try:
        return os.path.getmtime(path)
    except OSError:
        return None


def provider_info():
    try:
        with open(PROVIDER_JSON, "r", encoding="utf-8") as f:
            obj = json.load(f)
    except (OSError, ValueError) as exc:
        return {"readable": False, "error": type(exc).__name__, "api_key_present": False,
                "base_url_present": False}
    prov = obj.get("provider") if isinstance(obj, dict) else None
    entry = prov.get("Cherry-deepseek") if isinstance(prov, dict) else None
    opts = entry.get("options") if isinstance(entry, dict) else None
    key = opts.get("apiKey") if isinstance(opts, dict) else None
    base = opts.get("baseURL") if isinstance(opts, dict) else None
    return {"readable": True, "api_key_present": isinstance(key, str) and bool(key.strip()),
            "base_url_present": isinstance(base, str) and bool(base.strip()), "error": None}


LAUNCHER = r'''# -*- coding: utf-8 -*-
import os, subprocess, sys
start_dev, cwd, out_p, err_p, pid_p = sys.argv[1:6]
o = open(out_p, "w", encoding="utf-8")
e = open(err_p, "w", encoding="utf-8")
flags = 0x00000008 | 0x00000200 | 0x08000000
p = subprocess.Popen([sys.executable, start_dev, "--no-kill"], cwd=cwd, env=dict(os.environ),
                     stdin=subprocess.DEVNULL, stdout=o, stderr=e, creationflags=flags)
with open(pid_p, "w", encoding="utf-8") as f:
    f.write(str(p.pid))
o.flush()
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ev = os.path.abspath(ap.parse_args().out_dir)
    os.makedirs(ev, exist_ok=True)
    stamp = os.path.basename(os.path.dirname(ev)) or datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    setup = {"stamp": stamp, "started_at": ts(), "offset": OFFSET, "tag": TAG,
             "mode": "PERSIST (do not clean DUT)", "resolved": {}, "samples_4096": [],
             "steps": []}

    ls = listeners()
    need = [VITE, CDP, KERNEL, BRIDGE, *APIS]
    pf = {"checked_at": ts(),
          "must_free": {str(p): {"free": p not in ls, "owners": ls.get(p, [])} for p in need},
          "port_4096": {"free": F4096 not in ls, "owners": ls.get(F4096, [])},
          "record_only": {str(p): {"listening": p in ls, "owners": ls.get(p, [])}
                          for p in RECORD_ONLY},
          "avail_mb": avail_mb(), "self_rss_mb": self_rss_mb(),
          "provider": provider_info(),
          "files": {"server_py": os.path.isfile(SERVER_PY), "contract": os.path.isfile(CONTRACT)},
          "preexisting": {"sidecar": os.path.isfile(SIDECAR), "kernel_log": os.path.isfile(KLOG),
                          "runtime_ports": os.path.isfile(RPORTS),
                          "bridge_sidecar": os.path.isfile(BSIDE)}}
    setup["samples_4096"].append({"t": round(now(), 3), "tag": "preflight",
                                  "listening": F4096 in ls, "owners": ls.get(F4096, [])})
    reasons = []
    for p, v in pf["must_free"].items():
        if not v["free"]:
            reasons.append("port_%s_occupied" % p)
    if not pf["port_4096"]["free"]:
        reasons.append("port_4096_occupied_foreign")
    if pf["avail_mb"] is None or pf["avail_mb"] < 6144:
        reasons.append("avail_below_6144mb")
    if pf["self_rss_mb"] is not None and pf["self_rss_mb"] > 1024:
        reasons.append("self_rss_above_1gb")
    if not pf["provider"]["api_key_present"]:
        reasons.append("provider_api_key_absent")
    if not pf["provider"]["base_url_present"]:
        reasons.append("provider_base_url_absent")
    if not pf["files"]["server_py"]:
        reasons.append("prokaryon_server_missing")
    if not pf["files"]["contract"]:
        reasons.append("provider_contract_missing")
    pf["reasons"] = reasons
    pf["ok"] = not reasons
    setup["preflight"] = pf
    write_json(os.path.join(ev, "preflight.json"), pf)
    progress("preflight", {"ok": pf["ok"], "reasons": reasons})
    if not pf["ok"]:
        setup.update({"ok": False, "reason": "preflight:" + ",".join(reasons)})
        write_json(os.path.join(ev, "setup.json"), setup)
        return 4

    # IN USE (persist; no RELEASED this round)
    claim = ("| 58 (PERSIST default-prokaryon %s) | dev persistent instance (tag=dev-58; start_dev "
             "default prokaryon, no flags; DUT detached outside adapter case tree) | 独立验证叶 / "
             "主线程后续契约+MDLT 保留实例 | **IN USE (PERSIST)** | %s | - | preflight FREE vite %s / "
             "cdp %s / api %s,%s / kernel %s / bridge %s; 4096 FREE; 23333 untouched; **NOT RELEASED by "
             "design (PERSIST)**; evidence test_reports/startup_prokaryon_default/%s/dev58_persist/** |"
             % (stamp, ts(), VITE, CDP, APIS[0], APIS[1], KERNEL, BRIDGE, stamp))
    with open(REGISTRY, "a", encoding="utf-8") as f:
        f.write("\n" + claim + "\n")
    setup["claim_line"] = claim
    progress("claimed", {"offset": OFFSET, "persist": True})

    launcher_py = os.path.join(ev, "dut_launcher.py")
    with open(launcher_py, "w", encoding="utf-8") as f:
        f.write(LAUNCHER)
    pid_p = os.path.join(ev, "start_dev.pid")
    if os.path.exists(pid_p):
        os.remove(pid_p)
    env = dict(os.environ)
    env["EUREKA_SPECTRUM_OFFSET"] = str(OFFSET)
    env["PYTHONUNBUFFERED"] = "1"
    launched_epoch = time.time()
    try:
        cp = subprocess.run([sys.executable, launcher_py, os.path.join(ROOT, "start_dev.py"), ROOT,
                             DUT_OUT, DUT_ERR, pid_p],
                            capture_output=True, text=True, timeout=STEP_S,
                            creationflags=NO_WINDOW, env=env)
        rc, lerr = cp.returncode, (cp.stderr or "")[:400]
    except Exception as exc:  # noqa: BLE001
        rc, lerr = None, "%s: %s" % (type(exc).__name__, exc)
    spid = None
    end = time.monotonic() + 10.0
    while time.monotonic() < end:
        try:
            spid = int((open(pid_p, "r", encoding="utf-8").read() or "").strip())
            break
        except (OSError, ValueError):
            time.sleep(0.2)
    setup["steps"].append({"step": "launch_dut", "launcher_rc": rc, "launcher_stderr": lerr,
                           "start_dev_pid": spid, "stdout": DUT_OUT, "stderr": DUT_ERR})
    setup["resolved"].update({"start_dev_pid": spid, "launched_epoch": launched_epoch,
                              "launched_at": ts()})
    ls = listeners()
    setup["samples_4096"].append({"t": round(now(), 3), "tag": "after_spawn",
                                  "listening": F4096 in ls, "owners": ls.get(F4096, [])})
    progress("dut_spawned", {"start_dev_pid": spid, "persist": True})
    if not spid:
        setup.update({"ok": False, "reason": "launch_failed", "state": "no_start_dev_pid"})
        write_json(os.path.join(ev, "setup.json"), setup)
        return 1

    # wait kernel healthz (<=100s, stall 30s)
    wait = {"attempts": 0, "last": None, "stall": None}
    lastp = now()
    last_size = os.path.getsize(KLOG) if os.path.isfile(KLOG) else 0
    health = None
    while now() < WAIT_READY_S:
        h = http_get("http://127.0.0.1:%d/healthz" % KERNEL, 3.0)
        wait["attempts"] += 1
        wait["last"] = {"status": h["status"], "error": h.get("error")}
        if h["status"] == 200:
            health = h
            break
        if os.path.isfile(KLOG):
            sz = os.path.getsize(KLOG)
            if sz > last_size:
                last_size, lastp = sz, now()
        if not pid_alive(spid):
            wait["stall"] = "start_dev_exited"
            break
        if now() - lastp > STALL_S:
            wait["stall"] = "stall_no_progress"
            break
        time.sleep(1.0)
    wait["health"] = health
    wait["elapsed_s"] = round(now(), 3)
    setup["resolved"]["kernel_wait"] = wait
    if not health:
        # PERSIST: 不清理 DUT；记录现场
        setup.update({"ok": False, "reason": "kernel_not_ready:%s" % (wait["stall"] or "timeout"),
                      "state": "dut_left_running_by_persist_policy"})
        write_json(os.path.join(ev, "setup.json"), setup)
        return 3

    sc = None
    end = time.monotonic() + 5.0
    while time.monotonic() < end:
        cand = read_json(SIDECAR)
        if cand and (mtime(SIDECAR) or 0) >= launched_epoch - 1.0:
            sc = cand
            break
        time.sleep(0.25)
    setup["resolved"]["kernel_sidecar"] = sc
    setup["resolved"]["kernel_pid"] = (sc or {}).get("pid")
    setup["resolved"]["kernel_owned"] = (sc or {}).get("owned")

    bsc = None
    end = time.monotonic() + 25.0
    while time.monotonic() < end:
        cand = read_json(BSIDE)
        if cand and (mtime(BSIDE) or 0) >= launched_epoch - 1.0:
            bsc = cand
            break
        time.sleep(0.5)
    setup["resolved"]["bridge_sidecar"] = bsc
    setup["resolved"]["bridge_pid"] = (bsc or {}).get("pid")
    ls = listeners()
    setup["samples_4096"].append({"t": round(now(), 3), "tag": "kernel_ready",
                                  "listening": F4096 in ls, "owners": ls.get(F4096, [])})
    setup.update({"ok": True, "reason": None,
                  "healthz": {"status": health["status"], "body": health["body"][:1200]}})
    write_json(os.path.join(ev, "setup.json"), setup)
    progress("setup_ok", {"start_dev_pid": spid,
                          "kernel_pid": setup["resolved"]["kernel_pid"],
                          "bridge_pid": setup["resolved"]["bridge_pid"], "persist": True})
    return 0


if __name__ == "__main__":
    sys.exit(int(main()))
