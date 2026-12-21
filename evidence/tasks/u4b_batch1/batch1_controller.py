# -*- coding: utf-8 -*-
"""U-4b 乙+ 批1 受控控制器：红 / 绿 / 消融 / 复绿 / 脑裂 场景。

对端 = 多开共享桥的生命周期/存活/重起求值（确定性机制 + 活体链路）。
手法：3（真进程 kill）+ 1（跨进程互斥并发）+ 7（变因对照/消融）。

**不启 dev/electron**：止于「编排层 + 真桥 + 真核 + 真请求」的受控器械（同局面报告复现口径）。
**严禁 kill 人类自有 Cherry Studio（PID 24952 / 端口 23333）**：受控手段仅 taskkill 本批自起的
A/B host 与桥 pid。

用法：python batch1_controller.py <scenario>   # red|green|ablate_lock|ablate_restart|brain_split|sidecar
raw 落 evidence/SB8/L3_e60_e61/U4b_batch1/<scenario>.json
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TEST_REPORTS = os.path.dirname(HERE)
ROOT = os.path.dirname(TEST_REPORTS)
sys.path.insert(0, TEST_REPORTS)
sys.path.insert(0, ROOT)

OPENCODE = os.path.join(
    ROOT, "opencode", "packages", "opencode", "dist",
    "opencode-windows-x64", "bin", "opencode.exe")
PY = sys.executable
MODULES = os.path.join(ROOT, "modules")

EVID = os.path.join(
    ROOT, ".trae", "documents", "f14-session-abstraction", "evidence",
    "SB8", "L3_e60_e61", "U4b_batch1")
os.makedirs(EVID, exist_ok=True)

BRIDGE_PORT = 8770
K_A = 4106
K_B = 4116
LOCK_PATH = os.path.join(HERE, "shared_bridge.lock")
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


# ---- 基础观测 ----------------------------------------------------------------
def http(method, url, body=None, timeout=8):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data,
                                 headers={"Content-Type": "application/json"}, method=method)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode("utf-8", "replace")
            return {"ok": 200 <= r.status < 300, "status": r.status,
                    "elapsed_ms": int((time.time() - t0) * 1000), "body": raw[:4000]}
    except urllib.error.HTTPError as e:
        return {"ok": False, "status": e.code,
                "elapsed_ms": int((time.time() - t0) * 1000),
                "body": e.read(1000).decode("utf-8", "replace")}
    except Exception as e:
        return {"ok": False, "status": None,
                "elapsed_ms": int((time.time() - t0) * 1000),
                "error": f"{type(e).__name__}: {e}"}


def listeners():
    p = subprocess.run(["netstat", "-ano"], capture_output=True, creationflags=NO_WINDOW)
    raw = p.stdout or b""
    out = None
    for enc in ("utf-8", "gbk", "cp936"):
        try:
            out = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if out is None:
        out = raw.decode("latin-1", "replace")
    res = {}
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[0].upper() == "TCP" and parts[3].upper() == "LISTENING":
            m = re.search(r":(\d+)$", parts[1])
            if m:
                res.setdefault(int(m.group(1)), set()).add(int(parts[4]))
    return {k: sorted(v) for k, v in res.items()}


def port_owner(port):
    ls = listeners().get(port, [])
    return ls[0] if ls else None


def listeners_in_range(lo, hi):
    ls = listeners()
    return {p: ls[p] for p in ls if lo <= p <= hi}


def proc_parent(pid):
    try:
        p = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             f"(Get-CimInstance Win32_Process -Filter 'ProcessId={pid}').ParentProcessId"],
            capture_output=True, text=True, creationflags=NO_WINDOW)
        s = p.stdout.strip()
        return int(s) if s.isdigit() else None
    except Exception:
        return None


def kill_tree(pid):
    subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"],
                   capture_output=True, creationflags=NO_WINDOW)


def kill_only(pid):
    subprocess.run(["taskkill", "/PID", str(pid), "/F"],
                   capture_output=True, creationflags=NO_WINDOW)


def read_sidecar(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def read_events(path):
    evs = []
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    evs.append(json.loads(line))
    except Exception:
        pass
    return evs


def health(port=BRIDGE_PORT):
    return http("GET", f"http://127.0.0.1:{port}/healthz")


def wait_health(port, want, within_s):
    t0 = time.time()
    while time.time() - t0 < within_s:
        if health(port).get("ok") == want:
            return round(time.time() - t0, 2)
        time.sleep(0.4)
    return None


# ---- 核 / 宿主 ----------------------------------------------------------------
def start_kernel(port, datadir, logpath):
    os.makedirs(datadir, exist_ok=True)
    f = open(logpath, "w", encoding="utf-8")
    e = dict(os.environ)
    e["OPENCODE_DATA_DIR"] = datadir
    proc = subprocess.Popen([OPENCODE, "serve", "--port", str(port)],
                            cwd=ROOT, env=e, stdout=f, stderr=subprocess.STDOUT,
                            creationflags=NO_WINDOW)
    t0 = time.time()
    while time.time() - t0 < 40:
        if http("GET", f"http://127.0.0.1:{port}/session").get("status") is not None:
            return proc, True
        time.sleep(0.5)
    return proc, False


def host_env(role, mode, dirs):
    d = dirs[role]
    e = dict(os.environ)
    e["EUREKA_PROJECT_ROOT"] = ROOT
    e["PYTHONPATH"] = MODULES
    e["EUREKA_ROLE"] = role
    e["EUREKA_HOST_MODE"] = mode
    e["EUREKA_INSTANCE_TAG"] = role
    e["EUREKA_BRIDGE_HOST"] = "127.0.0.1"
    e["EUREKA_BRIDGE_PORT"] = str(BRIDGE_PORT)
    e["EUREKA_KERNEL_BASE_URL"] = f"http://127.0.0.1:{K_A if role == 'A' else K_B}"
    e["EUREKA_BRIDGE_LOG_DIR"] = os.path.join(d, "logs")
    e["EUREKA_BRIDGE_SIDECAR_PATH"] = os.path.join(d, "logs", "bridge_instance.json")
    e["EUREKA_BRIDGE_STDERR_PATH"] = os.path.join(d, "bridge_stderr.log")
    e["EUREKA_BRIDGE_GUARDIAN_EVENTS"] = os.path.join(d, "guardian_events.log")
    e["EUREKA_BRIDGE_SHARED_LOCK"] = LOCK_PATH
    e["EUREKA_BRIDGE_SUPERVISOR_POLL"] = "0.3"
    return e


def start_host(role, mode, dirs):
    env = host_env(role, mode, dirs)
    logpath = os.path.join(dirs[role], "host_stdout.log")
    p = subprocess.Popen([PY, os.path.join(HERE, "instance_host.py")],
                         cwd=ROOT, env=env, stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, encoding="utf-8", errors="replace", bufsize=1)
    p._lines = []          # 持续 drain：宿主 stdout 不断被读，防管道背压阻塞守护线程
    p._logf = open(logpath, "w", encoding="utf-8")

    def _drain():
        try:
            for line in p.stdout:
                p._lines.append(line.rstrip())
                try:
                    p._logf.write(line)
                    p._logf.flush()
                except Exception:
                    pass
        except Exception:
            pass

    threading.Thread(target=_drain, daemon=True).start()
    return p


def wait_host_ready(p, timeout_s, tag):
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        for line in list(getattr(p, "_lines", [])):
            if "HOST_READY" in line or "HOST_FAIL" in line:
                return line, list(p._lines)
        if p.poll() is not None:
            time.sleep(0.2)
            return None, list(getattr(p, "_lines", []))
        time.sleep(0.1)
    return None, list(getattr(p, "_lines", []))


def stop_host(p):
    try:
        if p.poll() is None and p.stdin:
            p.stdin.write("stop\n")
            p.stdin.flush()
    except Exception:
        pass
    try:
        p.wait(timeout=4)
    except Exception:
        kill_tree(p.pid)


def fresh_dirs(scenario):
    base = os.path.join(HERE, scenario)
    dirs = {}
    for r in ("A", "B"):
        d = os.path.join(base, r)
        if os.path.isdir(d):
            shutil.rmtree(d, ignore_errors=True)   # 清陈旧 sidecar/日志，防跨轮污染
        os.makedirs(os.path.join(d, "logs"), exist_ok=True)
        dirs[r] = d
    return dirs


def kill_leftovers():
    """清本批自有残留（instance_host / 8770-8790 桥 / 4106,4116 核）——绝不碰人类进程。"""
    ps = ("Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'instance_host.py' } "
          "| ForEach-Object { '' + $_.ProcessId + '|' + $_.ParentProcessId }")
    p = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                       capture_output=True, creationflags=NO_WINDOW)
    raw = (p.stdout or b"")
    txt = raw.decode("utf-8", "replace")
    for line in txt.splitlines():
        parts = line.strip().split("|")
        if len(parts) == 2 and parts[0].isdigit():
            kill_tree(int(parts[0]))
    for port in list(range(BRIDGE_PORT, BRIDGE_PORT + 21)) + [K_A, K_B]:
        pid = port_owner(port)
        if pid:
            kill_only(pid)


def reset_lock():
    try:
        os.remove(LOCK_PATH)
    except OSError:
        pass


def cleanup_all(procs):
    for p in procs:
        try:
            if p.poll() is None:
                kill_tree(p.pid)
        except Exception:
            pass
    time.sleep(0.5)
    kill_leftovers()


def session_id_from(body):
    try:
        obj = json.loads(body)
        return (obj.get("data") or {}).get("id")
    except Exception:
        return None


def kernel_has_session(port, sid):
    r = http("GET", f"http://127.0.0.1:{port}/session")
    return bool(r.get("ok")) and sid in (r.get("body") or "")


def write_raw(scenario, rec):
    path = os.path.join(EVID, f"{scenario}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=2)
    print(f"[ctrl] wrote {path}", flush=True)
    return path


# ---- 场景 ---------------------------------------------------------------------
def scenario_red():
    """红（改前码）：A old(桥+BridgeGuardian) + B red_attach（无守护）→ 杀 A 整树 → B 失明。"""
    reset_lock()
    dirs = fresh_dirs("red")
    procs = {}
    rec = {"scenario": "red", "code": "改前（无 SharedBridgeSupervisor）",
           "started": time.strftime("%Y-%m-%d %H:%M:%S")}
    ka, ka_ok = start_kernel(K_A, os.path.join(dirs["A"], "kerdata"), os.path.join(dirs["A"], "ker_stdout.log"))
    kb, kb_ok = start_kernel(K_B, os.path.join(dirs["B"], "kerdata"), os.path.join(dirs["B"], "ker_stdout.log"))
    procs["kerA"], procs["kerB"] = ka, kb
    rec["kernels"] = {"A_ok": ka_ok, "B_ok": kb_ok, "A_pid": ka.pid, "B_pid": kb.pid}

    a = start_host("A", "old", dirs)
    procs["A"] = a
    ready_a, _ = wait_host_ready(a, 60, "A")
    up = wait_health(BRIDGE_PORT, True, 60)
    rec["A_host"] = {"ready": ready_a, "bridge_up_s": up,
                     "bridge_pid": port_owner(BRIDGE_PORT),
                     "bridge_parent_pid": proc_parent(port_owner(BRIDGE_PORT) or -1),
                     "sidecar": read_sidecar(os.path.join(dirs["A"], "logs", "bridge_instance.json"))}
    b = start_host("B", "red_attach", dirs)
    procs["B"] = b
    ready_b, _ = wait_host_ready(b, 30, "B")
    rec["B_host"] = {"ready": ready_b}

    create = http("POST", f"http://127.0.0.1:{BRIDGE_PORT}/api/session", body={})
    sid = session_id_from(create.get("body", ""))
    rec["session_created_before_A_close"] = {"resp": create, "sid": sid,
                                             "visible_in_B_kernel": kernel_has_session(K_B, sid) if sid else None}

    a_pid = a.pid
    kill_tree(a_pid)
    t_dead = wait_health(BRIDGE_PORT, False, 15)
    time.sleep(10)  # 观察窗口：无守护是否自愈
    still = health(BRIDGE_PORT)
    b_req = http("POST", f"http://127.0.0.1:{BRIDGE_PORT}/api/session", body={}, timeout=6)
    rec["after_A_close"] = {
        "A_host_pid": a_pid,
        "bridge_detected_dead_s": t_dead,
        "bridge_pid_after": port_owner(BRIDGE_PORT),
        "bridge_after_window": still,
        "B_request": b_req,
        "B_sidecar_exists": os.path.isfile(os.path.join(dirs["B"], "logs", "bridge_instance.json")),
        "verdict": "RED: A关→B失明（无重起）" if (port_owner(BRIDGE_PORT) is None and not b_req.get("ok")) else "未失明",
    }
    rec["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    write_raw("red", rec)
    cleanup_all([a, b, ka, kb])
    reset_lock()
    return rec


def scenario_green():
    """绿（改后码）：A supervised + B supervised → 杀 A 整树 → B 守护互斥重起（指向 B 核）→ 会话可见。"""
    reset_lock()
    dirs = fresh_dirs("green")
    rec = {"scenario": "green", "code": "改后（SharedBridgeSupervisor）",
           "started": time.strftime("%Y-%m-%d %H:%M:%S")}
    ka, ka_ok = start_kernel(K_A, os.path.join(dirs["A"], "kerdata"), os.path.join(dirs["A"], "ker_stdout.log"))
    kb, kb_ok = start_kernel(K_B, os.path.join(dirs["B"], "kerdata"), os.path.join(dirs["B"], "ker_stdout.log"))
    rec["kernels"] = {"A_ok": ka_ok, "B_ok": kb_ok, "A_pid": ka.pid, "B_pid": kb.pid}

    a = start_host("A", "supervised", dirs)
    ready_a, _ = wait_host_ready(a, 60, "A")
    up = wait_health(BRIDGE_PORT, True, 60)
    rec["A_host"] = {"ready": ready_a, "bridge_up_s": up, "bridge_pid": port_owner(BRIDGE_PORT),
                     "sidecar": read_sidecar(os.path.join(dirs["A"], "logs", "bridge_instance.json"))}

    b = start_host("B", "supervised", dirs)
    ready_b, _ = wait_host_ready(b, 60, "B")
    rec["B_host"] = {"ready": ready_b,
                     "listeners_8770": listeners().get(BRIDGE_PORT, [])}

    create = http("POST", f"http://127.0.0.1:{BRIDGE_PORT}/api/session", body={})
    sid = session_id_from(create.get("body", ""))
    rec["session"] = {"sid": sid, "resp": create,
                      "visible_in_B_kernel_before": kernel_has_session(K_B, sid) if sid else None}

    a_pid = a.pid
    bridge_before = port_owner(BRIDGE_PORT)
    kill_tree(a_pid)
    t_dead = wait_health(BRIDGE_PORT, False, 15)
    t0 = time.time()
    t_heal = wait_health(BRIDGE_PORT, True, 40)
    heal_pid = port_owner(BRIDGE_PORT)
    b_healthz = health(BRIDGE_PORT)
    b_req = http("POST", f"http://127.0.0.1:{BRIDGE_PORT}/api/session", body={})
    sid2 = session_id_from(b_req.get("body", ""))
    b_sc = read_sidecar(os.path.join(dirs["B"], "logs", "bridge_instance.json"))
    rec["after_A_close_heal"] = {
        "A_host_pid": a_pid,
        "bridge_pid_before": bridge_before,
        "bridge_detected_dead_s": t_dead,
        "healed_within_s": t_heal,
        "heal_elapsed_s": round(time.time() - t0, 2),
        "bridge_pid_after": heal_pid,
        "bridge_pid_changed": heal_pid != bridge_before,
        "heal_bridge_healthz": b_healthz,
        "B_request_after_heal": b_req,
        "new_sid": sid2,
        "new_sid_in_B_kernel": kernel_has_session(K_B, sid2) if sid2 else None,
        "orig_sid_visible_in_B_kernel_after": kernel_has_session(K_B, sid) if sid else None,
        "B_sidecar_after_heal": b_sc,
        "bridge_kernel_target_is_B": bool(b_sc) and b_sc.get("kernelBaseUrl") == f"http://127.0.0.1:{K_B}",
        "listeners_8770": listeners().get(BRIDGE_PORT, []),
    }
    rec["verdict"] = (
        "GREEN: A关→B自愈（互斥重起，桥指向B核，会话可见）"
        if (t_heal is not None and b_req.get("ok")
            and rec["after_A_close_heal"]["bridge_kernel_target_is_B"]
            and rec["after_A_close_heal"]["orig_sid_visible_in_B_kernel_after"])
        else "GREEN_FAIL")
    rec["B_events"] = [e.get("event") for e in read_events(os.path.join(dirs["B"], "guardian_events.log"))]
    rec["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    write_raw("green", rec)
    stop_host(b)
    stop_host(a)
    cleanup_all([a, b, ka, kb])
    reset_lock()
    return rec


def scenario_brain_split(mode_pair):
    """脑裂用例：两存活实例（A 首启 + B attach），仅杀桥 → 两端守护同时检测 → 只应产生一个桥。

    mode_pair: ('supervised','supervised') 为绿；('ablate_lock','ablate_lock') 为消融（摘互斥）。
    """
    reset_lock()
    name = "brain_split" if mode_pair[0] == "supervised" else "ablate_lock"
    dirs = fresh_dirs(name)
    rec = {"scenario": name, "modes": list(mode_pair),
           "started": time.strftime("%Y-%m-%d %H:%M:%S")}
    kb, kb_ok = start_kernel(K_B, os.path.join(dirs["B"], "kerdata"), os.path.join(dirs["B"], "ker_stdout.log"))
    rec["kernel_B"] = {"ok": kb_ok, "pid": kb.pid}

    a = start_host("A", mode_pair[0], dirs)
    ready_a, _ = wait_host_ready(a, 60, "A")
    up = wait_health(BRIDGE_PORT, True, 60)
    b = start_host("B", mode_pair[1], dirs)
    ready_b, _ = wait_host_ready(b, 60, "B")
    rec["hosts"] = {"A_ready": ready_a, "B_ready": ready_b, "bridge_up_s": up}
    rec["pre_kill_bridge_pid"] = port_owner(BRIDGE_PORT)

    # 仅杀桥（A、B 宿主均存活）→ 两端守护同时检测
    bp = port_owner(BRIDGE_PORT)
    kill_only(bp)
    t_dead = wait_health(BRIDGE_PORT, False, 15)
    t_heal = wait_health(BRIDGE_PORT, True, 40)
    time.sleep(5)  # 观察窗口：确认无第二桥残留
    in_range = listeners_in_range(BRIDGE_PORT, BRIDGE_PORT + 20)
    rec["race"] = {
        "killed_bridge_pid": bp,
        "detected_dead_s": t_dead,
        "recovered_s": t_heal,
        "bridge_owner_after": port_owner(BRIDGE_PORT),
        "listeners_in_range_8770_8790": in_range,
        "bridge_count": sum(len(v) for v in in_range.values()),
        "A_host_alive": a.poll() is None,
        "B_host_alive": b.poll() is None,
    }
    # 断言：绿 → 恰一个桥；消融（无互斥）→ ≥2 个桥（红）
    cnt = rec["race"]["bridge_count"]
    if mode_pair[0] == "supervised":
        rec["verdict"] = "GREEN: 互斥有效，恰一个桥" if (t_heal is not None and cnt == 1) else f"GREEN_FAIL(cnt={cnt})"
    else:
        rec["verdict"] = "ABLATION_RED: 摘互斥 → 多桥（脑裂）" if cnt >= 2 else f"ABLATION_NO_EFFECT(cnt={cnt})"
    rec["A_events"] = [e.get("event") for e in read_events(os.path.join(dirs["A"], "guardian_events.log"))]
    rec["B_events"] = [e.get("event") for e in read_events(os.path.join(dirs["B"], "guardian_events.log"))]
    rec["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    write_raw(name, rec)
    stop_host(b)
    stop_host(a)
    cleanup_all([a, b, kb])
    reset_lock()
    return rec


def scenario_ablate_restart():
    """消融（摘重起）：A supervised + B ablate_restart（重起置空）→ 杀 A 整树 → B 仍失明（回红）。"""
    reset_lock()
    dirs = fresh_dirs("ablate_restart")
    rec = {"scenario": "ablate_restart", "started": time.strftime("%Y-%m-%d %H:%M:%S")}
    kb, kb_ok = start_kernel(K_B, os.path.join(dirs["B"], "kerdata"), os.path.join(dirs["B"], "ker_stdout.log"))
    a = start_host("A", "supervised", dirs)
    ready_a, _ = wait_host_ready(a, 60, "A")
    wait_health(BRIDGE_PORT, True, 60)
    b = start_host("B", "ablate_restart", dirs)
    ready_b, _ = wait_host_ready(b, 60, "B")
    rec["hosts"] = {"A_ready": ready_a, "B_ready": ready_b, "kernel_B_ok": kb_ok}
    a_pid = a.pid
    kill_tree(a_pid)
    t_dead = wait_health(BRIDGE_PORT, False, 15)
    time.sleep(12)
    still = health(BRIDGE_PORT)
    breq = http("POST", f"http://127.0.0.1:{BRIDGE_PORT}/api/session", body={}, timeout=6)
    rec["after_A_close"] = {"A_host_pid": a_pid, "detected_dead_s": t_dead,
                            "bridge_after_window": still, "B_request": breq,
                            "bridge_pid_after": port_owner(BRIDGE_PORT)}
    rec["verdict"] = ("ABLATION_RED: 摘重起 → B仍失明"
                      if (port_owner(BRIDGE_PORT) is None and not breq.get("ok"))
                      else "ABLATION_NO_EFFECT")
    rec["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    write_raw("ablate_restart", rec)
    stop_host(b)
    stop_host(a)
    cleanup_all([a, b, kb])
    reset_lock()
    return rec


def scenario_sidecar():
    """陈旧 sidecar 清理：预置 ready:true 但 healthz 不符的 sidecar → 守护重起前应清并写新件。"""
    reset_lock()
    dirs = fresh_dirs("sidecar")
    sc_path = os.path.join(dirs["B"], "logs", "bridge_instance.json")
    os.makedirs(os.path.dirname(sc_path), exist_ok=True)
    stale = {"schemaVersion": "1.0.0", "ready": True, "pid": 999999,
             "bridgeHost": "127.0.0.1", "bridgePort": BRIDGE_PORT,
             "kernelBaseUrl": f"http://127.0.0.1:{K_B}", "instanceTag": "B",
             "asOf": "stale"}
    with open(sc_path, "w", encoding="utf-8") as f:
        json.dump(stale, f, ensure_ascii=False, indent=2)
    rec = {"scenario": "sidecar", "stale_sidecar_pre": stale,
           "started": time.strftime("%Y-%m-%d %H:%M:%S")}
    kb, kb_ok = start_kernel(K_B, os.path.join(dirs["B"], "kerdata"), os.path.join(dirs["B"], "ker_stdout.log"))
    b = start_host("B", "supervised", dirs)
    ready_b, _ = wait_host_ready(b, 60, "B")
    up = wait_health(BRIDGE_PORT, True, 60)
    sc_after = read_sidecar(sc_path)
    evs = [e.get("event") for e in read_events(os.path.join(dirs["B"], "guardian_events.log"))]
    rec["result"] = {
        "B_ready": ready_b, "bridge_up_s": up,
        "stale_removed": "sidecar_stale_cleared" in evs,
        "sidecar_after": sc_after,
        "fresh_sidecar_pid_is_bridge": bool(sc_after) and sc_after.get("pid") == port_owner(BRIDGE_PORT),
        "sidecar_not_stale_pid": bool(sc_after) and sc_after.get("pid") != 999999,
        "events": evs,
    }
    rec["verdict"] = ("GREEN: 陈旧 sidecar 已清并写新件"
                      if (rec["result"]["stale_removed"] and rec["result"]["sidecar_not_stale_pid"])
                      else "SIDECAR_FAIL")
    rec["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    write_raw("sidecar", rec)
    stop_host(b)
    cleanup_all([b, kb])
    reset_lock()
    return rec


def main():
    sc = sys.argv[1] if len(sys.argv) > 1 else "all"
    kill_leftovers()          # 起批先清本批残留，防跨轮/跨场景污染
    time.sleep(1)
    out = {}
    if sc in ("red", "all"):
        out["red"] = scenario_red()
    if sc in ("green", "all"):
        out["green"] = scenario_green()
    if sc in ("brain_split", "all"):
        out["brain_split"] = scenario_brain_split(("supervised", "supervised"))
    if sc in ("ablate_lock", "all"):
        out["ablate_lock"] = scenario_brain_split(("ablate_lock", "ablate_lock"))
    if sc in ("ablate_restart", "all"):
        out["ablate_restart"] = scenario_ablate_restart()
    if sc in ("sidecar", "all"):
        out["sidecar"] = scenario_sidecar()
    print(json.dumps({k: v.get("verdict") for k, v in out.items()}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
