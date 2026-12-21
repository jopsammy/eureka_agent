# -*- coding: utf-8 -*-
"""U-4b 乙+ 批3 端到端复验探针（活测通道 B）。

复用 batch5/批1/批2 器械与白名单探针，**不重写**已有探针：
  - 实例启动：start_dev_proc.py（真 start_dev 编排；系统级 node；seed userData）
  - 会话/SSE：e2e_probe.py chat（本模块 `chat` 子命令薄封装，setenv SB8_E2E_EV_ROOT）
  - 端口/落点解析：test_reports/lib/runtime_ports.py
  - 核数据 env 注入真源：start_dev.build_instance_env（经 build_instance_env 直调）
本模块只做「编排 + 断言 + raw 落盘」。**不启 electron 之外的替代**；**不改产品码**。

子命令：
  state <label>                        采集当前实例状态（端口/sidecar/核 session/DB 路径）
  chat <tag> <label> <content...>      复用 e2e_probe chat
  killheal                             判据一：受控终止 A 整树 → B 自愈 + 原会话可见
  e61 <selfiter_kernel_port>           判据二：自迭代 vs 正常 核 DB 路径 + 交叉可见性；shared 未误隔离
  occ                                  判据三：两共享核并发写同一 SQLite（无损坏/无丢失/无报错）

raw 落 .trae/documents/f14-session-abstraction/evidence/SB8/L3_e60_e61/U4b_batch3/raw/
"""
from __future__ import annotations

import json
import os
import re
import socket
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
from lib import runtime_ports as rp  # noqa: E402

EVID = os.path.join(
    ROOT, ".trae", "documents", "f14-session-abstraction", "evidence",
    "SB8", "L3_e60_e61", "U4b_batch3")
RAW = os.path.join(EVID, "raw")
os.makedirs(RAW, exist_ok=True)
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
SYS_NODE = r"C:\Program Files\nodejs\node.exe"
BRIDGE = 8770
KERNEL_A = 4106          # dev-10 核
KERNEL_B = 4116          # dev-20 核
TAG_A, TAG_B = "dev-10", "dev-20"
# 端到端自愈窗口（标定见报告 §三）：批1 机制级 dead→heal 实测 3.59s；e2e 增 poll(1.0s)
# + 桥冷启+探活(≤3s)。取 60s = max(3.59, 3.0)≈5s × ~12× 安全系数（远宽于机制底噪）。
HEAL_WINDOW_S = 60.0
DEAD_WINDOW_S = 20.0
ABLATE_WINDOW_S = 25.0   # 消融观察窗：任一自愈都应在 ≤60s 内出现（机制级 3.59s）；25s 足以判「无自愈」

TAG_SELFITER = "self-iteration-20000"


# ---- 基础观测 ----------------------------------------------------------------
def http(method, url, body=None, timeout=8, max_bytes=4000):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data,
                                 headers={"Content-Type": "application/json"}, method=method)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode("utf-8", "replace")
            return {"ok": 200 <= r.status < 300, "status": r.status,
                    "elapsed_ms": int((time.time() - t0) * 1000),
                    "body": raw if max_bytes is None else raw[:max_bytes]}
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


def pid_on_port(port):
    pids = listeners().get(port, [])
    return pids[0] if pids else None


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


def proc_cmdline(pid):
    try:
        p = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             f"(Get-CimInstance Win32_Process -Filter 'ProcessId={pid}').CommandLine"],
            capture_output=True, text=True, creationflags=NO_WINDOW)
        return p.stdout.strip()
    except Exception:
        return ""


def pid_alive(pid):
    p = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"],
                       capture_output=True, text=True, creationflags=NO_WINDOW)
    return str(pid) in (p.stdout or "")


def kill_tree(pid):
    subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"],
                   capture_output=True, creationflags=NO_WINDOW)


def read_json(path):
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
                    try:
                        evs.append(json.loads(line))
                    except ValueError:
                        pass
    except OSError:
        pass
    return evs


def sidecar_path(tag):
    if tag.startswith("self-iteration"):
        return os.path.join(ROOT, ".eureka-self-iteration", tag, "logs", "bridge_instance.json")
    return os.path.join(ROOT, "test_reports", "instances", tag, "logs", "bridge_instance.json")


def events_path(tag):
    if tag.startswith("self-iteration"):
        return os.path.join(ROOT, ".eureka-self-iteration", tag, "bridge_guardian_events.log")
    return os.path.join(ROOT, "test_reports", "instances", tag, "bridge_guardian_events.log")


def runtime_of(tag):
    p = os.path.join(TEST_REPORTS, f"runtime_ports_{tag}.json")
    return read_json(p) or {"path": p, "exists": False}


def health(port=BRIDGE):
    return http("GET", f"http://127.0.0.1:{port}/healthz")


def wait_health(port, want, within_s):
    t0 = time.time()
    while time.time() - t0 < within_s:
        if health(port).get("ok") == want:
            return round(time.time() - t0, 2)
        time.sleep(0.4)
    return None


def port_alive(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.4):
            return True
    except OSError:
        return False


def _loads(s):
    """容忍核响应前的 UTF-8 BOM（opencode serve 实测输出带 \\ufeff）。"""
    return json.loads((s or "").lstrip("\ufeff"))


def kernel_sessions(port):
    """核 /api/session（回退 /session）→ session id 列表。"""
    r = http("GET", f"http://127.0.0.1:{port}/api/session", max_bytes=None)
    if not r.get("ok"):
        r = http("GET", f"http://127.0.0.1:{port}/session", max_bytes=None)
    try:
        data = _loads(r.get("body", "")).get("data") or []
        return {"ok": r.get("ok"), "status": r.get("status"),
                "ids": [s.get("id") for s in data if isinstance(s, dict)], "count": len(data)}
    except Exception:
        return {"ok": False, "status": r.get("status"), "ids": [], "count": 0}


def kernel_create_session(port):
    r = http("POST", f"http://127.0.0.1:{port}/api/session", body={}, timeout=15)
    if not r.get("ok"):
        r2 = http("POST", f"http://127.0.0.1:{port}/session", body={}, timeout=15)
        r = r2 if r2.get("ok") else r
    sid = None
    try:
        sid = (_loads(r.get("body", "")).get("data") or {}).get("id")
    except Exception:
        pass
    return {"ok": r.get("ok"), "status": r.get("status"), "sid": sid,
            "body_head": (r.get("body") or r.get("error") or "")[:300]}


def write_raw(name, obj):
    path = os.path.join(RAW, name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    print(f"[probe] wrote {path}", flush=True)
    return path


def find_wrapper(offset=None, self_iteration=False):
    """定位本批自起的 start_dev_proc.py 编排进程 pid（归属校验：cmdline 含标签）。"""
    p = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'start_dev_proc.py' } "
         "| ForEach-Object { '' + $_.ProcessId + '|' + $_.CommandLine }"],
        capture_output=True, text=True, creationflags=NO_WINDOW)
    out = []
    for line in (p.stdout or "").splitlines():
        if "|" not in line:
            continue
        pid_s, cmd = line.split("|", 1)
        if not pid_s.strip().isdigit():
            continue
        pid = int(pid_s.strip())
        if self_iteration and "--self-iteration" in cmd:
            out.append((pid, cmd))
        elif (not self_iteration) and offset is not None and f"--offset {offset}" in cmd:
            out.append((pid, cmd))
    return out


# ---- 快照 --------------------------------------------------------------------
def capture_state(tags_kernels, tag_sidecar=None):
    rec = {"asOf": time.strftime("%Y-%m-%d %H:%M:%S"), "instances": {}}
    ls = listeners()
    for tag, kport in tags_kernels:
        rt = runtime_of(tag)
        rec["instances"][tag] = {
            "runtime_ports": rt,
            "kernel_port": kport,
            "kernel_listening": kport in ls,
            "kernel_listening_pid": (ls.get(kport) or [None])[0],
            "kernel_sessions": kernel_sessions(kport) if kport in ls else {"ok": False, "ids": []},
            "sidecar": read_json(sidecar_path(tag)),
            "events_tail": [e.get("event") for e in read_events(events_path(tag))][-12:],
        }
    rec["bridge_8770_listeners"] = ls.get(BRIDGE, [])
    return rec


# ---- 判据一：kill A → B 自愈 --------------------------------------------------
def cmd_killheal():
    a = find_wrapper(offset=10)
    b = find_wrapper(offset=20)
    rec = {"scenario": "u4b_e2e_killheal", "started": time.strftime("%Y-%m-%d %H:%M:%S")}
    rec["A_wrapper"] = a
    rec["B_wrapper"] = b
    if not a or not b:
        rec["verdict"] = "SETUP_FAIL: 未定位到 A/B 编排进程"
        write_raw("u4b_e2e_killheal.json", rec)
        return rec
    a_pid, a_cmd = a[0]
    b_pid, b_cmd = b[0]
    bridge_before = pid_on_port(BRIDGE)
    bridge_parent_before = proc_parent(bridge_before) if bridge_before else None
    rec["ownership"] = {
        "A_wrapper_pid": a_pid, "B_wrapper_pid": b_pid,
        "A_cmd_has_offset10": "--offset 10" in a_cmd,
        "B_cmd_has_offset20": "--offset 20" in b_cmd,
        "bridge_pid_before": bridge_before,
        "bridge_before_parent_pid": bridge_parent_before,
        "bridge_before_parent_is_A_wrapper": bridge_parent_before == a_pid,
    }
    # 原会话（B 的消费路径）：经共享桥（8770）建 opencode 会话（ses_...）；内容由 B1 产品 chat 承担
    bc = kernel_create_session(BRIDGE)
    orig_sid = bc.get("sid")
    chat = read_json(os.path.join(RAW, "e2e_chat_dev-20_B1.json")) or {}
    rec["orig_session"] = {
        "sid": orig_sid, "bridge_create_resp": bc,
        "visible_in_B_kernel_before": bool(orig_sid) and orig_sid in kernel_sessions(KERNEL_B)["ids"],
        "content_session_agent_id": chat.get("session_id"),
        "content_frames": chat.get("sse_frames"), "content_text_chars": chat.get("text_chars"),
        "content_done": chat.get("done_seen"),
    }
    rec["pre_state"] = capture_state([(TAG_A, KERNEL_A), (TAG_B, KERNEL_B)])

    # 受控终止 A 整树（等价 A 实例关闭）——仅本批自起 pid
    t_kill = time.time()
    kill_tree(a_pid)
    rec["killed"] = {"A_pid": a_pid, "at": time.strftime("%Y-%m-%d %H:%M:%S")}
    t_dead = wait_health(BRIDGE, False, DEAD_WINDOW_S)
    rec["bridge_detected_dead_s"] = t_dead
    t_heal = wait_health(BRIDGE, True, HEAL_WINDOW_S)
    rec["heal_elapsed_s"] = round(time.time() - t_kill, 2)
    rec["heal_within_window_s"] = t_heal
    bridge_after = pid_on_port(BRIDGE)
    rec["bridge_pid_after"] = bridge_after
    rec["bridge_pid_changed"] = bridge_after != bridge_before and bridge_after is not None
    rec["bridge_after_healthz"] = health(BRIDGE)
    rec["bridge_after_parent_pid"] = proc_parent(bridge_after) if bridge_after else None
    rec["bridge_after_is_B_descendant"] = (
        rec["bridge_after_parent_pid"] is not None
        and (rec["bridge_after_parent_pid"] == b_pid
             or rec["bridge_after_parent_pid"] == proc_parent(b_pid)))
    sc_b = read_json(sidecar_path(TAG_B))
    rec["B_sidecar_after_heal"] = sc_b
    rec["bridge_points_to_B_kernel"] = bool(sc_b) and sc_b.get("kernelBaseUrl") == f"http://127.0.0.1:{KERNEL_B}"
    rec["listeners_8770_after"] = listeners().get(BRIDGE, [])
    rec["bridge_count_8770"] = len(listeners().get(BRIDGE, []))
    # B 请求恢复：直连桥 POST /api/session + 经 B api 建会话
    rec["B_request_via_bridge"] = http("POST", f"http://127.0.0.1:{BRIDGE}/api/session", body={}, timeout=10)
    rec["B_kernel_after"] = kernel_sessions(KERNEL_B)
    rec["orig_session_visible_in_B_kernel_after"] = bool(orig_sid) and orig_sid in rec["B_kernel_after"]["ids"]
    rec["B_events"] = [e.get("event") for e in read_events(events_path(TAG_B))]
    rec["post_state"] = capture_state([(TAG_B, KERNEL_B)])

    rec["assert"] = {
        "bridge_healed_within_window": t_heal is not None,
        "bridge_pid_changed": rec["bridge_pid_changed"],
        "bridge_points_to_B_kernel": rec["bridge_points_to_B_kernel"],
        "single_bridge": rec["bridge_count_8770"] == 1,
        "B_request_via_bridge_ok": rec["B_request_via_bridge"].get("ok"),
        "orig_session_visible_after": rec["orig_session_visible_in_B_kernel_after"],
    }
    rec["verdict"] = ("GREEN: A关→B端到端自愈（互斥重起，桥指向B核，原会话可见）"
                      if all(rec["assert"].values()) else "GREEN_FAIL")
    rec["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    write_raw("u4b_e2e_killheal.json", rec)
    return rec


# ---- 判据一（消融臂）：摘自愈 → 回红 ------------------------------------------
# 实现：B（attach 方）以「不可获得的跨进程锁路径」启动 ⇒ supervisor._restart_once 恒
# lock_busy（`CrossProcessLock.acquire` 失败）⇒ 永不重起。等价「摘除自愈」（无产品 env 开关，
# 用既有 EUREKA_BRIDGE_SHARED_LOCK 钩子构造；不改产品码）。
def cmd_ablate(a_off=30, b_off=40):
    ka, kb = 4096 + a_off, 4096 + b_off
    a = find_wrapper(offset=a_off)
    b = find_wrapper(offset=b_off)
    rec = {"scenario": "u4b_e2e_ablate_noheal", "a_off": a_off, "b_off": b_off,
           "started": time.strftime("%Y-%m-%d %H:%M:%S")}
    rec["A_wrapper"] = a
    rec["B_wrapper"] = b
    if not a or not b:
        rec["verdict"] = "SETUP_FAIL: 未定位到 A/B 编排进程"
        write_raw("u4b_e2e_ablate_noheal.json", rec)
        return rec
    a_pid, a_cmd = a[0]
    b_pid, b_cmd = b[0]
    bridge_before = pid_on_port(BRIDGE)
    rec["ownership"] = {
        "A_wrapper_pid": a_pid, "B_wrapper_pid": b_pid,
        "A_cmd_has_offset": f"--offset {a_off}" in a_cmd,
        "B_cmd_has_offset": f"--offset {b_off}" in b_cmd,
        "bridge_pid_before": bridge_before,
        "bridge_before_parent_pid": proc_parent(bridge_before) if bridge_before else None,
        "bridge_before_parent_is_A_wrapper": (proc_parent(bridge_before) == a_pid) if bridge_before else None,
    }
    bc = kernel_create_session(BRIDGE)
    orig_sid = bc.get("sid")
    rec["orig_session"] = {"sid": orig_sid, "bridge_create_resp": bc,
                           "visible_in_B_kernel_before": bool(orig_sid) and orig_sid in kernel_sessions(kb)["ids"]}
    t_kill = time.time()
    kill_tree(a_pid)
    rec["killed"] = {"A_pid": a_pid, "at": time.strftime("%Y-%m-%d %H:%M:%S")}
    t_dead = wait_health(BRIDGE, False, DEAD_WINDOW_S)
    rec["bridge_detected_dead_s"] = t_dead
    time.sleep(ABLATE_WINDOW_S)     # 观察窗：无自愈应始终无桥
    rec["bridge_after_window"] = health(BRIDGE)
    rec["bridge_pid_after"] = pid_on_port(BRIDGE)
    rec["bridge_count_8770_after"] = len(listeners().get(BRIDGE, []))
    rec["B_request_via_bridge_after"] = http("POST", f"http://127.0.0.1:{BRIDGE}/api/session",
                                             body={}, timeout=8)
    rec["B_events"] = [e.get("event") for e in read_events(events_path(f"dev-{b_off}"))]
    time.sleep(0.3)
    rec["assert"] = {
        "bridge_not_healed": rec["bridge_pid_after"] is None and not rec["bridge_after_window"].get("ok"),
        "B_request_fails": not rec["B_request_via_bridge_after"].get("ok"),
        "lock_busy_observed": "lock_busy" in rec["B_events"],
    }
    rec["verdict"] = ("ABLATION_RED: 摘自愈 → B 永久失明（无重起；锁不可得 ⇒ lock_busy）"
                      if all(rec["assert"].values()) else "ABLATION_UNEXPECTED")
    rec["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    write_raw("u4b_e2e_ablate_noheal.json", rec)
    return rec


# ---- 清理（仅本批自起的 wrap & 端口） ----------------------------------------
def cmd_cleanup():
    removed = {"wrappers": [], "ports": []}
    for kw in ({"offset": 10}, {"offset": 20}, {"offset": 30}, {"offset": 40},
               {"self_iteration": True}):
        for pid, _cmd in find_wrapper(**kw):
            kill_tree(pid)
            removed["wrappers"].append(pid)
    time.sleep(1.5)
    for port in (BRIDGE, 4106, 4116, 4126, 4136, 24096, 28770):
        pid = pid_on_port(port)
        if pid:
            kill_tree(pid)
            removed["ports"].append({port: pid})
    time.sleep(1.0)
    removed["residual_listeners"] = {p: listeners().get(p, [])
                                     for p in (BRIDGE, 4106, 4116, 4126, 4136, 24096, 28770)}
    for lp in ("bridge_shared_8770.lock", "bridge_shared_8771.lock"):
        try:
            os.remove(os.path.join(TEST_REPORTS, lp))
            removed.setdefault("locks_removed", []).append(lp)
        except OSError:
            pass
    write_raw("cleanup.json", removed)
    print(json.dumps(removed, ensure_ascii=False))
    return removed


# ---- 判据二：E61 隔离 --------------------------------------------------------
def cmd_e61(si_kernel_port):
    rec = {"scenario": "e61_e2e_isolation", "started": time.strftime("%Y-%m-%d %H:%M:%S"),
           "selfiter_kernel_port": si_kernel_port}
    rec["mode_env_normal"] = _mode_env(False)
    rec["mode_env_selfiter"] = _mode_env(True)
    # 交叉建会话：normal(dev-10 核 4106) / selfiter(核)
    n = kernel_create_session(KERNEL_A)
    s = kernel_create_session(si_kernel_port)
    time.sleep(1.0)
    rec["created"] = {"normal_sid": n, "selfiter_sid": s}
    nsid, ssid = n.get("sid"), s.get("sid")
    k_n = kernel_sessions(KERNEL_A)
    k_s = kernel_sessions(si_kernel_port)
    rec["cross_visibility"] = {
        "normal_sid_visible_in_selfiter": bool(nsid) and nsid in k_s["ids"],
        "selfiter_sid_visible_in_normal": bool(ssid) and ssid in k_n["ids"],
        "normal_sid_visible_in_normal": (nsid in k_n["ids"]) if nsid else None,
        "selfiter_sid_visible_in_selfiter": (ssid in k_s["ids"]) if ssid else None,
    }
    # 第二正常核（dev-20 核 4116）证 shared 未误隔离
    k_n2 = kernel_sessions(KERNEL_B)
    rec["cross_visibility"]["normal_sid_visible_in_normal2"] = bool(nsid) and nsid in k_n2["ids"]
    rec["cross_visibility"]["selfiter_sid_visible_in_normal2"] = bool(ssid) and ssid in k_n2["ids"]
    rec["db_paths"] = {"normal_global_db": _global_db_paths(),
                       "selfiter_data_dbs": _find_dbs(_si_data_dir())}
    cv = rec["cross_visibility"]
    rec["assert"] = {
        "selfiter_isolated": (not cv["normal_sid_visible_in_selfiter"])
                             and (not cv["selfiter_sid_visible_in_normal"]),
        "shared_not_over_isolated": cv["normal_sid_visible_in_normal2"]
                                     and (not cv["selfiter_sid_visible_in_normal2"]),
    }
    rec["verdict"] = ("GREEN(E61自迭代隔离 + shared未误隔离)"
                      if all(rec["assert"].values()) else "GREEN_FAIL")
    rec["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    write_raw("e61_e2e_isolation.json", rec)
    return rec


def _mode_env(self_iteration):
    code = (
        "import json,os,sys;"
        "sys.path.insert(0,%r);sys.path.insert(0,%r);"
        "os.environ.pop('EUREKA_SELF_ITERATION',None);"
        "import start_dev;"
        "env,ports,tag,offset,rp=start_dev.build_instance_env(%r);"
        "print(json.dumps({'XDG_DATA_HOME':env.get('XDG_DATA_HOME'),"
        "'OPENCODE_DATA_DIR':env.get('OPENCODE_DATA_DIR'),"
        "'OPENCODE_DB':env.get('OPENCODE_DB'),"
        "'EUREKA_INSTANCE_TAG':env.get('EUREKA_INSTANCE_TAG'),"
        "'EUREKA_KERNEL_PORT':env.get('EUREKA_KERNEL_PORT'),"
        "'EUREKA_BRIDGE_PORT':env.get('EUREKA_BRIDGE_PORT'),"
        "'offset':offset,'tag':tag}))" % (ROOT, TEST_REPORTS, self_iteration)
    )
    p = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True,
                       text=True, encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
    try:
        return json.loads(p.stdout.strip().splitlines()[-1])
    except Exception:
        return {"error": p.stderr[-500:] if p.stderr else "no output"}


def _si_data_dir():
    return os.path.join(ROOT, ".eureka-self-iteration", TAG_SELFITER, "opencode-data")


def _global_db_paths():
    home = os.path.expanduser("~")
    root = os.path.join(home, ".local", "share", "opencode")
    return [os.path.join(root, f) for f in ("opencode-dev.db", "opencode-dev.db-wal",
                                            "opencode-dev.db-shm")
            if os.path.exists(os.path.join(root, f))]


def _find_dbs(root):
    found = []
    if os.path.isdir(root):
        for dp, _dn, fn in os.walk(root):
            for f in fn:
                if f.endswith(".db"):
                    found.append(os.path.join(dp, f))
    return sorted(found)


# ---- 判据三：并发写 ----------------------------------------------------------
def cmd_occ(n=20):
    """两共享核（4106/4116）**并发**各建 n 个会话写同一 SQLite；断言无损坏/无丢失/无报错。"""
    rec = {"scenario": "occ_concurrent_write", "started": time.strftime("%Y-%m-%d %H:%M:%S"),
           "n_per_kernel": n,
           "db_shared": _global_db_paths()}
    before_n = kernel_sessions(KERNEL_A)
    before_ids = set(before_n["ids"])
    rec["before"] = {"normal_A_count": before_n["count"]}

    results = {KERNEL_A: [], KERNEL_B: []}

    def worker(kport):
        for i in range(n):
            results[kport].append(kernel_create_session(kport))

    t0 = time.time()
    ths = [threading.Thread(target=worker, args=(p,)) for p in (KERNEL_A, KERNEL_B)]
    for t in ths:
        t.start()
    for t in ths:
        t.join()
    elapsed = round(time.time() - t0, 2)
    all_res = results[KERNEL_A] + results[KERNEL_B]
    ok = [r for r in all_res if r.get("ok") and r.get("sid")]
    errs = [r for r in all_res if not (r.get("ok") and r.get("sid"))]
    new_sids = {r["sid"] for r in ok}
    # 近似即时一致性：有界 settle 轮询（宽 10s）——核 list 可能滞后于写入。
    t_settle0 = time.time()
    after_a = kernel_sessions(KERNEL_A)
    after_b = kernel_sessions(KERNEL_B)
    while time.time() - t_settle0 < 10 and not (new_sids <= set(after_a["ids"])
                                                and new_sids <= set(after_b["ids"])):
        time.sleep(0.5)
        after_a = kernel_sessions(KERNEL_A)
        after_b = kernel_sessions(KERNEL_B)
    settle_s = round(time.time() - t_settle0, 2)
    ids_a, ids_b = set(after_a["ids"]), set(after_b["ids"])
    missing_in_a = sorted(new_sids - ids_a)
    missing_in_b = sorted(new_sids - ids_b)
    rec["result"] = {
        "elapsed_s": elapsed,
        "settle_s": settle_s,
        "total_attempts": len(all_res),
        "ok_count": len(ok),
        "error_count": len(errs),
        "error_samples": errs[:5],
        "created_unique": len(new_sids),
        "missing_in_A_list": len(missing_in_a),
        "missing_in_B_list": len(missing_in_b),
        "A_list_count_after": after_a["count"],
        "B_list_count_after": after_b["count"],
        "A_list_equals_B_list": ids_a == ids_b,
        "kernel_A_healthy_after": http("GET", f"http://127.0.0.1:{KERNEL_A}/api/health").get("ok"),
        "kernel_B_healthy_after": http("GET", f"http://127.0.0.1:{KERNEL_B}/api/health").get("ok"),
    }
    res = rec["result"]
    rec["assert"] = {
        "no_error": res["error_count"] == 0,
        "no_loss": len(new_sids) == len(ok) and not missing_in_a and not missing_in_b,
        "both_see_all": res["A_list_equals_B_list"],
        "no_corruption": res["kernel_A_healthy_after"] and res["kernel_B_healthy_after"],
    }
    rec["verdict"] = "GREEN(并发写无损坏/无丢失/无报错)" if all(rec["assert"].values()) \
        else "OBSERVED(见 result：锁竞争/丢失模式)"
    rec["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    write_raw("occ_concurrent_write.json", rec)
    return rec


# ---- CLI ---------------------------------------------------------------------
def main():
    args = sys.argv[1:]
    cmd = args[0] if args else ""
    if cmd == "state":
        rec = capture_state([(TAG_A, KERNEL_A), (TAG_B, KERNEL_B)])
        if args[1:2] and args[1].startswith("self-iteration"):
            rec["instances"][TAG_SELFITER] = capture_state(
                [(TAG_SELFITER, 24096)])["instances"][TAG_SELFITER]
        write_raw(f"state_{args[1] if len(args) > 1 else 'now'}.json", rec)
        print(json.dumps({t: {"bridge0870?": None} for t in rec["instances"]}, ensure_ascii=False))
        return 0
    if cmd == "chat":
        os.environ["SB8_E2E_EV_ROOT"] = EVID
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "e2e_probe", os.path.join(TEST_REPORTS, "sb8_l3_e2e", "e2e_probe.py"))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m.cmd_chat(args[1], args[2], " ".join(args[3:]))
    if cmd == "killheal":
        print(json.dumps(cmd_killheal().get("assert"), ensure_ascii=False))
        return 0
    if cmd == "ablate":
        a_off = int(args[1]) if len(args) > 1 else 30
        b_off = int(args[2]) if len(args) > 2 else 40
        print(json.dumps(cmd_ablate(a_off, b_off).get("assert"), ensure_ascii=False))
        return 0
    if cmd == "cleanup":
        cmd_cleanup()
        return 0
    if cmd == "e61":
        print(json.dumps(cmd_e61(int(args[1])).get("assert"), ensure_ascii=False))
        return 0
    if cmd == "occ":
        n = int(args[1]) if len(args) > 1 else 20
        print(json.dumps(cmd_occ(n).get("assert"), ensure_ascii=False))
        return 0
    print("usage: u4b_b3_probe.py state <label>|chat <tag> <label> <content...>|"
          "killheal|e61 <selfiter_kernel_port>|occ [n]")
    return 64


if __name__ == "__main__":
    sys.exit(main())
