# -*- coding: utf-8 -*-
"""F17 R3 序列编排器（基座 = f17_r1_seq.py；R3 = 对抗注入轮 Task 4.2/U-3）。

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

# F17 clump 复现刺探轮（2026-10-06）：自 c/f17_r4c_seq.py 逐字复制 + 最小改动：
#   · HERE/STATUS/RP 落点 → d/；run_arm → d_d_run_arm.py（器械增强版，见其头注）；
#   · 自管桥口动态选空闲（候选 8772~8779，8771 归他支线）——不钉死单口，防与他支线冲突。
HERE = Path(r"d:\eureka_agent\test_reports\f17_r4\d")
PY = sys.executable
USER_DATA = Path(r"d:\eureka_agent\test_reports\f17_r4c_userdata")
SEED_SRC = Path(r"d:\eureka_agent\test_reports\f17_r3_userdata")
STATUS_FILE = HERE / "D_STATUS.md"

# 钉口值 = f17_userdata 种子 api-server-config-cache 实值（23335）；
# 避开 23333（人类正式服）/23334（共享 dev 历史口）——冷环境不吸口，热环境不互杀。
API_PIN = 23335

# R3 自管桥：d/ 刺探轮动态选口（候选 8772~8779 避开共享 8770 段与他支线 8771）
def _pick_free_bridge_port(cands):
    import socket as _s
    for p in cands:
        s = _s.socket(_s.AF_INET, _s.SOCK_STREAM)
        s.settimeout(0.8)
        try:
            if s.connect_ex(("127.0.0.1", p)) != 0:
                return p
        finally:
            s.close()
    return None


BRIDGE_PORT = _pick_free_bridge_port([8776, 8772, 8773, 8774, 8775, 8777, 8778, 8779])
if BRIDGE_PORT is None:
    raise SystemExit("桥候选口 8772~8779 全部被占——中止（不冒绑风险）")


# vite 口：5174 被系统策略占（WinError 10013 实证，2026-10-06）⇒ 从 5175 起动态选空闲+可绑口
def _pick_free_tcp(cands):
    import socket as _s
    for p in cands:
        s = _s.socket(_s.AF_INET, _s.SOCK_STREAM)
        try:
            s.bind(("127.0.0.1", p))
            s.listen(1)
            return p
        except OSError:
            continue
        finally:
            s.close()
    return None


VITE_PORT = _pick_free_tcp([5175, 5176, 5177, 5178, 5180, 5181, 5182, 5183])
if VITE_PORT is None:
    raise SystemExit("vite 候选口 5175+ 全部不可用——中止")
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
    "EUREKA_DEV_USER_DATA": str(USER_DATA),
    "EUREKA_RUNTIME_PORTS_FILE": r"d:\eureka_agent\test_reports\f17_r4\d\runtime_ports.json",
    "EUREKA_API_PORT": str(API_PIN),
    "EUREKA_BRIDGE_EXTERNAL": "1",   # 显式声明桥外部托管（本 seq 自管）
    "EUREKA_BRIDGE_BASE_URL": f"http://127.0.0.1:{BRIDGE_PORT}",  # 实例桥寻址重定向（解析链①）
    "F17R4C_BRIDGE_PORT": str(BRIDGE_PORT),  # run_arm 侧同口（动态选口）
    "EUREKA_VITE_PORT": str(VITE_PORT),      # 5174 被系统占 ⇒ 动态钉 5175+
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


def ensure_bridge():
    """R3 自管桥（钉口 8775 + 独立 sidecar）——注入场景要求桥可杀可恢复，故**不用共享桥**。

    与 R1 的差异（R1 = attach 共享 8770）：本序列必须自己 spawn 桥，实例侧寻址已由
    EUREKA_BRIDGE_BASE_URL 重定向到 8775（解析链①，portSpectrum.ts:392-394）。
    8775 已有监听：healthz 过且 owner = 本 seq 先前 spawn 的桥（重入场景）→ 复用；
    否则 fail-loud 中止（防误绑他实例口 / 杀错进程）。
    sidecar 独立落点（EUREKA_BRIDGE_SIDECAR_PATH）——防覆写共享桥 8770 的缺省
    sidecar（bridge_instance.json）导致共享实例串扰到 8775。"""
    global _bridge_proc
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
        if os.environ.get("D_ST1_TRACE") == "1":
            log("bridge: [ST1] 警告——复用既有桥：trace 门控以该进程启动时 env 为准（可能缺失）")
        return True
    log(f"bridge: spawn 自管桥（钉口 {BRIDGE_PORT}，独立 sidecar）")
    logf = open(HERE / "bridge_f17r4c.log", "ab")
    benv = dict(os.environ)
    benv["PYTHONPATH"] = r"d:\eureka_agent\modules;d:\eureka_agent"
    benv["EUREKA_BRIDGE_PORT"] = str(BRIDGE_PORT)
    benv["EUREKA_BRIDGE_SIDECAR_PATH"] = str(BRIDGE_SIDECAR)
    # F17 R6（2026-10-07）：submission 账本隔离（E59 官方多实例口）——共享账本被
    # f20w3b-7b8m9u 重复 sequence 事件污染（2026-10-06 23:01，跨支线事件）⇒ 新桥启动即崩。
    benv["EUREKA_SUBMISSION_LEDGER_PATH"] = str(HERE / "submission_ledger_r6.jsonl")
    # F17 R6-St1a（2026-10-07）：桥侧全链插桩（env 门控默认 OFF；仅 D_ST1_TRACE=1 时注入）
    if os.environ.get("D_ST1_TRACE") == "1":
        st1p = HERE / "r6" / "st1"
        st1p.mkdir(parents=True, exist_ok=True)
        benv["F17R6_ST1_BRIDGE_TRACE"] = str(st1p / "bridge_trace.jsonl")
    _bridge_proc = subprocess.Popen(
        [PY, "-m", "modules.模块0_核适配层.u0_http_bridge"], cwd=r"d:\eureka_agent",
        env=benv, stdout=logf, stderr=subprocess.STDOUT)
    (HERE / "bridge_f17r4c.pid").write_text(str(_bridge_proc.pid), encoding="utf-8")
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
    """回收本序列自管桥（按 8775 口 owner 精确杀；run_arm 注入 respawn 的桥也在此一并回收）。"""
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
    tags = sys.argv[1:]
    if not tags:
        print("usage: python f17_r1_seq.py A1 A2 B1 ...")
        return 2
    prep_seed()
    results = {}
    # F17 R6-St1a：旧桥 trace 归档（时间戳后缀；防多序列混写进同一文件）
    if os.environ.get("D_ST1_TRACE") == "1":
        tp = HERE / "r6" / "st1" / "bridge_trace.jsonl"
        if tp.exists():
            _ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            tp.rename(tp.with_name(f"bridge_trace_prev_{_ts}.jsonl"))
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
            extra = []
            _u = tag.upper()
            if _u.startswith("X"):
                extra = ["--inject-round", "4", "--kill-delay-s", "2.5", "--down-s", "30.0"]
                extra += ["--flags", "turnSentinel=off"] if _u.startswith("XA") else                          ["--flags", "turnSentinel=clear"]
            elif _u.startswith("YR6OFF"):
                # F17 R6：分帧揭示消融臂（burstReveal=off ⇒ 行为恒等 R5；clump 应复现 = 承重对照）
                extra = ["--sub-rounds", "3,4,5",
                         "--flags", "turnSentinel=clear,frameBudgetSentinel=clear,deltaForceCommit=clear,burstReveal=off"]
            elif _u.startswith("YR6"):
                # F17 R6 修复臂：**必须显式 clear burstReveal**——localStorage 跨 run 持久，
                # 消融臂置 off 后不清 ⇒ 修复臂静默退化为消融形态（runR6C 实证：
                # selfcheck.burstRevealEnabled=false 而 flags 未含 burstReveal）。
                extra = ["--sub-rounds", "3,4,5",
                         "--flags", "turnSentinel=clear,frameBudgetSentinel=clear,deltaForceCommit=clear,burstReveal=clear"]
            elif _u.startswith("Y"):
                extra = ["--sub-rounds", "3,4,5"]
                extra += ["--flags", "deltaForceCommit=off"] if _u.endswith("OFF") else                          ["--flags", "turnSentinel=clear,frameBudgetSentinel=clear,deltaForceCommit=clear"]
            elif _u.startswith("ZB"):
                # F17 R6-St1b/St2：DOM 虚拟化/渲染成本刺探（hook 探针 + 收尾套件；rounds 由 env 控制）
                # F17 R6-B2-P1：fastLane 显式 clear（默认 ON 确定性）；ZB*OFF 尾缀 = 消融臂（fastLane=off）
                # F17 R6-B2-P3：F2/A 退役后默认 OFF；ZBF2ON=回退 F2；ZBAON=回退 A（逐项消融对照用）
                _d = "on" if _u.endswith("F2ON") else "clear"
                _b = "on" if _u.endswith("AON") else "clear"
                _fl = "off" if _u.endswith("OFF") else "clear"
                extra = ["--st1b", "--sub-rounds", "3",
                         "--flags",
                         "turnSentinel=clear,frameBudgetSentinel=clear,deltaForceCommit=" + _d + ",burstReveal=" + _b + ","
                         "segmentedMarkdown=clear,fastTailWrite=clear,fastLane=" + _fl]
            try:
                r = subprocess.run(
                    [PY, str(HERE / "d_d_run_arm.py"), "--arm", arm, "--run", run_no, "--tag", tag]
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
