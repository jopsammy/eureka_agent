# -*- coding: utf-8 -*-
"""F17 R1 序列编排器（基座 = e51b_sequence.py + e51c_rerun3_sequence.py，多开纪律按 E59/E60 + 手册 E52-4）。

流程/run：ensure_bridge（8770 共享桥自管，基座 e51c 同口径）→ reset Data 种子 →
api-server-config-cache 对齐 23335 → 清 runtime_ports_f17.json →
launch（系统 node 优先；EUREKA_API_PORT=23335 钉口——期望口==实际口，消除渲染层寻址分叉
〔pilot textarea 缺席根因〕）→ 等 runtime_ports_f17.json + 自有 CDP target →
渲染层 module-top 波次静默（计数语义，免疫 isRunning 心跳假不静默）→ f17_r1_run_arm.py →
shutdown_own（只杀自己 node 树）→ STATUS.md 锁追加一行 → 25s 缓冲。

纪律：
- 共享实例（5173/9333/4096/8770-8772 一族）零触碰；本实例端口全由端口谱顺延/free_scan 自取。
  桥 attach 健康共享桥，不自起第二座、不杀他实例桥（E60 U-4 纪律）；23333 人类正式服永不触碰。
- 受控种子：f17_userdata 首次从 e51_userdata 整体复制（含 Data_seed/Local Storage），
  每 run 仅复原 Data/（agents.db 等），localStorage 跨 run 稳定（onboarding 已置标）。
用法：python f17_r1_seq.py A1 A2 B1 ...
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

HERE = Path(r"d:\eureka_agent\test_reports\f17_r1")
PY = sys.executable
USER_DATA = Path(r"d:\eureka_agent\test_reports\f17_userdata")
SEED_SRC = Path(r"d:\eureka_agent\test_reports\e51_userdata")
STATUS_FILE = HERE / "STATUS.md"

# 钉口值 = f17_userdata 种子 api-server-config-cache 实值（23335）；
# 避开 23333（人类正式服）/23334（共享 dev 历史口）——冷环境不吸口，热环境不互杀。
API_PIN = 23335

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
    "EUREKA_INSTANCE_TAG": "f17",
    "EUREKA_DEV_USER_DATA": str(USER_DATA),
    "EUREKA_RUNTIME_PORTS_FILE": r"d:\eureka_agent\test_reports\runtime_ports_f17.json",
    "EUREKA_API_PORT": str(API_PIN),
    "EUREKA_BRIDGE_EXTERNAL": "1",   # 显式声明桥外部托管（与 dev 默认一致，防误判主进程代管）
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
    shutil.copytree(SEED_SRC, USER_DATA, ignore=shutil.ignore_patterns("logs", "__pycache__"))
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
    """自管桥 8770（http_ok(/healthz) 探活；attach 健康共享桥优先，不起第二座、不杀他实例桥）。
    基座 e51c 同口径：PYTHONPATH=modules;工程根，python -m modules.模块0_核适配层.u0_http_bridge。
    缺桥 ⇒ GetHistory/消息中转全失效（STARTUP §一：消息/历史一律经 8770）。
    A0x8 红证（2026-10-05 mt5）：单次 healthz 2s 超时 ⇒ 误判缺桥 ⇒ spawn 重复桥（8770 被共享桥
    占用，重复桥自取 8772）⇒ 双桥共写治理账 ⇒ 重复桥 18:38:38 首轮治理周期后静默死 ⇒
    app 侧 ECONNREFUSED:8772 ⇒ kernel LLM（经桥）retry×11 ⇒ session.error ⇒ 轮超时。
    加硬：① 探活 5×（3s 超时/10s 间隔）后才 spawn；② spawn 后验证自有进程仍活 + healthz；
    ③ 30s 未健康 ⇒ 中止序列（不进注定失败的 run，避免烧 10min/run 的死局）。"""
    global _bridge_proc
    for i in range(5):
        try:
            r = requests.get("http://127.0.0.1:8770/healthz", timeout=3)
            if r.status_code == 200:
                log("bridge: already healthy (shared, attach, untouched)")
                return True
        except Exception:  # noqa: BLE001
            pass
        if i < 4:
            time.sleep(10)
    log("bridge: 共享桥 8770 探活 5×失败 ⇒ spawn 自管桥")
    logf = open(HERE / "bridge_f17.log", "ab")
    benv = dict(os.environ)
    benv["PYTHONPATH"] = r"d:\eureka_agent\modules;d:\eureka_agent"
    _bridge_proc = subprocess.Popen(
        [PY, "-m", "modules.模块0_核适配层.u0_http_bridge"], cwd=r"d:\eureka_agent",
        env=benv, stdout=logf, stderr=subprocess.STDOUT)
    (HERE / "bridge_f17.pid").write_text(str(_bridge_proc.pid), encoding="utf-8")
    for _ in range(30):
        time.sleep(1)
        if _bridge_proc.poll() is not None:
            log(f"bridge: spawned pid={_bridge_proc.pid} 提前退出 rc={_bridge_proc.returncode}"
                f"（疑双桥共写治理账冲突，见 bridge_f17.log）——中止序列")
            return False
        # A0x9：桥可绑 8770-8779 顺延口——按自有 PID 归属 + healthz 接受（非只盯 8770）
        for bp in range(8770, 8780):
            if port_owned_by(bp, _bridge_proc.pid):
                try:
                    rr = requests.get(f"http://127.0.0.1:{bp}/healthz", timeout=2)
                    if rr.status_code == 200:
                        log(f"bridge: spawned pid={_bridge_proc.pid} healthy on {bp}")
                        return True
                except Exception:  # noqa: BLE001
                    continue
    log("bridge: spawn 后 30s 未健康（8770-8779 无自有口过 healthz）——中止序列；stderr 见 bridge_f17.log")
    return False


def stop_bridge():
    """只回收本序列自己 spawn 的桥（attach 的共享桥不动）。"""
    global _bridge_proc
    if _bridge_proc and _bridge_proc.pid:
        subprocess.run(["taskkill", "/PID", str(_bridge_proc.pid), "/T", "/F"],
                       capture_output=True)
        log(f"bridge: own pid={_bridge_proc.pid} stopped")
        _bridge_proc = None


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
    br = ensure_bridge()
    status_append(f"[seq] 序列启动 tags={' '.join(tags)} bridge={'OK' if br else 'FAILED'} "
                  f"node={NODE_DIR} api_pin={API_PIN}")
    if not br:
        stop_bridge()   # A0x9：abort 路径回收自起桥（防泄漏成下一序列的假阳性源）
        status_append("[seq] 序列中止：桥不可用（A0x8 加硬——不进注定失败的 run）")
        log("sequence aborted: bridge unavailable")
        return 3
    for tag in tags:
        arm = tag[0].upper()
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
            try:
                r = subprocess.run(
                    [PY, str(HERE / "f17_r1_run_arm.py"), "--arm", arm, "--run", run_no, "--tag", tag]
                    + (["--pilot"] if tag == "A0" else []),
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
