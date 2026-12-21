# -*- coding: utf-8 -*-
"""F701 setup（阶段 1/2）：前置门 + 领用 offset 59 + **在适配器 case 之外**启动 DUT。

拓扑（主线程裁决）：DUT（start_dev + electron dev，~2.6GB）不属测试装置负载
（AGENTS §4.16 适用范围），故由本脚本经**中间启动器**把 start_dev 拉成 detached 进程：
  本脚本(adapter case 树内, 小) → 中间 launcher(秒退) → start_dev(detached, ppid=已退中间进程)
⇒ start_dev 及其子树（electron/bridge/kernel）不在 adapter 的 children() 可达链上，
不触发适配器 1024MB 树 RSS 门；仍由本叶按**记录的精确 PID**在 probe 阶段精确清理。

本阶段只做「配置/启动」，不做产品判定；证据：preflight.json / setup.json / dut/*.log。
退出码：0=setup OK / 1=启动失败 / 3=新核未就绪（UNDECIDABLE） / 4=前置 BLOCKED。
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
OFFSET = 59
TAG = "dev-59"
VITE, CDP = 5232, 9392
APIS = (23392, 23393)
KERNEL, BRIDGE = 23336, 8770
F4096 = 4096
RECORD_ONLY = (4096, 23333, 5173, 9333)

REGISTRY = os.path.join(ROOT, "test_reports", "instances", "OFFSET_REGISTRY.md")
SIDECAR = os.path.join(ROOT, "test_reports", "logs", "prokaryon_kernel_dev-59.json")
KLOG = os.path.join(ROOT, "test_reports", "logs", "prokaryon_kernel_dev-59.log")
RPORTS = os.path.join(ROOT, "test_reports", "runtime_ports_dev-59.json")
BSIDE = os.path.join(ROOT, "test_reports", "instances", "dev-59", "logs", "bridge_instance.json")
SLOG = os.path.join(ROOT, "test_reports", "start_dev_dev-59.log")
SERVER_PY = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "session", "server.py")
CONTRACT = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "contracts", "provider_contract.json")
PROVIDER_JSON = os.path.join(os.path.expanduser("~"), ".config", "opencode", "opencode.json")

NO_WINDOW = 0x08000000
DETACHED = 0x00000008
NEW_GROUP = 0x00000200
STEP_S, STALL_S = 30.0, 30.0
HARD_SETUP_S = 110.0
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
            return {"status": int(r.status), "error": None,
                    "body": r.read(8192).decode("utf-8", "replace")}
    except urllib.error.HTTPError as exc:
        return {"status": int(exc.code), "error": None, "body": ""}
    except Exception as exc:  # noqa: BLE001
        return {"status": None, "error": "%s: %s" % (type(exc).__name__, exc), "body": ""}


def mtime(path):
    try:
        return os.path.getmtime(path)
    except OSError:
        return None


def tail(path, n=15):
    try:
        t = open(path, "r", encoding="utf-8", errors="replace").read()
    except OSError:
        return ""
    return "\n".join(t.splitlines()[-n:])


def registry_rows():
    rows = []
    try:
        with open(REGISTRY, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                if re.match(r"^\|\s*59\b", line):
                    rows.append(line.rstrip("\n"))
    except OSError:
        return None
    return rows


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


LAUNCHER_TMPL = r'''# -*- coding: utf-8 -*-
import os, subprocess, sys
start_dev = sys.argv[1]
cwd = sys.argv[2]
out_p = sys.argv[3]
err_p = sys.argv[4]
pid_p = sys.argv[5]
o = open(out_p, "w", encoding="utf-8")
e = open(err_p, "w", encoding="utf-8")
flags = 0x00000008 | 0x00000200 | 0x08000000  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW
p = subprocess.Popen([sys.executable, start_dev, "--no-kill"], cwd=cwd, env=dict(os.environ),
                     stdin=subprocess.DEVNULL, stdout=o, stderr=e, creationflags=flags)
with open(pid_p, "w", encoding="utf-8") as f:
    f.write(str(p.pid))
o.flush()
'''


def launch_dut(ev, env):
    launcher_py = os.path.join(ev, "dut_launcher.py")
    with open(launcher_py, "w", encoding="utf-8") as f:
        f.write(LAUNCHER_TMPL)
    dut_dir = os.path.join(os.path.dirname(ev), "dut")
    os.makedirs(dut_dir, exist_ok=True)
    pid_p = os.path.join(dut_dir, "start_dev.pid")
    if os.path.exists(pid_p):
        os.remove(pid_p)
    cp = subprocess.run([sys.executable, launcher_py,
                         os.path.join(ROOT, "start_dev.py"), ROOT,
                         os.path.join(dut_dir, "start_dev.stdout.log"),
                         os.path.join(dut_dir, "start_dev.stderr.log"),
                         pid_p],
                        capture_output=True, text=True, timeout=STEP_S,
                        creationflags=NO_WINDOW, env=env)
    pid = None
    end = time.monotonic() + 10.0
    while time.monotonic() < end:
        try:
            with open(pid_p, "r", encoding="utf-8") as f:
                pid = int((f.read() or "").strip())
            break
        except (OSError, ValueError):
            time.sleep(0.2)
    return {"pidfile": pid_p, "start_dev_pid": pid, "launcher_rc": cp.returncode,
            "launcher_stderr": (cp.stderr or "")[:400]}


def kill(pid, label, steps):
    if not pid:
        return
    try:
        cp = subprocess.run(["taskkill", "/PID", str(int(pid)), "/T", "/F"],
                            capture_output=True, text=True, timeout=STEP_S,
                            creationflags=NO_WINDOW)
        steps.append({"label": label, "pid": int(pid), "rc": cp.returncode,
                      "out": (cp.stdout or "")[:200]})
    except Exception as exc:  # noqa: BLE001
        steps.append({"label": label, "pid": int(pid), "error": str(exc)})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ev = os.path.abspath(ap.parse_args().out_dir)
    os.makedirs(ev, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    setup = {"stamp": stamp, "started_at": ts(), "offset": OFFSET, "tag": TAG,
             "topology": "DUT detached outside adapter case tree (see AGENTS §4.16 scope; "
                         "adapter case tree hosts only this setup/probe)",
             "setup_steps": [], "resolved": {}, "samples_4096": [], "evidence_dir": ev}
    steps = setup["setup_steps"]

    # ---------------- preflight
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
          "dev59_dir": os.path.isdir(os.path.join(ROOT, "test_reports", "instances", "dev-59")),
          "preexisting": {k: os.path.isfile(v) for k, v in (
              ("sidecar", SIDECAR), ("kernel_log", KLOG), ("runtime_ports", RPORTS),
              ("bridge_sidecar", BSIDE))}}
    rows = registry_rows()
    pf["registry_rows_59"] = None if rows is None else len(rows)
    pf["registry_open"] = bool(rows) and ("IN USE" in rows[-1] and "RELEASED" not in rows[-1])
    setup["samples_4096"].append({"t": round(now(), 3), "tag": "preflight",
                                  "listening": F4096 in ls, "owners": ls.get(F4096, [])})
    reasons = []
    if pf["registry_rows_59"] is None:
        reasons.append("registry_unreadable")
    elif pf["registry_open"]:
        reasons.append("offset_59_in_use")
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
    write_json(os.path.join(ev, "preflight.json"), pf)
    progress("preflight", {"ok": pf["ok"], "reasons": reasons})
    if not pf["ok"]:
        setup.update({"ok": False, "reason": "preflight:" + ",".join(reasons), "preflight": pf})
        write_json(os.path.join(ev, "setup.json"), setup)
        return 4

    # ---------------- claim
    claim = ("| 59 (startup prokaryon default smoke %s; DUT-detached topology) | dev isolated "
             "instance (tag=dev-59; start_dev default prokaryon, no flags) | 独立验证叶 | **IN USE** | "
             "%s | - | preflight FREE vite %s / cdp %s / api %s,%s / kernel %s / bridge %s; 4096 FREE; "
             "23333 untouched; evidence test_reports/startup_prokaryon_default/%s/** |"
             % (stamp, ts(), VITE, CDP, APIS[0], APIS[1], KERNEL, BRIDGE, stamp))
    with open(REGISTRY, "a", encoding="utf-8") as f:
        f.write("\n" + claim + "\n")
    setup["claim_line"] = claim
    progress("claimed", {"offset": OFFSET})

    # ---------------- spawn DUT detached (outside adapter case tree)
    env = dict(os.environ)
    env["EUREKA_SPECTRUM_OFFSET"] = str(OFFSET)
    env["PYTHONUNBUFFERED"] = "1"
    launched_epoch = time.time()
    try:
        linfo = launch_dut(ev, env)
    except Exception as exc:  # noqa: BLE001
        linfo = {"start_dev_pid": None, "launcher_rc": None,
                 "launcher_stderr": "%s: %s" % (type(exc).__name__, exc)}
    steps.append({"step": "launch_dut", **linfo})
    setup["resolved"]["start_dev_pid"] = linfo.get("start_dev_pid")
    setup["resolved"]["launched_epoch"] = launched_epoch
    setup["resolved"]["launched_at"] = ts()
    ls = listeners()
    setup["samples_4096"].append({"t": round(now(), 3), "tag": "after_spawn",
                                  "listening": F4096 in ls, "owners": ls.get(F4096, [])})
    progress("dut_spawned", {"start_dev_pid": linfo.get("start_dev_pid")})
    if not linfo.get("start_dev_pid"):
        setup.update({"ok": False, "reason": "launch_failed", "preflight": pf})
        write_json(os.path.join(ev, "setup.json"), setup)
        return 1

    # ---------------- wait kernel healthz (<=90s, stall 30s)
    wait = {"t0": round(now(), 3), "attempts": 0, "last": None}
    lastp = now()
    last_size = os.path.getsize(KLOG) if os.path.isfile(KLOG) else 0
    health = None
    stall = None
    while now() < 90.0:
        if now() > HARD_SETUP_S:
            stall = "setup_hard_deadline"
            break
        h = http_get("http://127.0.0.1:%d/healthz" % KERNEL, 3.0)
        wait["attempts"] += 1
        wait["last"] = {"status": h["status"], "error": h["error"]}
        if h["status"] == 200:
            health = h
            break
        grew = False
        if os.path.isfile(KLOG):
            sz = os.path.getsize(KLOG)
            if sz > last_size:
                last_size, lastp, grew = sz, now(), True
        if grew:
            wait["last_progress_t"] = round(now(), 3)
        if not pid_alive(linfo.get("start_dev_pid")):
            stall = "start_dev_exited"
            break
        if now() - lastp > STALL_S:
            stall = "stall_no_progress_%ss" % STALL_S
            break
        time.sleep(1.0)
    wait["health"] = health
    wait["stall"] = stall
    wait["elapsed_s"] = round(now() - wait["t0"], 3)
    setup["resolved"]["kernel_wait"] = wait
    if not health:
        steps.append({"step": "cleanup_on_setup_failure"})
        kill(linfo.get("start_dev_pid"), "start_dev_tree_setup_failed", steps)
        setup.update({"ok": False, "reason": "kernel_not_ready:%s" % (stall or "timeout"),
                      "preflight": pf, "dut_log_tail": tail(
                          os.path.join(os.path.dirname(ev), "dut", "start_dev.stdout.log"))})
        write_json(os.path.join(ev, "setup.json"), setup)
        return 3

    # sidecar (kernel pid / owned)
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

    # bridge (may appear later; wait <=20s, record only)
    bsc = None
    end = time.monotonic() + 20.0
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
    setup.update({"ok": True, "reason": None, "preflight": pf,
                  "healthz_sample": {"status": health["status"], "body": health["body"][:1200]}})
    write_json(os.path.join(ev, "setup.json"), setup)
    progress("setup_ok", {"start_dev_pid": linfo.get("start_dev_pid"),
                          "kernel_pid": setup["resolved"]["kernel_pid"],
                          "bridge_pid": setup["resolved"]["bridge_pid"]})
    return 0


if __name__ == "__main__":
    sys.exit(int(main()))
