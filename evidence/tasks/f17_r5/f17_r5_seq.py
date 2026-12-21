# -*- coding: utf-8 -*-
"""F17 R5 B1 序列编排器（基座 = f17_r4c_seq.py；R5-B1 = M7 终态合成里程碑 live）。

流程/run：spawn 自管桥（**钉口 8775 + 独立 sidecar**，不用共享桥——注入须可杀自有桥；
实例侧 EUREKA_BRIDGE_BASE_URL 重定向全部桥寻址到 8775）→ reset Data 种子 →
api-server-config-cache 对齐 23335 → 清 runtime_ports → launch → 等 runtime + 自有 CDP target →
渲染层 module-top 波次静默 → f17_r3_run_arm.py（tag 前缀定形态：X*=通道断连注入 / Y*=翻涌饱和 /
A*,B*=R1 原样臂）→ shutdown_own → STATUS.md 锁追加一行 → 25s 缓冲。

纪律：
- 共享实例（5173/9333/23334 + 共享桥 8770 一族）零触碰；本实例桥 = 自管 8775（可杀可恢复）。
- 受控种子：f17_r3_userdata 首次从 f17_userdata 整体复制（R1 已用的成熟种子：onboarding 置标 +
  deepseek provider 种子 + api cache 23335），每 run 仅复原 Data/。
用法：python f17_r3_seq.py X1 X2 Y1 ...
"""
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import requests

HERE = Path(r"d:\eureka_agent\test_reports\f17_r5")
PY = sys.executable
USER_DATA = Path(r"d:\eureka_agent\test_reports\f17_r5_userdata")
SEED_SRC = Path(r"d:\eureka_agent\test_reports\f17_r4c_userdata")
STATUS_FILE = HERE / "STATUS.md"

# 钉口值 = f17_userdata 种子 api-server-config-cache 实值（23335）；
# 避开 23333（人类正式服）/23334（共享 dev 历史口）——冷环境不吸口，热环境不互杀。
API_PIN = 23335

# R3 自管桥：钉口（避开共享桥 8770-8772 段与他支线扫描段；B6 改 8796——8777 疑遭跨支线清理误杀，
# 8796 在默认 scan_limit(20) 之外，env 钉死不经扫描）
BRIDGE_PORT = 8796
# B6/XR6：故障注入代理监听 BRIDGE_PORT，真桥在其上游（8806）——仅 XR6 tag 启用
UPSTREAM_BRIDGE_PORT = 8806
XR6_MODE = False
XR6_DROP_PROMPTS = 1
XR6_DROP_PROMPT_INDEX = 4   # B6：XR6 注入轮 = r4（丢第 4 条 prompt；勿丢首条=r1）
# B6：隔离 submission 账本（E59 EUREKA_SUBMISSION_LEDGER_PATH——多实例各写各自账本）。
# 背景（2026-10-06 23:01 跨支线事件）：共享账本被 f20w3b-7b8m9u 重复 sequence 事件污染
# ⇒ 一切新桥启动在 settle_recovery 阶段崩（SubmissionStoreError）。自管桥按 E59 官方
# 多实例设计隔离到私有账本（初始空），不再读共享账本。
PRIVATE_LEDGER = HERE / "submission_ledger_f17r5.jsonl"
BRIDGE_SIDECAR = HERE / "bridge_sidecar.json"
BRIDGE_HEALTHZ = f"http://127.0.0.1:{BRIDGE_PORT}/healthz"

# 系统 node 优先（e51b2 实证：user 目录 node 安装受损 Access-denied 2026-10-02；系统 node v24.11.1 全链路验证过）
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
    "EUREKA_INSTANCE_TAG": "f17",   # 与 R1 同构（port_spectrum offset 行为一致）；runtime 文件已单列
    "EUREKA_VITE_PORT": "5175",     # F17 R5 B1：5174 本机 OS 级 EACCES（探针实证）→ 钉 5175
    "EUREKA_DEV_USER_DATA": str(USER_DATA),
    "EUREKA_RUNTIME_PORTS_FILE": r"d:\eureka_agent\test_reports\f17_r5\runtime_ports.json",
    "EUREKA_API_PORT": str(API_PIN),
    "EUREKA_BRIDGE_EXTERNAL": "1",   # 显式声明桥外部托管（本 seq 自管 8796）
    "EUREKA_BRIDGE_BASE_URL": f"http://127.0.0.1:{BRIDGE_PORT}",  # R3：实例桥寻址重定向（解析链①）
    "F17R5_BRIDGE_PORT": str(BRIDGE_PORT),  # B6：run_arm 自管桥口同步（勿与实例寻址漂移）
    "EUREKA_SUBMISSION_LEDGER_PATH": str(PRIVATE_LEDGER),  # B6：账本隔离（E59 官方多实例口）
}
RP_FILE = Path(ENV_OVERRIDES["EUREKA_RUNTIME_PORTS_FILE"])


def status_append(line):
    """STATUS.md 追加（中断韧性唯一进度接口）。单写者（seq）+ 短行 ⇒ 纯 append 即安全；
    曾用 msvcrt 字节区锁，a+ 模式锁位语义踩坑（pilot 红证 LK_UNLCK Permission denied），退回简朴实现。"""
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(STATUS_FILE, "a", encoding="utf-8") as f:
        f.write(f"- {ts} {line}\n")


def log(msg):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


def prep_seed():
    """一次性：f17_userdata 从 e51_userdata 受控复制（排除 logs/运行时缓存大件）。"""
    if (USER_DATA / "Data_seed").exists():
        return
    if not SEED_SRC.exists():
        raise SystemExit(f"种子源缺席：{SEED_SRC}")
    log(f"prep seed: {SEED_SRC} -> {USER_DATA}")
    shutil.copytree(SEED_SRC, USER_DATA, ignore=shutil.ignore_patterns(
        "logs", "__pycache__", "Cache", "Code Cache", "GPUCache", "Crashpad",
        "DawnGraphiteCache", "DawnWebGPUCache", "GrShaderCache", "ShaderCache", "Partitions"))
    log("seed copied")


def reset_session_db():
    """每 run 前 Data/ 复原到 Data_seed（A/B 起点逐字节同构）。"""
    d = USER_DATA / "Data"
    seed = USER_DATA / "Data_seed"
    if seed.exists():
        if d.exists():
            shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(seed, d)
    elif d.exists():
        shutil.rmtree(d, ignore_errors=True)


def align_api_port_cache(port=API_PIN):
    """启动前把 api-server-config-cache.json 期望口对齐钉口值（基座 e51c 同口径；
    消除 ConfigManager fallback 读陈旧持久值覆写实际口 ⇒ getStatus 假口 ⇒ 渲染层打错口）。"""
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
_xr6_proxy_proc = None


def _spawn_u0_bridge(port, sidecar, logfile):
    logf = open(logfile, "ab")
    benv = dict(os.environ)
    benv["PYTHONPATH"] = r"d:\eureka_agent\modules;d:\eureka_agent"
    benv["EUREKA_BRIDGE_PORT"] = str(port)
    benv["EUREKA_BRIDGE_SIDECAR_PATH"] = str(sidecar)
    benv["EUREKA_SUBMISSION_LEDGER_PATH"] = str(PRIVATE_LEDGER)  # B6：账本隔离
    return subprocess.Popen(
        [PY, "-m", "modules.模块0_核适配层.u0_http_bridge"], cwd=r"d:\eureka_agent",
        env=benv, stdout=logf, stderr=subprocess.STDOUT)


def ensure_bridge():
    """R3 自管桥（钉口 {BRIDGE_PORT} + 独立 sidecar）——注入场景要求桥可杀可恢复，故**不用共享桥**。

    XR6 模式（B6）：8777 = 故障注入代理（首条 prompt 伪丢弃 + flap 控制面），真桥 spawn 于
    8787；实例侧 EUREKA_BRIDGE_BASE_URL 指向 8777（proxy 全量转发）。其余 tag 不变（8777 直连）。
    """
    global _bridge_proc, _xr6_proxy_proc
    if XR6_MODE:
        # 真桥 8787
        try:
            rr = requests.get(f"http://127.0.0.1:{UPSTREAM_BRIDGE_PORT}/healthz", timeout=2)
            up_ok = rr.status_code == 200
        except Exception:  # noqa: BLE001
            up_ok = False
        if not up_ok:
            log(f"bridge[XR6]: spawn 真桥（上游 {UPSTREAM_BRIDGE_PORT}）")
            _bridge_proc = _spawn_u0_bridge(
                UPSTREAM_BRIDGE_PORT, HERE / "bridge_upstream_sidecar.json",
                HERE / "bridge_f17r5.log")
            (HERE / "bridge_f17r5.pid").write_text(str(_bridge_proc.pid), encoding="utf-8")
            for _ in range(30):
                time.sleep(1)
                if _bridge_proc.poll() is not None:
                    log(f"bridge[XR6]: 真桥提前退出 rc={_bridge_proc.returncode}——中止")
                    return False
                try:
                    if requests.get(f"http://127.0.0.1:{UPSTREAM_BRIDGE_PORT}/healthz",
                                    timeout=2).status_code == 200:
                        log(f"bridge[XR6]: 真桥 pid={_bridge_proc.pid} healthy on {UPSTREAM_BRIDGE_PORT}")
                        break
                except Exception:  # noqa: BLE001
                    pass
            else:
                log("bridge[XR6]: 真桥 30s 未健康——中止")
                return False
        else:
            log(f"bridge[XR6]: 上游 {UPSTREAM_BRIDGE_PORT} 已有健康监听——复用")
        # 代理 8777
        log(f"bridge[XR6]: spawn 故障注入代理 {BRIDGE_PORT} -> {UPSTREAM_BRIDGE_PORT}")
        proxylog = open(HERE / "xr6_proxy.log", "ab")
        _xr6_proxy_proc = subprocess.Popen(
            [PY, str(HERE / "xr6_bridge_proxy.py"), "--port", str(BRIDGE_PORT),
             "--upstream-port", str(UPSTREAM_BRIDGE_PORT),
             "--drop-prompt-index", str(XR6_DROP_PROMPT_INDEX),
             "--state-file", str(HERE / "xr6_proxy_state.json")],
            cwd=str(HERE), stdout=proxylog, stderr=subprocess.STDOUT)
        (HERE / "xr6_proxy.pid").write_text(str(_xr6_proxy_proc.pid), encoding="utf-8")
        for _ in range(30):
            time.sleep(1)
            if _xr6_proxy_proc.poll() is not None:
                log(f"bridge[XR6]: 代理提前退出 rc={_xr6_proxy_proc.returncode}——中止")
                return False
            try:
                st = requests.get(f"http://127.0.0.1:{BRIDGE_PORT}/__xr6/state", timeout=2)
                hz = requests.get(BRIDGE_HEALTHZ, timeout=2)
                if st.status_code == 200 and hz.status_code == 200:
                    log(f"bridge[XR6]: 代理 pid={_xr6_proxy_proc.pid} healthy（state+healthz 均通）")
                    return True
            except Exception:  # noqa: BLE001
                pass
        log("bridge[XR6]: 代理 30s 未健康——中止")
        return False
    already = False
    try:
        r = requests.get(BRIDGE_HEALTHZ, timeout=2)
        already = r.status_code == 200
    except Exception:  # noqa: BLE001
        already = False
    if already:
        # 归属校验：owner 必须是 python（桥），且 8775 非共享段——冷启动重入才接受
        import re as _re
        try:
            out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,
                                 encoding="utf-8", errors="replace", timeout=20).stdout
        except Exception:  # noqa: BLE001
            out = ""
        owners = [ln.split()[4] for ln in out.splitlines()
                  if len(ln.split()) >= 5 and f":{BRIDGE_PORT}" in ln.split()[1]
                  and ln.split()[3] == "LISTENING"]
        log(f"bridge: 8775 已有健康监听 owners={sorted(set(owners))}——复用（注入 kill 按 owner 归属杀）")
        return True
    log(f"bridge: spawn 自管桥（钉口 {BRIDGE_PORT}，独立 sidecar）")
    _bridge_proc = _spawn_u0_bridge(BRIDGE_PORT, BRIDGE_SIDECAR, HERE / "bridge_f17r5.log")
    (HERE / "bridge_f17r5.pid").write_text(str(_bridge_proc.pid), encoding="utf-8")
    for _ in range(30):
        time.sleep(1)
        if _bridge_proc.poll() is not None:
            log(f"bridge: spawned pid={_bridge_proc.pid} 提前退出 rc={_bridge_proc.returncode}"
                f"（8775 被占？见 bridge_f17r3.log）——中止序列")
            return False
        try:
            rr = requests.get(BRIDGE_HEALTHZ, timeout=2)
            if rr.status_code == 200:
                log(f"bridge: spawned pid={_bridge_proc.pid} healthy on {BRIDGE_PORT}")
                return True
        except Exception:  # noqa: BLE001
            pass
    log(f"bridge: spawn 后 30s 未健康（{BRIDGE_PORT} 未过 healthz）——中止序列；stderr 见 bridge_f17r3.log")
    return False


def stop_bridge():
    """回收本序列自管桥（按口 owner 精确杀；run_arm 注入 respawn 的桥也在此一并回收）。

    XR6 模式：同时回收代理（8777）与真桥（8787）。
    """
    global _xr6_proxy_proc
    ports = [BRIDGE_PORT] + ([UPSTREAM_BRIDGE_PORT] if XR6_MODE else [])
    try:
        out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,
                             encoding="utf-8", errors="replace", timeout=20).stdout
    except Exception:  # noqa: BLE001
        out = ""
    for port in ports:
        owners = sorted({ln.split()[4] for ln in out.splitlines()
                         if len(ln.split()) >= 5 and f":{port}" in ln.split()[1]
                         and ln.split()[3] == "LISTENING"})
        for pid in owners:
            subprocess.run(["taskkill", "/PID", pid, "/T", "/F"], capture_output=True)
            log(f"bridge: own pid={pid} stopped (port {port})")
    if _bridge_proc and _bridge_proc.pid:
        subprocess.run(["taskkill", "/PID", str(_bridge_proc.pid), "/T", "/F"],
                       capture_output=True)
    if _xr6_proxy_proc and _xr6_proxy_proc.pid:
        subprocess.run(["taskkill", "/PID", str(_xr6_proxy_proc.pid), "/T", "/F"],
                       capture_output=True)
    for f in (BRIDGE_SIDECAR, HERE / "bridge_upstream_sidecar.json"):
        try:
            f.unlink()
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
    """dev_{tag}.log 的 DevTools listening 行 = Chromium 自报 CDP ws 端点（权威兜底）。
    红证（A0' pilot）：runtime 文件可携 cdp:null 落盘（主进程早写 + merge 不覆写既有键）。"""
    import re
    try:
        txt = (HERE / f"dev_{tag}.log").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    m = re.findall(r"DevTools listening on ws://[\d.]+:(\d+)", txt)
    return int(m[-1]) if m else None


def port_owned_by(port, pid):
    """候选口 LISTENING owner ∈ {pid}（本实例 electron main）校验——防 cdp:null 静默回退
    9333 ⇒ attach 共享实例渲染层（跨实例驱动事故；CDP 单点纪律）。"""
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
    """本实例 CDP 口（free_scan）独占 ⇒ 任意非空 page URL 即为就绪
    （vite sequential 记谱期望口，实际可顺延 5173→5174，不能按 runtime 口过滤）。"""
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
    """等渲染层 module-top 波次静默（A0 红证：全新实例首启 ~4min 内多次 vite 全量 reload——
    module-top 迟到 + tailwind hmr 波次；30s 固定等待会让 run 被中途 reload 砸掉）。
    判据 = module-top 出现且计数稳定 quiet_s 且总等待 ≥ min_wait_s。
    A0 红证②（器械假静默）：旧体积判据被 [ApiServer] isRunning 0.5s 心跳永久击败
    （日志永不静默 ⇒ 必等满 900s）；且渲染层失联 = 日志静默会骗过体积判据。
    改用 module-top 计数语义（心跳不产生 module-top 行）。"""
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
    log(f"run {tag}: renderer quiescence TIMEOUT（module-top count={last_count}）——继续（run_arm 自有响应门兜底）")
    return False


def summarize_run_json(tag):
    """run 结果摘要（STATUS 行用）：rc + I7 四项 + rounds + raf + 关键异常计数。"""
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
    global XR6_MODE
    tags = sys.argv[1:]
    if not tags:
        print("usage: python f17_r1_seq.py A1 A2 B1 ...")
        return 2
    XR6_MODE = tags[0].upper().startswith("XR6")
    prep_seed()
    results = {}
    br = ensure_bridge()
    status_append(f"[seq] 序列启动 tags={' '.join(tags)} bridge={'OK' if br else 'FAILED'} "
                  f"node={NODE_DIR} api_pin={API_PIN}")
    if not br:
        stop_bridge()   # A0x9：abort 路径回收自起桥（防泄漏成下一序列的假阳性源）
        status_append("[seq] 序列中止：桥不可用（A0x8 加硬——不进注定失败的 run）")
        log("sequence aborted: bridge unavailable")
        return 3
    for tag in tags:
        first = tag[0].upper()
        arm = "A" if first in ("A", "X") else "B"   # X 臂 = A 臂 + 注入；Y 臂 = B 臂变体
        run_no = re.sub(r"[^0-9]", "", tag) or "1"
        # B6：逐 run 桥形态切换（XR6=代理伪丢弃模式；其余=直连自管桥）
        want_xr6 = tag.upper().startswith("XR6")
        if want_xr6 != XR6_MODE:
            log(f"bridge: 模式切换 XR6={XR6_MODE} -> {want_xr6}（回收旧桥后重起）")
            stop_bridge()
            XR6_MODE = want_xr6
            if not ensure_bridge():
                results[tag] = "bridge-fail"
                status_append(f"[seq] run {tag} 失败：桥模式切换失败")
                continue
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
            log(f"run {tag}: runtime_ports_f17.json 300s 未出现（启动失败？）")
            results[tag] = "runtime-timeout"
            status_append(f"[seq] run {tag} 失败：runtime-timeout（runtime_ports 300s 未出现）")
            shutdown_own(tag, {})
            time.sleep(25)
            continue
        log(f"run {tag}: ports={ports}")
        ok = wait_cdp_target(ports["cdp"])
        log(f"run {tag}: cdp_target={'OK' if ok else 'TIMEOUT'}")
        if ok:
            # churn 静默（module-top 计数语义；免疫 isRunning 心跳）——取代体积静默（A0 红证②）
            wait_renderer_quiescent(tag)
            env = dict(os.environ)
            env.update(ENV_OVERRIDES)
            # R3 tag 前缀 → 注入形态映射：X*=通道断连（r4 kill 桥）；Y*=翻涌饱和（B 臂多轮委派）
            # B6 扩展：XR1 默认（kill 30s）；XR1OFF=消融回红；XR2=busy 续帧（8s 短断+长提示）；
            # XR6=代理伪丢弃+flap；XR7=二次打断；XR9=人类停止（down 窗内点击）。
            extra = []
            _u = tag.upper()
            # 注意：必须显式 clear connectionRecovery——localStorage 跨 run 持久，
            # XR1OFF 置 off 后若不清，后续 run 会静默变消融形态（B6 实证：XR2 首跑中招）。
            _CLEAR = ("turnSentinel=clear,deltaForceCommit=clear,frameBudgetSentinel=clear,"
                      "connectionRecovery=clear")
            if _u.startswith("XR1OFF"):
                extra = ["--inject-round", "4", "--kill-delay-s", "1.2", "--down-s", "30.0",
                         "--flags", _CLEAR + ",connectionRecovery=off"]
            elif _u.startswith("XR8"):
                # 正常轮 0 误伤（无注入）；B6 重跑（首跑被跨支线桥事件污染）
                extra = ["--flags", _CLEAR]
            elif _u.startswith("XR6"):
                extra = ["--inject-round", "4", "--inject-mode", "fakedrop",
                         "--kill-delay-s", "1.2", "--down-s", "3.0",
                         "--flags", _CLEAR]
            elif _u.startswith("XR2"):
                # B6 二次标定：短断窗 2.5s + kill_delay 0.5 ⇒ 桥回时核仍在跑（busy 续帧形态）
                extra = ["--inject-round", "4", "--kill-delay-s", "0.5", "--down-s", "2.5",
                         "--long-prompt", "--flags", _CLEAR]
            elif _u.startswith("XR7"):
                extra = ["--inject-round", "4", "--kill-delay-s", "1.2", "--down-s", "12.0",
                         "--second-kill-s", "4.0", "--long-prompt",
                         "--flags", _CLEAR]
            elif _u.startswith("XR9"):
                extra = ["--inject-round", "4", "--kill-delay-s", "1.2", "--down-s", "30.0",
                         "--stop-recovery-s", "8.0", "--flags", _CLEAR]
            elif _u.startswith("X"):
                if _u.startswith("XA"):
                    extra = ["--inject-round", "4", "--kill-delay-s", "1.2", "--down-s", "30.0",
                             "--flags", "turnSentinel=off"]
                else:
                    extra = ["--inject-round", "4", "--kill-delay-s", "1.2", "--down-s", "30.0",
                             "--flags", _CLEAR]
            elif _u.startswith("Y"):
                extra = ["--sub-rounds", "3,4,5"]
                extra += ["--flags", "deltaForceCommit=off"] if _u.endswith("OFF") else                          ["--flags", "turnSentinel=clear,frameBudgetSentinel=clear,deltaForceCommit=clear"]
            try:
                r = subprocess.run(
                    [PY, str(HERE / "f17_r5_run_arm.py"), "--arm", arm, "--run", run_no, "--tag", tag]
                    + extra,
                    timeout=50 * 60, capture_output=True, text=True,
                    encoding="utf-8", errors="replace", cwd=str(HERE), env=env)
                (HERE / f"run_{tag}_stdout.log").write_text(
                    (r.stdout or "") + "\n---STDERR---\n" + (r.stderr or ""), encoding="utf-8")
                log(f"run {tag}: run_arm rc={r.returncode}（run_{tag}_stdout.log / run json）")
                results[tag] = r.returncode
                status_append(f"[seq] run {tag} 完成 rc={r.returncode} {summarize_run_json(tag)}")
            except subprocess.TimeoutExpired:
                log(f"run {tag}: run_arm TIMEOUT（50min 上限）")
                results[tag] = "timeout"
                status_append(f"[seq] run {tag} 失败：run_arm 50min 超时 {summarize_run_json(tag)}")
        else:
            results[tag] = "cdp-timeout"
            status_append(f"[seq] run {tag} 失败：cdp-timeout（CDP target 300s 未出现）")
        log(f"=== run {tag}: shutdown ===")
        shutdown_own(tag, ports)
        time.sleep(25)
    stop_bridge()
    log(f"sequence done: {results}")
    status_append(f"[seq] 序列完毕：{results}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
