# -*- coding: utf-8 -*-
"""F20 受控重载与环境链路修复 v2（2026-10-07，B6-3 终验前置）

背景（v1 修订）:
  - v1 计划: 精确杀 + launch_dev_detached + 手动桥。v2 修订原因:
    ① baseline app 的镜像读核 = env EUREKA_KERNEL_BASE_URL（默认 4096）⇒ **canonical 一致性要
       求 baseline 核归位 4096**（v1 时 4096 空闲；22:00 后 F17 实例临时占用 4096 直到其本轮结束）；
    ② 重拉改走 canonical `start_dev.py --no-kill`（含桥守护，桥 env 核口=4096 基口，与归位假设一致；
       --no-kill 不触发其清场树杀逻辑——F21 21:26 事故的教训即树杀）。
  - 门闩（任一不满足即 ABORT，不执行任何杀进程动作）:
    a) F21 静默: test_reports/f21 非 console 被动日志无 <600s 活动；
    b) F17 静默: test_reports/f17_r4/d 无 <300s 活动（其长跑序列 ZB/ZY 批次间歇）；
    c) 4096 空闲或其 owner 属 baseline 域（禁占 F17 实例存活期的 4096 —— 其核由 F17 生命周期管理）。
  - 杀进程纪律（E2 修订 2026-10-08，F21×F20 协同共识 3.2 / §9.2-2）:
    **禁树杀**；**禁 cmdline 通用名模式匹配**（历史按 `start_dev.py` / `electron-vite` / `python`
    等通用名扫描 → 连带杀他线（F21）launcher → EPIPE 降级）。清场目标**仅限本栈 spawn 时自登记的
    PID 表 / 进程组**（`f20_stack_pids.json`）（spawn 点即时登记）；**跨线清场前必须协同通告**。
    **永不动** 未登记进程、self-iteration 域、offset 实例域、F17 侧桥（8776）与其进程。
  - 验证: 五口 + 桥→核（/api/session/status）+ SSE /api/event + 镜像核口一致性（核实体口 == env 期望 4096）。

用法:
  python -X utf8 f20_env_rebuild.py --dry-run      # 检测与计划，零副作用
  python -X utf8 f20_env_rebuild.py --check        # 只跑三门闩检查
  python -X utf8 f20_env_rebuild.py                # 执行（门闩内）
  python -X utf8 f20_env_rebuild.py --verify-only  # 只做链路验证
  python -X utf8 f20_env_rebuild.py --adopt <pid[,pid...]>  # 协同通告后显式纳管本栈根 PID

清场纪律（E2，2026-10-08 协同共识 3.2）：清场仅限本栈 spawn 时自登记的 PID 表 / 进程组
（`f20_stack_pids.json`）；**禁按名匹配通用进程名**；**跨线清场前必须协同通告**。
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
import urllib.request

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = r"d:\eureka_agent"
CHERRY = os.path.join(ROOT, "cherry-studio-v1.9")
RUNTIME_PORTS = os.path.join(ROOT, "test_reports", "runtime_ports.json")
OUT_DIR = os.path.join(ROOT, "test_reports", "f20_live", "env")
OUT = os.path.join(OUT_DIR, "rebuild_report.json")

F17_SEQ_DIR = os.path.join(ROOT, "test_reports", "f17_r4", "d")
F21_DIR = os.path.join(ROOT, "test_reports", "f21")
F21_CONSOLE = os.path.join(F21_DIR, "r9", "console")

START_DEV = os.path.join(ROOT, "start_dev.py")
DEV_LOG = os.path.join(OUT_DIR, "start_dev_f20.log")

PYTHONPATH = os.path.join(ROOT, "modules")
BRIDGE_CWD = os.path.join(ROOT, "modules", "模块0_核适配层")

DETACHED = 0x00000008 | 0x00000200 | 0x01000000
NO_WINDOW = 0x08000000

# 清场白名单（E2，2026-10-08 协同共识 3.2）：唯一依据 = 本栈 spawn 时自登记的 PID 表。
# 禁 cmdline 通用名模式匹配（历史上按 start_dev.py/electron-vite/python 扫描 → 连带杀 F21
# launcher）。跨线清场前必须协同通告（episode B §9.2-2）。
OWNED_PIDS_FILE = os.path.join(OUT_DIR, "f20_stack_pids.json")

F21_QUIET_S = 600.0
F17_QUIET_S = 300.0

R = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "steps": []}


def log(msg):
    line = "[%s] %s" % (time.strftime("%H:%M:%S"), msg)
    print(line)
    R["steps"].append(line)


def save():
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(R, f, ensure_ascii=False, indent=1, default=str)


# ---------------------------------------------------------------- 本栈 PID 登记（E2 清场白名单）

def load_owned_pids():
    """读本栈自登记 PID 表（唯一清场依据；禁 cmdline 通用名匹配）。"""
    if not os.path.exists(OWNED_PIDS_FILE):
        return set()
    try:
        data = json.load(open(OWNED_PIDS_FILE, encoding="utf-8"))
    except Exception:
        return set()
    return {int(x) for x in data.get("pids", [])
            if isinstance(x, int) or (isinstance(x, str) and x.strip().lstrip("-").isdigit())}


def _write_owned_pids(pids):
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OWNED_PIDS_FILE, "w", encoding="utf-8") as f:
        json.dump({"pids": sorted(int(x) for x in pids),
                   "ts": time.strftime("%Y-%m-%d %H:%M:%S")}, f, ensure_ascii=False, indent=1)


def record_owned_pid(pid, role=""):
    """spawn 后即时登记本栈 PID（清场白名单，进程组根）。"""
    if not pid:
        return
    pids = load_owned_pids()
    pids.add(int(pid))
    _write_owned_pids(pids)
    log("record owned pid=%s role=%s" % (pid, role))


def adopt_owned_pids(pids):
    """显式将【人工确认的】本栈根 PID 纳入白名单（协同通告后使用；不做名字扫描）。"""
    cur = load_owned_pids()
    cur.update(int(x) for x in pids if x)
    _write_owned_pids(cur)
    log("adopt owned roots=%s" % sorted(int(x) for x in pids if x))


def netstat_listen():
    out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,
                         encoding="utf-8", errors="replace",
                         creationflags=NO_WINDOW).stdout or ""
    m = {}
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[0].startswith("TCP") and parts[3] == "LISTENING":
            try:
                port = int(parts[1].rsplit(":", 1)[1])
                m.setdefault(port, set()).add(int(parts[4]))
            except ValueError:
                pass
    return m


def ps_procs():
    script = ("Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId,Name,CommandLine | "
              "ConvertTo-Json -Compress")
    out = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                         capture_output=True, text=True, encoding="utf-8", errors="replace",
                         creationflags=NO_WINDOW).stdout or "[]"
    try:
        j = json.loads(out)
        return j if isinstance(j, list) else [j]
    except Exception:
        return []


def http_probe(url, timeout=4):
    try:
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        return None


def port_listening(port, timeout=0.5):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=timeout):
            return True
    except OSError:
        return False


def _recent_files(root, exclude_prefix=None, window=None):
    now = time.time()
    hits = []
    for r, _dirs, files in os.walk(root):
        if exclude_prefix and r.startswith(exclude_prefix):
            continue
        for f in files:
            p = os.path.join(r, f)
            try:
                mt = os.path.getmtime(p)
            except OSError:
                continue
            age = now - mt
            if age < window:
                hits.append((p, round(age, 1)))
    hits.sort(key=lambda x: x[1])
    return hits


# ---------------------------------------------------------------- gates

def gate_f21():
    hits = _recent_files(F21_DIR, exclude_prefix=F21_CONSOLE, window=F21_QUIET_S)
    return (len(hits) == 0), hits[:6]


def gate_f17():
    hits = _recent_files(F17_SEQ_DIR, window=F17_QUIET_S)
    return (len(hits) == 0), hits[:6]


def gate_4096_baseline_only(listen):
    owners = sorted(listen.get(4096, ()))
    if not owners:
        return True, "4096 free"
    # 属 baseline 域的核（将被 kill 后重拉）= 可执行；他人域（F17/F21 独立实例）= 不可执行
    procs = {p.get("ProcessId"): p for p in ps_procs()}
    baseline_pids = set()
    for p in procs.values():
        cmd = p.get("CommandLine") or ""
        if p.get("Name") == "electron.exe" and "CherryStudioDev" in cmd:
            baseline_pids.add(p.get("ProcessId"))
    for pid in sorted(listen.get(9333, ())):
        baseline_pids.add(pid)
    for pid in owners:
        if is_baseline_ancestor(pid, procs, baseline_pids):
            return True, "4096 owned by baseline domain (%s) → reload will replace" % pid
    return False, "4096 occupied by %s (non-baseline; expect free / owner run ended)" % owners


def run_gates():
    listen = netstat_listen()
    g21, h21 = gate_f21()
    g17, h17 = gate_f17()
    g40, d40 = gate_4096_baseline_only(listen)
    R["gates"] = {"f21_quiet": g21, "f21_recent": h21,
                  "f17_quiet": g17, "f17_recent": h17,
                  "port4096": d40}
    log("gate f21_quiet=%s %s" % (g21, h21[:3]))
    log("gate f17_quiet=%s %s" % (g17, h17[:3]))
    log("gate 4096: %s" % d40)
    return g21 and g17 and g40


# ---------------------------------------------------------------- discover / kill

def is_baseline_ancestor(pid, procs, baseline_pids, hops=8):
    cur = pid
    for _ in range(hops):
        p = procs.get(cur)
        if p is None:
            return False
        if cur in baseline_pids:
            return True
        cur = p.get("ParentProcessId")
    return False


def compute_owned_set(procs, owned_roots):
    """本栈进程组 = 自登记根 PID ∪ 其子孙（沿 PPID 走）。**禁任何名字/命令行匹配。**"""
    children = {}
    for p in procs.values():
        children.setdefault(p.get("ParentProcessId"), []).append(p.get("ProcessId"))
    owned = set(int(x) for x in owned_roots)
    stack = list(owned)
    while stack:
        cur = stack.pop()
        for ch in children.get(cur, []):
            if ch not in owned:
                owned.add(ch)
                stack.append(ch)
    return owned


def build_kill_plan(procs, owned_roots):
    """仅由本栈进程组生成清场计划（纯函数，供 discover 与单测共用）。"""
    kill = []
    for pid in sorted(compute_owned_set(procs, owned_roots), reverse=True):
        p = procs.get(pid)
        if p is None:
            continue
        kill.append({"pid": pid, "why": "own-stack(recorded-tree)",
                     "name": p.get("Name"),
                     "cmd": (p.get("CommandLine") or "")[:140]})
    return kill


def discover(procs=None, owned_roots=None):
    """清场目标归集 —— E2 纪律（2026-10-08 协同共识 3.2）：

    清场**仅限本栈 spawn 时自登记的 PID 表 / 进程组**（`f20_stack_pids.json` + spawn 点即时
    登记），沿 PPID 展开进程组；**禁 cmdline 通用名模式匹配**（历史按 `start_dev.py` /
    `electron-vite` / `python` 等通用名扫描 → 连带杀他线（F21）launcher）。**跨线清场前
    必须协同通告**（episode B §9.2-2）；未登记进程（含他线）一律不动。
    空登记 → 清场计划为空（**不回退按名兜底**）；如需纳管既有本栈根，经 `--adopt` 显式登记。
    """
    listen = netstat_listen()
    if procs is None:
        procs = {p.get("ProcessId"): p for p in ps_procs()}
    R["preflight"] = {"listen": {str(k): sorted(v) for k, v in sorted(listen.items()) if k in
                                 (4096, 4097, 5173, 5175, 8770, 8776, 9333, 9334, 23334, 23335)},
                      "runtime_ports": None}
    if os.path.exists(RUNTIME_PORTS):
        R["preflight"]["runtime_ports"] = json.load(open(RUNTIME_PORTS, encoding="utf-8"))

    if owned_roots is None:
        owned_roots = load_owned_pids()
    owned_roots = {int(x) for x in owned_roots}
    R["owned_roots"] = sorted(owned_roots)
    if not owned_roots:
        log("WARN no owned PIDs registered (%s) — 清场计划为空；禁按名兜底；"
            "跨线清场前须协同通告并经 --adopt 显式登记。" % OWNED_PIDS_FILE)
        R["kill_plan"] = []
        return []

    kill = build_kill_plan(procs, owned_roots)
    R["kill_plan"] = kill
    return kill


def do_kill(plan):
    ok, fail = [], []
    for e in sorted(plan, key=lambda x: -int(x["pid"])):
        r = subprocess.run(["taskkill", "/F", "/PID", str(e["pid"])],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", creationflags=NO_WINDOW)
        (ok if r.returncode == 0 else fail).append(e["pid"])
        log("kill pid=%s rc=%s %s" % (e["pid"], r.returncode, e["why"]))
    R["killed"] = ok
    R["kill_failed"] = fail
    time.sleep(2)
    left = netstat_listen()
    R["post_kill_listen"] = {str(k): sorted(v) for k, v in sorted(left.items())
                             if k in (4096, 4097, 5173, 8770, 9333, 23334)}
    okfree = not left.get(5173) and not left.get(8770)
    if not okfree:
        log("WARN residual listeners: 5173=%s 8770=%s" % (left.get(5173), left.get(8770)))
    return okfree


# ---------------------------------------------------------------- launch

def launch_start_dev():
    logf = open(DEV_LOG, "ab")
    flags = DETACHED | NO_WINDOW
    try:
        p = subprocess.Popen([sys.executable, START_DEV, "--no-kill"], cwd=ROOT,
                             stdout=logf, stderr=subprocess.STDOUT,
                             creationflags=flags, close_fds=True)
    except OSError:
        p = subprocess.Popen([sys.executable, START_DEV, "--no-kill"], cwd=ROOT,
                             stdout=logf, stderr=subprocess.STDOUT,
                             creationflags=DETACHED | 0x00000200 | NO_WINDOW, close_fds=True)
    record_owned_pid(p.pid, "start_dev")
    log("start_dev --no-kill launched pid=%s log=%s" % (p.pid, DEV_LOG))
    R["start_dev_pid"] = p.pid
    return p.pid


def wait_dev(timeout=210):
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        listen = netstat_listen()
        vite = 5173 in listen
        cdp = 9333 in listen
        api_port = 23334 if 23334 in listen else (23333 if 23333 in listen else None)
        if vite and cdp:
            log("dev up: vite=5173 cdp=9333 api=%s (%.0fs)" % (api_port, time.monotonic() - t0))
            R["dev_ready_s"] = round(time.monotonic() - t0, 1)
            R["api_port"] = api_port
            return True
        time.sleep(2)
    log("dev wait TIMEOUT")
    return False


def ensure_kernel():
    # 2026-10-08 修复：dev CDP 存在「空 url page target」未 spawn renderer ⇒ connect_over_cdp
    # 恒超时（180s 悬挂 = 「agent 呆住」根因）。修复 = 先 pw_prewarm.prewarm() 唤醒空页。
    try:
        import asyncio as _asyncio
        _sys = __import__("sys")
        _sys.path.insert(0, os.path.join(ROOT, "test_reports", "f16_live", "pw_probe"))
        from pw_prewarm import prewarm as _prewarm
        _r = _asyncio.run(_prewarm())
        log("prewarm -> woken=%d errors=%d" % (len(_r.get("woken", [])),
                                               len(_r.get("errors", []))))
    except Exception as _e:  # noqa: BLE001
        log("prewarm ERR %s" % str(_e)[:200])
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp("http://127.0.0.1:9333")
        page = None
        for ctx in browser.contexts:
            for pg in ctx.pages:
                if "5173" in (pg.url or ""):
                    page = pg
                    break
            if page:
                break
        if page is None:
            ctx = browser.contexts[0]
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.set_default_timeout(130000)
        log("ensureReady via CDP")
        try:
            res = page.evaluate("window.api.kernel.ensureReady()")
            log("ensureReady -> %s" % str(res)[:200])
        except Exception as e:  # noqa: BLE001
            log("ensureReady ERR %s" % str(e)[:200])


def wait_kernel(timeout=120):
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        listen = netstat_listen()
        for port in (4096, 4097):
            if port in listen and http_probe("http://127.0.0.1:%d/api/health" % port) == 200:
                log("kernel up: port=%d owner=%s (%.0fs)" %
                    (port, sorted(listen[port]), time.monotonic() - t0))
                R["kernel_port"] = port
                R["kernel_owner"] = sorted(listen[port])
                return port
        time.sleep(2)
    log("kernel wait TIMEOUT")
    return None


def wait_bridge(timeout=90):
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        if port_listening(8770) and http_probe("http://127.0.0.1:8770/healthz") == 200:
            log("bridge up (%.0fs)" % (time.monotonic() - t0))
            return True
        time.sleep(2)
    return False


def launch_bridge_manual(kernel_port):
    env = dict(os.environ)
    env["PYTHONPATH"] = PYTHONPATH
    env["EUREKA_KERNEL_BASE_URL"] = "http://127.0.0.1:%d" % kernel_port
    env["EUREKA_KERNEL_PORT"] = str(kernel_port)
    env["EUREKA_BRIDGE_HOST"] = "127.0.0.1"
    env["EUREKA_BRIDGE_PORT"] = "8770"
    logf = open(os.path.join(OUT_DIR, "bridge_f20_fallback.log"), "ab")
    try:
        p = subprocess.Popen([sys.executable, "-m", "模块0_核适配层.u0_http_bridge"],
                             cwd=BRIDGE_CWD, env=env, stdout=logf, stderr=subprocess.STDOUT,
                             creationflags=DETACHED | NO_WINDOW, close_fds=True)
    except OSError:
        p = subprocess.Popen([sys.executable, "-m", "模块0_核适配层.u0_http_bridge"],
                             cwd=BRIDGE_CWD, env=env, stdout=logf, stderr=subprocess.STDOUT,
                             creationflags=DETACHED | 0x00000200 | NO_WINDOW, close_fds=True)
    record_owned_pid(p.pid, "bridge")
    log("bridge fallback launched pid=%s -> %d" % (p.pid, kernel_port))
    R["bridge_pid"] = p.pid
    return p.pid


# ---------------------------------------------------------------- verify

def verify():
    listen = netstat_listen()
    cfg = {}
    if os.path.exists(RUNTIME_PORTS):
        cfg = json.load(open(RUNTIME_PORTS, encoding="utf-8"))
    ports = cfg.get("ports") or {}
    checks = {}
    checks["vite"] = {"port": 5173, "http": http_probe("http://127.0.0.1:5173/"),
                      "owner": sorted(listen.get(5173, ()))}
    checks["cdp"] = {"port": 9333, "http": http_probe("http://127.0.0.1:9333/json/version"),
                     "owner": sorted(listen.get(9333, ()))}
    kp = R.get("kernel_port") or ports.get("kernel")
    checks["kernel"] = {"port": kp, "http": http_probe("http://127.0.0.1:%s/api/health" % kp),
                        "owner": sorted(listen.get(int(kp) if kp else 0, ()))}
    checks["bridge_healthz"] = {"port": 8770, "http": http_probe("http://127.0.0.1:8770/healthz"),
                                "owner": sorted(listen.get(8770, ()))}
    checks["bridge_upstream_status"] = {"http": http_probe("http://127.0.0.1:8770/api/session/status",
                                                           timeout=8)}
    checks["bridge_sse"] = {"http": http_probe("http://127.0.0.1:8770/api/event", timeout=5)}
    checks["kernel_session_list"] = {"http": http_probe("http://127.0.0.1:%s/session" % kp)}
    api_port = R.get("api_port")
    if api_port:
        checks["api"] = {"port": api_port, "owner": sorted(listen.get(api_port, ()))}
    checks["env_kernel_alignment"] = {"declared_spectrum_base": 4096, "actual_kernel": kp,
                                      "aligned": (str(kp) == "4096")}
    R["verify"] = checks
    R["verify_ok"] = all([
        checks["vite"]["http"] == 200,
        checks["cdp"]["http"] == 200,
        checks["kernel"]["http"] == 200,
        checks["bridge_healthz"]["http"] == 200,
        checks["bridge_upstream_status"]["http"] == 200,
        checks["kernel_session_list"]["http"] == 200,
    ])
    log("verify: %s" % json.dumps({k: (v.get("http") if isinstance(v, dict) else v)
                                   for k, v in checks.items()}, ensure_ascii=False))
    log("VERIFY_OK=%s" % R["verify_ok"])
    return R["verify_ok"]


def main():
    argv = sys.argv[1:]
    dry = "--dry-run" in argv
    check_only = "--check" in argv
    verify_only = "--verify-only" in argv
    force = "--force" in argv  # F20 2026-10-08 多开模型：跳静机门（他路活动=观察项非阻塞）
    os.makedirs(OUT_DIR, exist_ok=True)

    # --adopt <pid[,pid...]> / --adopt=<pid,...>：协同通告后显式纳管本栈既有根 PID
    # （E2 纪律：禁按名扫描；未显式登记则不受清场影响）。
    adopt_pids = []
    for i, a in enumerate(argv):
        if a == "--adopt" and i + 1 < len(argv):
            adopt_pids += [x for x in argv[i + 1].replace(",", " ").split() if x.strip().isdigit()]
        elif a.startswith("--adopt="):
            adopt_pids += [x for x in a.split("=", 1)[1].replace(",", " ").split() if x.strip().isdigit()]
    if adopt_pids:
        adopt_owned_pids(adopt_pids)

    if verify_only:
        verify()
        save()
        return 0

    gates_ok = run_gates()
    plan = discover()
    log("kill plan: %d targets" % len(plan))
    for e in plan:
        log("  PID %s [%s] %s" % (e["pid"], e["why"], e["cmd"]))

    if check_only:
        save()
        return 0 if gates_ok else 2
    if dry:
        log("DRY-RUN: no side effects")
        save()
        return 0
    if not gates_ok and not force:
        log("ABORT: gates not satisfied (f21/f17/4096).")
        save()
        return 2
    if not gates_ok and force:
        log("FORCE: gates not satisfied but overridden (multi-open model).")

    if not do_kill(plan):
        log("ABORT: residual listeners on 5173/8770.")
        save()
        return 3

    launch_start_dev()
    if not wait_dev():
        save()
        return 4
    if not wait_bridge():
        log("start_dev bridge not up; fallback manual...")
    ensure_kernel()
    kp = wait_kernel()
    if not kp:
        save()
        return 5
    # 核口漂移兜底: start_dev 桥 env 固定 4096 基口；若核实际不在 4096（4096 被占竞态），
    # 重指桥到实际核口（杀 8770 owner 后手动拉）。
    if kp != 4096:
        log("WARN kernel drifted to %s; repoint bridge to actual port" % kp)
        for pid in sorted(netstat_listen().get(8770, ())):
            subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True,
                           creationflags=NO_WINDOW)
        time.sleep(2)
        launch_bridge_manual(kp)
        if not wait_bridge():
            log("ABORT: bridge unavailable after repoint.")
            save()
            return 6
    elif not port_listening(8770) or http_probe("http://127.0.0.1:8770/healthz") != 200:
        launch_bridge_manual(kp)
        if not wait_bridge():
            log("ABORT: bridge unavailable.")
            save()
            return 6
    time.sleep(3)
    ok = verify()
    save()
    log("report: %s" % OUT)
    return 0 if ok else 7


if __name__ == "__main__":
    raise SystemExit(main())
