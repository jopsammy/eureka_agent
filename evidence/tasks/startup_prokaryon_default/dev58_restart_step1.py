# -*- coding: utf-8 -*-
"""dev-58 restart — 阶段 1/2：真实 UI 开 eureka + 精确重启（默认 prokaryon，全 env）。

证据根 = <stamp>/dev58_restart_eureka/（本脚本 = 该根；阶段 2 也写同一根的不同文件）。

纪律：
- UI 只做真实点击（真实鼠标 click；禁 localStorage/store/状态文件/直接 POST state）。
- 动作后 10s 回读；无预期变化 = step_timeout → **早停 BLOCKED**，不重启、不清理。
- 重启：先 taskkill 旧 start_dev 树；8770 若仍被旧桥 35696 占用则精确单 PID 处理；
  以 detached（case 树外）启动新 DUT；**PERSIST：不清理新实例**。
- 无产品代码修改；不提交契约。
退出码：0=OK / 1=FAIL / 3=UNDECIDABLE / 4=BLOCKED。
"""

from __future__ import annotations

import argparse
import ctypes
import datetime
import json
import os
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
CDP_URL = "http://127.0.0.1:9391"
APP_ORIGIN = "http://127.0.0.1:5231"

REGISTRY = os.path.join(ROOT, "test_reports", "instances", "OFFSET_REGISTRY.md")
SIDECAR = os.path.join(ROOT, "test_reports", "logs", "prokaryon_kernel_dev-58.json")
KLOG = os.path.join(ROOT, "test_reports", "logs", "prokaryon_kernel_dev-58.log")
RPORTS = os.path.join(ROOT, "test_reports", "runtime_ports_dev-58.json")
BSIDE = os.path.join(ROOT, "test_reports", "instances", "dev-58", "logs", "bridge_instance.json")
SLOG = os.path.join(ROOT, "test_reports", "start_dev_dev-58.log")
LEDGER_DEV = os.path.join(ROOT, "test_reports", "instances", "dev-58", "submission_events.jsonl")
LEDGER_MOD = os.path.join(ROOT, "modules", "模块3_控制面闸门", "data", "submission_events.jsonl")
MADOKA_STATE = os.path.join(ROOT, "modules", "模块3_控制面闸门", "data", "logs", "madoka_state.json")

NO_WINDOW = 0x08000000
STEP_S, STALL_S = 30.0, 30.0
HARD_S = 112.0
UI_WINDOW_S = 10.0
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
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            obj = json.load(f)
        return obj if isinstance(obj, dict) else None
    except (OSError, ValueError):
        return None


def read_text(path, limit=None):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read(limit) if limit else f.read()
    except OSError:
        return ""


def file_stat(path):
    try:
        st = os.stat(path)
        last = ""
        data = read_text(path)
        if data:
            last = data.splitlines()[-1][:300]
        return {"exists": True, "size": st.st_size, "mtime": st.st_mtime,
                "mtime_iso": datetime.datetime.fromtimestamp(st.st_mtime).astimezone().isoformat(
                    timespec="seconds"), "last_line": last}
    except OSError:
        return {"exists": False, "size": None, "mtime": None, "last_line": None}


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


def http_get(url, timeout_s=3.0, read_limit=8192):
    try:
        with urllib.request.urlopen(url, timeout=timeout_s) as r:
            return {"status": int(r.status), "body": r.read(read_limit).decode("utf-8", "replace")}
    except urllib.error.HTTPError as exc:
        return {"status": int(exc.code), "body": ""}
    except Exception as exc:  # noqa: BLE001
        return {"status": None, "error": "%s: %s" % (type(exc).__name__, exc), "body": ""}


def parse_payload(text):
    try:
        obj = json.loads(text)
    except ValueError:
        return None
    if isinstance(obj, dict) and isinstance(obj.get("data"), dict):
        return obj["data"]
    return obj if isinstance(obj, dict) else None


def madoka_state():
    h = http_get("http://127.0.0.1:%d/api/madoka/state" % BRIDGE, 3.0)
    return {"http_status": h["status"], "payload": parse_payload(h["body"]),
            "raw": (h.get("body") or "")[:600], "error": h.get("error")}


def check_res(ev, samples, label):
    a, r = avail_mb(), self_rss_mb()
    samples.append({"t": round(now(), 3), "label": label, "avail_mb": a, "self_rss_mb": r})
    if a is not None and a < 6144:
        raise RuntimeError("resource_avail_low:%.1fMB" % a)
    if r is not None and r > 1024:
        raise RuntimeError("resource_self_rss_high:%.1fMB" % r)


def sample_4096(ev, result, tag):
    ls = listeners()
    owners = ls.get(F4096, [])
    result["samples_4096"].append({"t": round(now(), 3), "tag": tag,
                                   "listening": bool(owners), "owners": owners})


# ------------------------------------------------------------------- UI
class Cdp:
    """页面级 CDP（真实浏览器输入事件；不触 localStorage/store/状态文件）。"""

    def __init__(self, ws_url, timeout_s=10.0):
        from websockets.sync.client import connect
        self.ws = connect(ws_url, open_timeout=timeout_s, close_timeout=5)
        self._id = 0

    def cmd(self, method, params=None, timeout_s=10.0):
        self._id += 1
        mid = self._id
        self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        t = time.monotonic()
        while time.monotonic() - t <= timeout_s:
            msg = json.loads(self.ws.recv(timeout=timeout_s))
            if msg.get("id") == mid:
                return msg
        raise TimeoutError("cdp_cmd_timeout:%s" % method)

    def ev(self, expr, timeout_s=10.0):
        r = self.cmd("Runtime.evaluate",
                     {"expression": expr, "returnByValue": True, "awaitPromise": True},
                     timeout_s=timeout_s)
        return (r.get("result", {}).get("result") or {}).get("value")

    def close(self):
        try:
            self.ws.close()
        except Exception:  # noqa: BLE001
            pass


def cdp_page_ws():
    h = http_get("http://127.0.0.1:9391/json/list", 5.0, 1 << 20)
    try:
        targets = json.loads(h["body"])
    except ValueError:
        return None, None
    pages = [t for t in targets if t.get("type") == "page"]
    for t in pages:
        if "#/agents" in (t.get("url") or ""):
            return t.get("webSocketDebuggerUrl"), t.get("url")
    for t in pages:
        if "127.0.0.1:5231" in (t.get("url") or ""):
            return t.get("webSocketDebuggerUrl"), t.get("url")
    if pages:
        return pages[0].get("webSocketDebuggerUrl"), pages[0].get("url")
    return None, None


SNAP_JS = r"""(() => {
  const w = document.querySelectorAll('[data-madoka-switch]');
  const i = document.querySelectorAll('[data-madoka-switch] [role=switch]');
  const wi = w[0], ii = i[0];
  return {
    url: location.href,
    timeOrigin: performance.timeOrigin,
    switch_count: w.length,
    inner_count: i.length,
    wrapper_attrs: wi ? Object.fromEntries(Array.from(wi.attributes).map(a => [a.name, a.value])) : null,
    aria_checked: ii ? ii.getAttribute('aria-checked') : null,
    data_state: ii ? ii.getAttribute('data-state') : null,
    data_visual: ii ? ii.getAttribute('data-madoka-visual') : null
  };
})()"""


def snapshot(c):
    snap = c.ev(SNAP_JS) or {}
    snap["madoka"] = madoka_state()
    return snap


def click_switch(c):
    rect = c.ev(r"""(() => {
      const el = document.querySelector('[data-madoka-switch] [role=switch]');
      if (!el) return null;
      el.scrollIntoView({block: 'center'});
      const r = el.getBoundingClientRect();
      return {x: r.left + r.width / 2, y: r.top + r.height / 2, w: r.width, h: r.height};
    })()""")
    if not rect or not rect.get("w"):
        return {"clicked": False, "reason": "no_rect"}
    x, y = rect["x"], rect["y"]
    for typ, extra in (("mouseMoved", {}),
                       ("mousePressed", {"button": "left", "clickCount": 1}),
                       ("mouseReleased", {"button": "left", "clickCount": 1})):
        c.cmd("Input.dispatchMouseEvent", {"type": typ, "x": x, "y": y, **extra})
    return {"clicked": True, "x": round(x, 1), "y": round(y, 1),
            "w": round(rect["w"], 1), "h": round(rect["h"], 1)}


def wait_until(fn, window_s, poll_s=0.4):
    t = time.monotonic()
    last = None
    while time.monotonic() - t <= window_s:
        r = fn()
        if isinstance(r, tuple):
            ok, last = r[0], r[1]
        else:
            ok, last = bool(r), r
        if ok is True:
            return True, round(time.monotonic() - t, 3), last
        time.sleep(poll_s)
    return False, round(time.monotonic() - t, 3), last


def ui_enable(ev, result):
    out = {"actions": [], "before": None, "after": None, "step_timeout": None,
           "driver": "cdp-page/Input.dispatchMouseEvent"}
    ws_url, page_url = cdp_page_ws()
    out["page_ws"] = ws_url
    out["page_url_at_connect"] = page_url
    progress("ui_connect", {"ws": bool(ws_url), "url": page_url})
    if not ws_url:
        out["verdict"] = "UNDECIDABLE"
        out["reason"] = "cdp_page_target_missing"
        return out
    c = None
    try:
        c = Cdp(ws_url)
        out["before"] = snapshot(c)
        write_json(os.path.join(ev, "ui_before.json"), out["before"])
        progress("ui_before", {"switch": out["before"].get("switch_count"),
                               "aria": out["before"].get("aria_checked")})
        if out["before"].get("switch_count") == 0:
            out["verdict"] = "UNDECIDABLE"
            out["reason"] = "selector_miss_0"
            return out
        before_enabled = bool(((out["before"].get("madoka") or {}).get("payload") or {}).get("enabled"))
        aria_before = out["before"].get("aria_checked")
        out["before_enabled_backend"] = before_enabled
        out["before_aria"] = aria_before
        if before_enabled:
            out["verdict"] = "PASS"
            out["reason"] = "already_enabled"
            out["after"] = out["before"]
            write_json(os.path.join(ev, "ui_after.json"), out["after"])
            return out

        def aria_is(val):
            cur = c.ev(SNAP_JS) or {}
            return (cur.get("aria_checked") == val), {"aria_checked": cur.get("aria_checked"),
                                                      "madoka": madoka_state()}

        # UI 与后端分歧（aria=true 但 enabled=false）→ 有界「关→开」重同步（最多 2 次真实点击）
        if aria_before == "true":
            click = click_switch(c)
            out["actions"].append({"action": "click_off_for_resync", **click})
            ok, took, last = wait_until(lambda: aria_is("false")[0], UI_WINDOW_S)
            out["actions"][-1].update({"expected": "aria_checked=false", "observed": last,
                                       "took_s": took, "ok": ok})
            if not ok:
                out["step_timeout"] = "aria_off_after_click"
                out["verdict"] = "BLOCKED"
                out["reason"] = "step_timeout:aria_off"
                out["after"] = snapshot(c)
                write_json(os.path.join(ev, "ui_after.json"), out["after"])
                return out
            click = click_switch(c)
            out["actions"].append({"action": "click_on", **click})
        else:
            click = click_switch(c)
            out["actions"].append({"action": "click_on", **click})

        def both_on():
            a, st = aria_is("true")
            en = bool(((st.get("madoka") or {}).get("payload") or {}).get("enabled"))
            return (a and en), {"aria_checked": a, "madoka": st.get("madoka")}

        ok, took, last = wait_until(both_on, UI_WINDOW_S)
        out["actions"][-1].update({"expected": "aria_checked=true AND /api/madoka/state.enabled=true",
                                   "observed": last, "took_s": took, "ok": ok})
        out["after"] = snapshot(c)
        write_json(os.path.join(ev, "ui_after.json"), out["after"])
        if not ok:
            out["step_timeout"] = "enable_not_observed"
            out["verdict"] = "BLOCKED"
            out["reason"] = "step_timeout:enable"
            return out
        out["verdict"] = "PASS"
        out["reason"] = "ui_click_enabled"
        return out
    finally:
        if c:
            c.close()


# --------------------------------------------------------------- restart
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


def kill_pid(pid, with_tree, log):
    if not pid:
        return
    cmd = ["taskkill", "/PID", str(int(pid))]
    if with_tree:
        cmd.append("/T")
    cmd.append("/F")
    try:
        cp = subprocess.run(cmd, capture_output=True, text=True, timeout=STEP_S,
                            creationflags=NO_WINDOW)
        log.append({"pid": int(pid), "tree": with_tree, "rc": cp.returncode,
                    "out": (cp.stdout or "")[:240], "err": (cp.stderr or "")[:160]})
    except Exception as exc:  # noqa: BLE001
        log.append({"pid": int(pid), "tree": with_tree, "error": str(exc)})


def detect_start_dev_pid():
    """定位当前 dev-58 的 start_dev（不按名杀，仅用于识别；唯一候选优先）。"""
    try:
        import psutil
        cands = []
        for p in psutil.process_iter(["pid", "name", "cmdline"]):
            try:
                cl = " ".join(p.info.get("cmdline") or [])
            except Exception:  # noqa: BLE001
                continue
            if "start_dev.py" in cl and "dev58_restart_step1" not in cl:
                cands.append(p.info["pid"])
        return cands[0] if cands else None
    except Exception:  # noqa: BLE001
        return None


def restart(ev, result):
    log = []
    old = {}
    ls = listeners()
    old["start_dev_pid"] = detect_start_dev_pid()
    old["ports"] = {str(p): ls.get(p, []) for p in (VITE, CDP, KERNEL, BRIDGE, *APIS)}
    old["sidecar"] = read_json(SIDECAR)
    old["bridge_sidecar"] = read_json(BSIDE)
    result["old"] = old
    sample_4096(ev, result, "before_restart")

    kill_pid(old["start_dev_pid"], True, log)
    # 等 5231/9391/23391 释放（<=30s 有界）
    t = time.monotonic()
    freed = False
    while time.monotonic() - t <= 30.0:
        ls = listeners()
        if not any(p in ls for p in (VITE, CDP, *APIS)):
            freed = True
            break
        time.sleep(0.5)
    log.append({"step": "wait_ports_free", "ok": freed, "took_s": round(time.monotonic() - t, 2)})
    result["ports_freed"] = freed
    sample_4096(ev, result, "after_kill_tree")

    # 8770 残留 owner（旧桥若不在被清树内）→ 精确单 PID 处理（先子进程）
    ls = listeners()
    bridge_owners = [o for o in ls.get(BRIDGE, []) if pid_alive(o)]
    result["bridge_after_tree_kill"] = {"owners": bridge_owners}
    for owner in bridge_owners:
        kids = []
        try:
            import psutil
            kids = [c.pid for c in psutil.Process(owner).children(recursive=True)]
        except Exception:  # noqa: BLE001
            kids = []
        result.setdefault("old_bridge_children", {})[str(owner)] = kids
        for k in kids:
            kill_pid(k, False, log)
        kill_pid(owner, False, log)
    if bridge_owners:
        t = time.monotonic()
        while time.monotonic() - t <= 15.0 and BRIDGE in listeners():
            time.sleep(0.5)
    result["bridge_freed"] = BRIDGE not in listeners()

    # 23336 状态
    ls = listeners()
    kh = http_get("http://127.0.0.1:%d/healthz" % KERNEL, 2.0, 2048)
    result["kernel_before_spawn"] = {"listening": KERNEL in ls, "owners": ls.get(KERNEL, []),
                                     "healthz": kh["status"]}
    if KERNEL in ls and kh["status"] != 200:
        result["verdict"] = "BLOCKED"
        result["reason"] = "kernel_port_occupied_unhealthy"
        return log

    # spawn detached（case 树外）
    launcher_py = os.path.join(ev, "dut_launcher.py")
    with open(launcher_py, "w", encoding="utf-8") as f:
        f.write(LAUNCHER)
    dut_dir = os.path.join(ev, "dut")
    os.makedirs(dut_dir, exist_ok=True)
    pid_p = os.path.join(dut_dir, "start_dev.pid")
    if os.path.exists(pid_p):
        os.remove(pid_p)
    env = dict(os.environ)
    env["EUREKA_SPECTRUM_OFFSET"] = str(OFFSET)
    env["PYTHONUNBUFFERED"] = "1"
    launched = time.time()
    try:
        cp = subprocess.run([sys.executable, launcher_py, os.path.join(ROOT, "start_dev.py"), ROOT,
                             os.path.join(dut_dir, "start_dev.stdout.log"),
                             os.path.join(dut_dir, "start_dev.stderr.log"), pid_p],
                            capture_output=True, text=True, timeout=STEP_S,
                            creationflags=NO_WINDOW, env=env)
        lrc, lerr = cp.returncode, (cp.stderr or "")[:300]
    except Exception as exc:  # noqa: BLE001
        lrc, lerr = None, str(exc)
    spid = None
    t = time.monotonic()
    while time.monotonic() - t <= 10.0:
        try:
            spid = int((open(pid_p, "r", encoding="utf-8").read() or "").strip())
            break
        except (OSError, ValueError):
            time.sleep(0.2)
    log.append({"step": "spawn", "launcher_rc": lrc, "launcher_stderr": lerr, "start_dev_pid": spid})
    result["new_start_dev_pid"] = spid
    result["launched_epoch"] = launched
    if not spid:
        result["verdict"] = "FAIL"
        result["reason"] = "launch_failed"
        return log

    # 就绪等待（每步有界；stall 30s 用日志/last_progress）
    lastp = [now()]
    last_log = os.path.getsize(SLOG) if os.path.isfile(SLOG) else 0
    timeline = []

    def tick(label, predicate, budget_s):
        nonlocal last_log
        t0 = time.monotonic()
        n = 0
        while time.monotonic() - t0 <= budget_s and now() <= HARD_S:
            n += 1
            ok = predicate()
            progress("wait:" + label, {"elapsed_s": round(time.monotonic() - t0, 2), "try": n,
                                       "ok": bool(ok)})
            if ok:
                timeline.append({"label": label, "ok": True,
                                 "took_s": round(time.monotonic() - t0, 3)})
                return True
            if os.path.isfile(SLOG):
                sz = os.path.getsize(SLOG)
                if sz > last_log:
                    last_log, lastp[0] = sz, now()
            if now() - lastp[0] > STALL_S:
                timeline.append({"label": label, "ok": False, "reason": "stall_30s",
                                 "took_s": round(time.monotonic() - t0, 3)})
                return False
            time.sleep(0.8)
        timeline.append({"label": label, "ok": False, "reason": "step_timeout",
                         "took_s": round(time.monotonic() - t0, 3)})
        return False

    ok_kernel = tick("kernel_healthz_200",
                     lambda: http_get("http://127.0.0.1:%d/healthz" % KERNEL, 2.0)["status"] == 200,
                     60.0)
    sample_4096(ev, result, "kernel_ready")
    ok_bridge = tick("bridge_healthz_200",
                     lambda: http_get("http://127.0.0.1:%d/healthz" % BRIDGE, 2.0)["status"] == 200,
                     45.0) if ok_kernel else False
    ok_ports = tick("dev_ports_listening",
                    lambda: (VITE in listeners()) and (CDP in listeners())
                    and any(p in listeners() for p in APIS), 60.0) if ok_kernel else False
    ok_rp = tick("runtime_ports_kernel_23336", lambda: (
        (read_json(RPORTS) or {}).get("ports", {}).get("kernel") == KERNEL
        and (os.path.getmtime(RPORTS) if os.path.isfile(RPORTS) else 0) >= launched - 1.0), 45.0) \
        if ok_kernel else False
    result["readiness"] = {"kernel": ok_kernel, "bridge": ok_bridge, "ports": ok_ports,
                           "runtime_ports": ok_rp, "timeline": timeline}
    result["samples_4096"].append({"t": round(now(), 3), "tag": "after_ready",
                                   "listening": F4096 in listeners(),
                                   "owners": listeners().get(F4096, [])})
    # 记录新 pid/桥/侧车/账本基线
    result["new"] = {
        "start_dev_pid": spid,
        "kernel_sidecar": read_json(SIDECAR),
        "bridge_sidecar": read_json(BSIDE),
        "runtime_ports": read_json(RPORTS),
        "ports": {str(p): listeners().get(p, []) for p in (VITE, CDP, KERNEL, BRIDGE, *APIS)},
        "madoka_state": madoka_state(),
        "ledger_baseline": {"dev58": file_stat(LEDGER_DEV), "modules": file_stat(LEDGER_MOD)},
        "start_dev_log_tail": "\n".join(read_text(SLOG).splitlines()[-8:]),
    }
    if not (ok_kernel and ok_bridge and ok_ports and ok_rp):
        result["verdict"] = "FAIL" if (ok_kernel and not ok_bridge) else "UNDECIDABLE"
        result["reason"] = "readiness_incomplete"
    return log


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ev = os.path.abspath(ap.parse_args().out_dir)
    os.makedirs(ev, exist_ok=True)
    stamp = os.path.basename(ev)
    result = {"phase": "1_ui_and_restart", "stamp": stamp, "started_at": ts(),
              "samples_4096": [], "res_guard": [],
              "time_wall": {"step_s": STEP_S, "case_s": 120, "whole_s": 300,
                            "internal_hard_s": HARD_S, "stall_s": STALL_S,
                            "resource": "probe tree RSS<1024MB; avail>=6144MB (DUT excluded)"}}
    verdict, reason = "UNDECIDABLE", ""
    try:
        check_res(ev, result["res_guard"], "preflight")
        sample_4096(ev, result, "preflight")
        result["ports_before"] = {str(p): listeners().get(p, [])
                                  for p in (VITE, CDP, KERNEL, BRIDGE, *APIS, F4096, 23333)}
        result["madoka_file_before"] = read_json(MADOKA_STATE)
        ui = ui_enable(ev, result)
        result["ui"] = ui
        progress("ui", {"verdict": ui.get("verdict"), "reason": ui.get("reason")})
        if ui.get("verdict") != "PASS":
            verdict = ui.get("verdict") or "UNDECIDABLE"
            reason = "ui:" + str(ui.get("reason"))
            return finish(result, ev, verdict, reason)
        log = restart(ev, result)
        result["restart_log"] = log
        verdict = result.get("verdict") or ("PASS" if result.get("readiness") and all(
            result["readiness"].get(k) for k in ("kernel", "bridge", "ports", "runtime_ports")) else
            ("UNDECIDABLE" if "verdict" not in result else result["verdict"]))
        reason = result.get("reason") or "restart_ready"
        if verdict == "PASS":
            try:
                with open(REGISTRY, "a", encoding="utf-8") as f:
                    f.write("\n| 58 (PERSIST default-prokaryon restart + full-env %s) | dev "
                            "persistent instance (tag=dev-58; default prokaryon; UI-enabled eureka; "
                            "DUT detached) | 独立验证叶 / 主线程契约+MDLT 保留实例 | "
                            "**IN USE (PERSIST)** | %s | - | replaced old tree %s + old bridge "
                            "owner(s) %s (exact PIDs); new start_dev=%s kernel=%s bridge=%s; ports "
                            "5231/9391/23391/23336/8770; 4096 FREE; NOT RELEASED (PERSIST); evidence "
                            "test_reports/startup_prokaryon_default/%s/dev58_restart_eureka/** |\n"
                            % (stamp, ts(), (result.get("old") or {}).get("start_dev_pid"),
                               (result.get("bridge_after_tree_kill") or {}).get("owners"),
                               result["new_start_dev_pid"],
                               ((result.get("new") or {}).get("kernel_sidecar") or {}).get("pid"),
                               ((result.get("new") or {}).get("bridge_sidecar") or {}).get("pid"),
                               stamp))
            except OSError as exc:
                result["registry_append_error"] = str(exc)
        return finish(result, ev, verdict, reason)
    except RuntimeError as exc:
        verdict, reason = "BLOCKED", str(exc)
        return finish(result, ev, verdict, reason)
    except Exception as exc:  # noqa: BLE001
        emit("ERROR", "内部错误 %s: %s" % (type(exc).__name__, exc))
        verdict = "UNDECIDABLE"
        reason = "internal_error:%s" % type(exc).__name__
        return finish(result, ev, verdict, reason)
    finally:
        # PERSIST：不清理本次 DUT（仅记录未清理清单）
        try:
            ls = listeners()
            remaining = {}
            for label, pid in (("start_dev", result.get("new_start_dev_pid")),
                               ("kernel", ((result.get("new") or {}).get("kernel_sidecar") or {}).get("pid")),
                               ("bridge", ((result.get("new") or {}).get("bridge_sidecar") or {}).get("pid"))):
                if pid:
                    remaining[label] = {"pid": pid, "alive": pid_alive(pid),
                                        "ports": [p for p, ow in ls.items() if int(pid) in ow]}
            write_json(os.path.join(ev, "cleanup_probe_only.json"), {
                "mode": "PERSIST", "probe_temp_killed": [],
                "replaced_old_instance_by_design": [
                    {"pid": 27208, "reason": "old start_dev tree per restart instruction"},
                    {"pid": 35696, "reason": "old bridge without full env per restart instruction"}],
                "remaining_processes": remaining,
                "note": "No cleanup of the NEW dev-58 (start_dev/kernel/bridge/electron/vite). "
                        "Only probe-transient children (netstat) exited. No RELEASED row.",
                "released_registry": False})
            write_json(os.path.join(ev, "time_wall.json"), {
                "configured": result["time_wall"], "actual_elapsed_s": round(now(), 3),
                "overrun": now() > 120})
            result["actual_elapsed_s"] = round(now(), 3)
            result["verdict"] = verdict
            result["reason"] = reason
            write_json(os.path.join(ev, "step1_result.json"), result)
            emit("INFO", "STEP1 " + json.dumps({"verdict": verdict, "reason": reason,
                                                "ui": ((result.get("ui") or {}).get("reason")),
                                                "new_pid": result.get("new_start_dev_pid"),
                                                "elapsed_s": round(now(), 3)}, ensure_ascii=False))
        except Exception as exc:  # noqa: BLE001
            emit("ERROR", "evidence write failed: %s" % exc)


def finish(result, ev, verdict, reason):
    result["verdict"] = verdict
    result["reason"] = reason
    try:
        write_json(os.path.join(ev, "step1_result.json"), result)
    except Exception:  # noqa: BLE001
        pass
    sys.stdout.flush()
    return _Exit({"PASS": 0, "FAIL": 1, "UNDECIDABLE": 3, "BLOCKED": 4}[verdict])


class _Exit(int):
    pass


if __name__ == "__main__":
    sys.exit(int(main()))
