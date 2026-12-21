# -*- coding: utf-8 -*-
"""F17-U1 序列编排器（基座 = f17_r3_seq.py，R3 自管栈方案的 U1 适配副本）。

相对 R3 的差异（逐条登记，其余逐字节同构）：
  ① 落点：HERE/USER_DATA/RP_FILE/STATUS/桥日志/sidecar 全量收敛到 test_reports/f17_u1/**；
  ② 自管桥口：不再钉死 8775——`pick_bridge_port()` 实测扫 8772~8779（跳过他支线占用的 8771），
     优先 8775（R3 已释放）；选定口注入 EUREKA_BRIDGE_PORT/EUREKA_BRIDGE_BASE_URL/F17U1_BRIDGE_PORT；
  ③ run_arm 目标 = f17_u1_run_arm.py（薄包装，复用 R3 驱动器本体）；
  ④ tag 映射：U* = B 臂 + --sub-rounds 3,4,5（正常轮 + 委派饱和轮的 U-1 live 最小充分组合）；
     A* = A 臂纯文本轮；X*/Y* 保留 R3 语义（本任务不用）。

流程/run：spawn 自管桥 → reset Data 种子 → api-server-config-cache 对齐 23335 → 清 runtime_ports
→ launch → 等 runtime + 自有 CDP target → 渲染层 module-top 波次静默 → run_arm
→ shutdown_own → STATUS.md 锁追加一行 → 25s 缓冲。

纪律：共享实例（5173/9333/8770/23334/4096 一族）零触碰；受控种子 f17_u1_userdata 首次从
f17_userdata 复制；只允许杀自己启动的进程。
用法：python f17_u1_seq.py U1
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import requests

HERE = Path(r"d:\eureka_agent\test_reports\f17_u1")
PY = sys.executable
USER_DATA = Path(r"d:\eureka_agent\test_reports\f17_u1_userdata")
SEED_SRC = Path(r"d:\eureka_agent\test_reports\f17_userdata")
STATUS_FILE = HERE / "STATUS.md"

API_PIN = 23335  # f17 种子实值；避开 23333（人类正式服）/23334（共享 dev）


def pick_bridge_port():
    """实测空闲口扫描：8772~8779（8771 为他支线占用，排除）；优先 8775（R3 已释放）。"""
    order = [8775, 8776, 8777, 8778, 8779, 8772, 8773, 8774]
    for p in order:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(1.0)
        try:
            if s.connect_ex(("127.0.0.1", p)) != 0:
                return p
        finally:
            s.close()
    raise SystemExit("8772~8779 全被占用——自管桥无口可用，序列中止")


BRIDGE_PORT = pick_bridge_port()
BRIDGE_SIDECAR = HERE / "bridge_sidecar.json"
BRIDGE_HEALTHZ = f"http://127.0.0.1:{BRIDGE_PORT}/healthz"
BRIDGE_LOG = HERE / "bridge_f17u1.log"

NODE_CANDIDATES = [
    (r"C:\Program Files\nodejs",),
    (r"C:\Users\jopsa\AppData\Local\Programs\nodejs",),
]


def resolve_node():
    for (d,) in NODE_CANDIDATES:
        node = os.path.join(d, "node.exe")
        npm = os.path.join(d, "node_modules", "npm", "bin", "npm-cli.js")
        if os.path.exists(node) and os.path.exists(npm):
            return node, npm, d
    raise SystemExit("node 不可用（两个候选目录均无 node.exe + npm-cli.js）")


NODE_EXE, NPM_CLI, NODE_DIR = resolve_node()

ENV_OVERRIDES = {
    "EUREKA_PROJECT_ROOT": r"d:\eureka_agent",
    "EUREKA_INSTANCE_TAG": "f17",
    "EUREKA_DEV_USER_DATA": str(USER_DATA),
    "EUREKA_RUNTIME_PORTS_FILE": str(HERE / "runtime_ports.json"),
    "EUREKA_API_PORT": str(API_PIN),
    "EUREKA_BRIDGE_EXTERNAL": "1",
    "EUREKA_BRIDGE_BASE_URL": f"http://127.0.0.1:{BRIDGE_PORT}",
}
RP_FILE = Path(ENV_OVERRIDES["EUREKA_RUNTIME_PORTS_FILE"])


def status_append(line):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(STATUS_FILE, "a", encoding="utf-8") as f:
        f.write(f"- {ts} {line}\n")


def log(msg):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


def prep_seed():
    if (USER_DATA / "Data_seed").exists():
        return
    if not SEED_SRC.exists():
        raise SystemExit(f"种子源缺席：{SEED_SRC}")
    log(f"prep seed: {SEED_SRC} -> {USER_DATA}")
    shutil.copytree(SEED_SRC, USER_DATA, ignore=shutil.ignore_patterns("logs", "__pycache__"))
    log("seed copied")


def reset_session_db():
    d = USER_DATA / "Data"
    seed = USER_DATA / "Data_seed"
    if seed.exists():
        if d.exists():
            shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(seed, d)
    elif d.exists():
        shutil.rmtree(d, ignore_errors=True)


def align_api_port_cache(port=API_PIN):
    p = USER_DATA / "api-server-config-cache.json"
    try:
        cfg = json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return False
    if cfg.get("port") == port:
        return True
    cfg["port"] = port
    p.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    return True


_bridge_proc = None


def ensure_bridge():
    global _bridge_proc
    already = False
    try:
        r = requests.get(BRIDGE_HEALTHZ, timeout=2)
        already = r.status_code == 200
    except Exception:  # noqa: BLE001
        already = False
    if already:
        log(f"bridge: {BRIDGE_PORT} 已有健康监听——复用（清口后重入场景）")
        return True
    log(f"bridge: spawn 自管桥（钉口 {BRIDGE_PORT}，独立 sidecar）")
    logf = open(BRIDGE_LOG, "ab")
    benv = dict(os.environ)
    benv["PYTHONPATH"] = r"d:\eureka_agent\modules;d:\eureka_agent"
    benv["EUREKA_BRIDGE_PORT"] = str(BRIDGE_PORT)
    benv["EUREKA_BRIDGE_SIDECAR_PATH"] = str(BRIDGE_SIDECAR)
    _bridge_proc = subprocess.Popen(
        [PY, "-m", "modules.模块0_核适配层.u0_http_bridge"], cwd=r"d:\eureka_agent",
        env=benv, stdout=logf, stderr=subprocess.STDOUT)
    (HERE / "bridge_f17u1.pid").write_text(str(_bridge_proc.pid), encoding="utf-8")
    for _ in range(30):
        time.sleep(1)
        if _bridge_proc.poll() is not None:
            log(f"bridge: spawned pid={_bridge_proc.pid} 提前退出 rc={_bridge_proc.returncode}"
                f"（{BRIDGE_PORT} 被占？见 {BRIDGE_LOG.name}）——中止序列")
            return False
        try:
            rr = requests.get(BRIDGE_HEALTHZ, timeout=2)
            if rr.status_code == 200:
                log(f"bridge: spawned pid={_bridge_proc.pid} healthy on {BRIDGE_PORT}")
                return True
        except Exception:  # noqa: BLE001
            pass
    log(f"bridge: spawn 后 30s 未健康（{BRIDGE_PORT}）——中止序列")
    return False


def stop_bridge():
    try:
        out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,
                             encoding="utf-8", errors="replace", timeout=20).stdout
    except Exception:  # noqa: BLE001
        out = ""
    owners = sorted({ln.split()[4] for ln in out.splitlines()
                     if len(ln.split()) >= 5 and f":{BRIDGE_PORT}" in ln.split()[1]
                     and ln.split()[3] == "LISTENING"})
    for pid in owners:
        subprocess.run(["taskkill", "/PID", pid, "/T", "/F"], capture_output=True)
        log(f"bridge: own pid={pid} stopped (port {BRIDGE_PORT})")
    if _bridge_proc and _bridge_proc.pid:
        subprocess.run(["taskkill", "/PID", str(_bridge_proc.pid), "/T", "/F"],
                       capture_output=True)
    try:
        BRIDGE_SIDECAR.unlink()
    except OSError:
        pass


def launch(tag):
    logf = open(HERE / f"dev_{tag}.log", "wb")
    env = dict(os.environ)
    env.update(ENV_OVERRIDES)
    env["PATH"] = NODE_DIR + os.pathsep + env.get("PATH", "")
    proc = subprocess.Popen(
        [NODE_EXE, NPM_CLI, "run", "dev"],
        cwd=r"d:\eureka_agent\cherry-studio-v1.9",
        env=env, stdout=logf, stderr=subprocess.STDOUT)
    (HERE / f"dev_{tag}.pid").write_text(str(proc.pid), encoding="utf-8")
    log(f"launched tag={tag} node_pid={proc.pid} node={NODE_EXE}")


def cdp_from_dev_log(tag):
    import re
    try:
        txt = (HERE / f"dev_{tag}.log").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    m = re.findall(r"DevTools listening on ws://[\d.]+:(\d+)", txt)
    return int(m[-1]) if m else None


def port_owned_by(port, pid):
    if not port or not pid:
        return False
    try:
        r = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=20)
    except Exception:  # noqa: BLE001
        return False
    for line in (r.stdout or "").splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[3] == "LISTENING" and parts[4] == str(pid):
            if parts[1].rsplit(":", 1)[-1] == str(port):
                return True
    return False


def read_runtime(tag, timeout_s=300):
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        try:
            data = json.loads(RP_FILE.read_text(encoding="utf-8"))
            ports = dict(data.get("ports") or {})
            inst_pid = data.get("pid")
            cdp = ports.get("cdp") or cdp_from_dev_log(tag)
            if cdp and inst_pid and not port_owned_by(cdp, inst_pid):
                log(f"run {tag}: cdp 候选 {cdp} 非本实例 pid={inst_pid} 持有——拒收续等")
                cdp = None
            if cdp and ports.get("vite"):
                ports["cdp"] = cdp
                return ports
        except Exception:  # noqa: BLE001
            pass
        time.sleep(5)
    return None


def listening(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(1.5)
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()


def wait_cdp_target(cdp_port, timeout_s=300):
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        try:
            tabs = requests.get(f"http://127.0.0.1:{cdp_port}/json/list", timeout=4).json()
            if any(t.get("type") == "page" and t.get("url") for t in tabs):
                return True
        except Exception:  # noqa: BLE001
            pass
        time.sleep(5)
    return False


def shutdown_own(tag, ports):
    pid_file = HERE / f"dev_{tag}.pid"
    if not pid_file.exists():
        log(f"no pid file for tag={tag}")
        return
    node_pid = pid_file.read_text(encoding="utf-8").strip()
    r = subprocess.run(["taskkill", "/PID", node_pid, "/T", "/F"], capture_output=True, text=True)
    log(f"shutdown {tag}: {(r.stdout or '').strip()[:120]} {(r.stderr or '').strip()[:120]}")
    time.sleep(8)
    for name in ("vite", "cdp"):
        p = ports.get(name)
        if p:
            log(f"[own] port {name}={p}: {'STILL LISTENING (check!)' if listening(p) else 'released'}")


def wait_renderer_quiescent(tag, min_wait_s=120.0, quiet_s=30.0, timeout_s=300.0):
    logf = HERE / f"dev_{tag}.log"
    t0 = time.time()
    last_count = -1
    last_change = time.time()
    while time.time() - t0 < timeout_s:
        try:
            with open(logf, "r", encoding="utf-8", errors="replace") as f:
                count = f.read().count("module-top")
        except OSError:
            count = -1
        if count != last_count:
            if count > 0 and last_count <= 0:
                log(f"run {tag}: module-top seen (+{time.time() - t0:.0f}s)")
            last_count, last_change = count, time.time()
        elapsed = time.time() - t0
        if last_count > 0 and time.time() - last_change >= quiet_s and elapsed >= min_wait_s:
            log(f"run {tag}: renderer quiescent (+{elapsed:.0f}s, module-top x{last_count})")
            return True
        time.sleep(5)
    log(f"run {tag}: renderer quiescence TIMEOUT（module-top count={last_count}）——继续")
    return False


def summarize_run_json(tag):
    p = HERE / f"run_{tag}.json"
    if not p.exists():
        p = HERE / f"pilot_{tag}.json"
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return "json=MISSING"
    a = d.get("asserts") or {}
    i7 = "/".join("1" if a.get(k) else "0" for k in
                  ("baseline_pack_ok", "final_pack_ok", "presented_ordered", "stored_eq_recalc"))
    rounds = a.get("rounds_completed", "?")
    raf = a.get("raf_health_ok")
    fatal = " FATAL" if d.get("fatal") else ""
    anom = len(d.get("anomalies") or [])
    return f"I7[{i7}] rounds={rounds} raf={raf} anomalies={anom}{fatal}"


def main():
    tags = sys.argv[1:]
    if not tags:
        print("usage: python f17_u1_seq.py U1 [U2 ...]")
        return 2
    prep_seed()
    results = {}
    br = ensure_bridge()
    status_append(f"[seq] 序列启动 tags={' '.join(tags)} bridge={'OK' if br else 'FAILED'} "
                  f"port={BRIDGE_PORT} node={NODE_DIR} api_pin={API_PIN}")
    if not br:
        stop_bridge()
        status_append("[seq] 序列中止：桥不可用")
        return 3
    for tag in tags:
        first = tag[0].upper()
        arm = "A" if first in ("A", "X") else "B"
        run_no = tag[1:]
        log(f"=== run {tag}: reset seed + launch ===")
        status_append(f"[seq] run {tag} 开始（reset 种子 + launch）")
        reset_session_db()
        apc = align_api_port_cache()
        log(f"run {tag}: api_port_cache_aligned={apc} (pin={API_PIN})")
        try:
            RP_FILE.unlink()
        except OSError:
            pass
        launch(tag)
        ports = read_runtime(tag)
        if not ports:
            log(f"run {tag}: runtime_ports 300s 未出现（启动失败？）")
            results[tag] = "runtime-timeout"
            status_append(f"[seq] run {tag} 失败：runtime-timeout")
            shutdown_own(tag, {})
            time.sleep(25)
            continue
        log(f"run {tag}: ports={ports}")
        ok = wait_cdp_target(ports["cdp"])
        log(f"run {tag}: cdp_target={'OK' if ok else 'TIMEOUT'}")
        if ok:
            wait_renderer_quiescent(tag)
            env = dict(os.environ)
            env.update(ENV_OVERRIDES)
            env["F17U1_BRIDGE_PORT"] = str(BRIDGE_PORT)
            extra = []
            if tag.upper().startswith("X"):
                extra = ["--inject-round", "4", "--kill-delay-s", "6.0", "--down-s", "30.0"]
            elif tag.upper().startswith("U") or tag.upper().startswith("Y"):
                extra = ["--sub-rounds", "3,4,5"]
            try:
                r = subprocess.run(
                    [PY, str(HERE / "f17_u1_run_arm.py"), "--arm", arm, "--run", run_no, "--tag", tag]
                    + extra,
                    timeout=50 * 60, capture_output=True, text=True,
                    encoding="utf-8", errors="replace", cwd=str(HERE), env=env)
                (HERE / f"run_{tag}_stdout.log").write_text(
                    (r.stdout or "") + "\n---STDERR---\n" + (r.stderr or ""), encoding="utf-8")
                log(f"run {tag}: run_arm rc={r.returncode}")
                results[tag] = r.returncode
                status_append(f"[seq] run {tag} 完成 rc={r.returncode} {summarize_run_json(tag)}")
            except subprocess.TimeoutExpired:
                log(f"run {tag}: run_arm TIMEOUT（50min 上限）")
                results[tag] = "timeout"
                status_append(f"[seq] run {tag} 失败：run_arm 50min 超时 {summarize_run_json(tag)}")
        else:
            results[tag] = "cdp-timeout"
            status_append(f"[seq] run {tag} 失败：cdp-timeout")
        log(f"=== run {tag}: shutdown ===")
        shutdown_own(tag, ports)
        time.sleep(25)
    stop_bridge()
    log(f"sequence done: {results}")
    status_append(f"[seq] 序列完毕：{results}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
