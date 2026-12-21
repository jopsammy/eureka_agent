# -*- coding: utf-8 -*-
"""U-4b 探针控制器（只读勘察支线；零产品码改动）。

对端 = 桥/核生命周期 + 多开寻址 + 崩溃恢复求值（确定性机制 + 活体链路）。
手法：3（真进程 kill，受控）+ 7（变因对照：A 树杀 / A 非树杀 / 仅杀桥）。

观测面：sidecar(bridge_instance.json) / netstat 第二证据源 / A guardian events /
        桥宿主父子关系(CIM) / A 核 & B 核各自的 /session 真相 / 消费方寻址解析。

受控终止手段（严禁 kill 人类自有 Cherry Studio PID 24952 / 端口 23333）：
  F1  仅杀 A 的桥进程（8770 owner）——A guardian 存活
  F2  杀 A 宿主整树（taskkill /T /F）——等价「A 实例关闭」，桥随树死
  F3  杀 A 宿主非树（taskkill /F）——等价「A 编排进程崩溃」，桥成孤儿

raw 落本目录（test_reports/u4b_probe_20261003/）。
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TEST_REPORTS = os.path.dirname(HERE)
ROOT = os.path.dirname(TEST_REPORTS)
sys.path.insert(0, TEST_REPORTS)
sys.path.insert(0, ROOT)

NODE_BIN = None  # 不用 node；核直接 opencode.exe
OPENCODE = os.path.join(
    ROOT, "opencode", "packages", "opencode", "dist",
    "opencode-windows-x64", "bin", "opencode.exe")
PY = sys.executable
MODULES = os.path.join(ROOT, "modules")

BRIDGE_PORT = 8770
K_A = 4106        # A 核（offset 10）
K_B = 4116        # B 核（offset 20）

A = os.path.join(HERE, "A")
B = os.path.join(HERE, "B")
for d in (A, B, os.path.join(A, "logs"), os.path.join(B, "logs"),
          os.path.join(HERE, "kerA"), os.path.join(HERE, "kerB")):
    os.makedirs(d, exist_ok=True)


def jdump(name, obj):
    p = os.path.join(HERE, name)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    print(f"[ctrl] wrote {p}", flush=True)
    return p


def http(method, url, body=None, timeout=8):
    data = json.dumps(body).encode() if body is not None else None
    h = {"Content-Type": "application/json"}
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode("utf-8", "replace")
            return {"ok": 200 <= r.status < 300, "status": r.status,
                    "elapsed_ms": int((time.time() - t0) * 1000),
                    "body": raw[:2000]}
    except urllib.error.HTTPError as e:
        return {"ok": False, "status": e.code,
                "elapsed_ms": int((time.time() - t0) * 1000),
                "body": e.read(1000).decode("utf-8", "replace")}
    except Exception as e:
        return {"ok": False, "status": None,
                "elapsed_ms": int((time.time() - t0) * 1000),
                "error": f"{type(e).__name__}: {e}"}


def listeners():
    p = subprocess.run(["netstat", "-ano"], capture_output=True,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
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


def proc_parent(pid):
    try:
        p = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             f"(Get-CimInstance Win32_Process -Filter 'ProcessId={pid}').ParentProcessId"],
            capture_output=True, text=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        s = p.stdout.strip()
        return int(s) if s.isdigit() else None
    except Exception:
        return None


def proc_cmd(pid):
    try:
        p = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             f"(Get-CimInstance Win32_Process -Filter 'ProcessId={pid}').CommandLine"],
            capture_output=True, text=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return p.stdout.strip()
    except Exception:
        return ""


def read_sidecar(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def a_env():
    e = dict(os.environ)
    e["EUREKA_PROJECT_ROOT"] = ROOT
    e["PYTHONPATH"] = MODULES
    e["EUREKA_BRIDGE_HOST"] = "127.0.0.1"
    e["EUREKA_BRIDGE_PORT"] = str(BRIDGE_PORT)
    e["EUREKA_KERNEL_BASE_URL"] = f"http://127.0.0.1:{K_A}"
    e["EUREKA_BRIDGE_LOG_DIR"] = os.path.join(A, "logs")
    e["EUREKA_BRIDGE_SIDECAR_PATH"] = os.path.join(A, "logs", "bridge_instance.json")
    e["EUREKA_BRIDGE_STDERR_PATH"] = os.path.join(A, "bridge_stderr.log")
    e["EUREKA_BRIDGE_GUARDIAN_EVENTS"] = os.path.join(A, "guardian_events.log")
    return e


def b_sidecar_path():
    return os.path.join(B, "logs", "bridge_instance.json")


def start_kernel(port, datadir, logpath):
    f = open(logpath, "w", encoding="utf-8")
    e = dict(os.environ)
    e["OPENCODE_DATA_DIR"] = datadir
    proc = subprocess.Popen([OPENCODE, "serve", "--port", str(port)],
                            cwd=ROOT, env=e, stdout=f, stderr=subprocess.STDOUT)
    t0 = time.time()
    while time.time() - t0 < 40:
        if http("GET", f"http://127.0.0.1:{port}/session").get("status") is not None:
            return proc, True
        time.sleep(0.5)
    return proc, False


def kill_tree(pid):
    subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"],
                   capture_output=True,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def kill_only(pid):
    subprocess.run(["taskkill", "/PID", str(pid), "/F"],
                   capture_output=True,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def bridge_healthz():
    return http("GET", f"http://127.0.0.1:{BRIDGE_PORT}/healthz")


def wait_bridge_health(within_s, want=True):
    t0 = time.time()
    while time.time() - t0 < within_s:
        ok = bridge_healthz().get("ok")
        if ok == want:
            return round(time.time() - t0, 2)
        time.sleep(0.5)
    return None


def main():
    rec = {"scenarios": {}, "started": time.strftime("%Y-%m-%d %H:%M:%S")}

    # ---- 起 A 核 / B 核 ----
    ka, ka_ok = start_kernel(K_A, os.path.join(HERE, "kerA", "data"),
                             os.path.join(HERE, "kerA_stdout.log"))
    kb, kb_ok = start_kernel(K_B, os.path.join(HERE, "kerB", "data"),
                             os.path.join(HERE, "kerB_stdout.log"))
    rec["kernels"] = {"A_port": K_A, "A_ok": ka_ok, "A_pid": ka.pid,
                      "B_port": K_B, "B_ok": kb_ok, "B_pid": kb.pid}

    # ---- 起 A 宿主（真桥 + 真 guardian）----
    ah = subprocess.Popen([PY, os.path.join(HERE, "a_host.py")], cwd=ROOT,
                          env=a_env(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, encoding="utf-8", errors="replace", bufsize=1)
    ready_t = wait_bridge_health(60, want=True)
    br_pid = port_owner(BRIDGE_PORT)
    host_pid = ah.pid
    rec["A_host"] = {"host_pid": host_pid, "bridge_pid": br_pid,
                     "bridge_ready_s": ready_t,
                     "bridge_parent_pid": proc_parent(br_pid) if br_pid else None,
                     "bridge_cmd": proc_cmd(br_pid) if br_pid else "",
                     "sidecar": read_sidecar(os.path.join(A, "logs", "bridge_instance.json")),
                     "listeners_8770": listeners().get(BRIDGE_PORT, [])}

    # ---- B attach（复刻 start_dev.probe_shared_bridge，真实产品函数）----
    import start_dev  # noqa: E402
    attach, fail_loud = start_dev.probe_shared_bridge(BRIDGE_PORT, b_sidecar_path())
    rec["B_attach"] = {"attach": attach, "fail_loud": fail_loud,
                       "B_sidecar_path": b_sidecar_path(),
                       "B_sidecar_exists": os.path.isfile(b_sidecar_path()),
                       "start_dev_attach_branch": "bridge=None,guardian=None（start_dev.py:355-357 attach 分支）"}

    # ---- Q3/Q4：读写真相源（经 A 桥创建会话 → 落哪个核）----
    # B 的写路径 = POST http://127.0.0.1:8770/api/session（env EUREKA_BRIDGE_BASE_URL 指向共享桥）
    create = http("POST", f"http://127.0.0.1:{BRIDGE_PORT}/api/session", body={})
    a_list = http("GET", f"http://127.0.0.1:{K_A}/session")
    b_list = http("GET", f"http://127.0.0.1:{K_B}/session")
    rec["rw_truthsource"] = {
        "bridge_create_session": create,
        "A_kernel_session_list": a_list,
        "B_kernel_session_list": b_list,
        "bridge_env_kernel_base": "A 桥进程 env EUREKA_KERNEL_BASE_URL=http://127.0.0.1:%d（A 核）" % K_A,
        "consumer_mirror_base_env": "B 的 KERNEL_MIRROR_BASE_URL=env EUREKA_KERNEL_BASE_URL=http://127.0.0.1:%d（B 核）" % K_B,
    }

    # ================= 场景 F1：仅杀 A 桥（A guardian 存活）=================
    br_pid_before = port_owner(BRIDGE_PORT)
    kill_only(br_pid_before)
    t_dead = wait_bridge_health(20, want=False)
    t_back = wait_bridge_health(40, want=True)
    br_pid_after = port_owner(BRIDGE_PORT)
    rec["scenarios"]["F1_kill_bridge_only"] = {
        "bridge_pid_before": br_pid_before,
        "detected_dead_after_s": t_dead,
        "respawned_after_s": t_back,
        "bridge_pid_after": br_pid_after,
        "pid_changed": br_pid_after != br_pid_before,
        "sidecar_after": read_sidecar(os.path.join(A, "logs", "bridge_instance.json")),
        "A_guardian_alive": ah.poll() is None,
        "B_request_after_recovery": http("POST", f"http://127.0.0.1:{BRIDGE_PORT}/api/session", body={}),
    }

    # ================= 场景 F2：杀 A 宿主整树（A 关；桥随树死）=================
    host_pid_now = ah.pid
    kill_tree(host_pid_now)
    time.sleep(2)
    t_dead_f2 = wait_bridge_health(15, want=False)
    time.sleep(8)  # 观察窗口：无 guardian 是否自愈
    still_down = bridge_healthz()
    br_pid_f2 = port_owner(BRIDGE_PORT)
    b_req_f2 = http("POST", f"http://127.0.0.1:{BRIDGE_PORT}/api/session", body={}, timeout=6)
    rec["scenarios"]["F2_A_down_tree"] = {
        "A_host_pid": host_pid_now,
        "bridge_detected_dead_after_s": t_dead_f2,
        "bridge_after_8s": still_down,
        "bridge_pid_after": br_pid_f2,
        "B_request_after_A_down": b_req_f2,
        "B_has_own_guardian": False,
        "B_sidecar_exists": os.path.isfile(b_sidecar_path()),
        "verdict": "A关→B失明" if (br_pid_f2 is None and not b_req_f2.get("ok")) else "未失明(有恢复)",
    }

    # ================= 场景 F3：重启 A 宿主后非树杀（桥成孤儿）=================
    ah2 = subprocess.Popen([PY, os.path.join(HERE, "a_host.py")], cwd=ROOT,
                           env=a_env(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           text=True, encoding="utf-8", errors="replace", bufsize=1)
    ready2 = wait_bridge_health(60, want=True)
    br_pid_f3 = port_owner(BRIDGE_PORT)
    kill_only(ah2.pid)          # 非树：只杀编排进程
    time.sleep(3)
    orphan_alive = bridge_healthz()
    orphan_pid = port_owner(BRIDGE_PORT)
    # 孤儿桥随后死亡 → 无 guardian 是否复活？
    if orphan_pid:
        kill_only(orphan_pid)
    t_dead_f3 = wait_bridge_health(15, want=False)
    time.sleep(8)
    after_f3 = bridge_healthz()
    rec["scenarios"]["F3_A_orphan"] = {
        "A_host_pid": ah2.pid, "restart_ready_s": ready2, "bridge_pid": br_pid_f3,
        "after_nontree_kill_bridge_alive": orphan_alive,
        "orphan_bridge_pid": orphan_pid,
        "orphan_survived_host_crash": bool(orphan_alive.get("ok")),
        "after_orphan_bridge_killed_dead_s": t_dead_f3,
        "bridge_after_8s": after_f3,
        "verdict": "孤儿桥存活但无守护；桥再死后无人复活" if orphan_alive.get("ok") and not after_f3.get("ok") else "其他",
    }

    rec["final_listeners_8770"] = listeners().get(BRIDGE_PORT, [])
    rec["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")

    # 清理自有：A 宿主（若存活）、两核、孤儿桥
    for p in (ah,):
        if p.poll() is None:
            kill_tree(p.pid)
    try:
        ah2.terminate()
    except Exception:
        pass
    rem = port_owner(BRIDGE_PORT)
    if rem:
        kill_only(rem)
    for p in (ka, kb):
        try:
            kill_tree(p.pid)
        except Exception:
            pass
    jdump("u4b_live_probe.json", rec)
    print(json.dumps({k: v.get("verdict") for k, v in rec["scenarios"].items()},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
