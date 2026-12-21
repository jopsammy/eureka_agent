# -*- coding: utf-8 -*-
"""E51-b 第二轮扩容实验：序列编排器（系统 node + IndexedDB 种子复原）。

与第一轮 e51b_sequence.py 的差异（显式登记）：
1. launch 走 e51b2_launch_dev.py（系统级 node；用户级 node 已损坏）。
2. 每 run 前除 Data 复原外，追加 **IndexedDB 复原**（IndexedDB_seed，2026-10-02 快照，
   含 SA0 时代 9 个 WRITING 残块——锁线场景（C 臂）的疾病条件载体）。
   第一轮 IndexedDB 全程不复原（跨 run 累积）；本轮复原使每 run 起点逐字节同构，
   且保证 C 臂每次都能复现「回灌 9 个 WRITING 残块」的疾病前态（E51-c 修复会把残块
   结算为 FAILED 并持久化，不复原则 C2/C3 拿不到疾病前态）。
3. run 标签首字母 = 臂别：A=纯长文本基线 / B=委派 r3 / C=锁线（复用种子会话）/ D=混合 r3+r6。
用法：python e51b2_sequence.py C1 A11 B11 D11 ...
输出：test_reports/e51b_live/sequence2_{ts}.log（逐步结果）
"""
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import runtime_ports as rp  # noqa: E402

HERE = Path(r"d:\eureka_agent\test_reports\e51b_live")
PY = sys.executable
USER_DATA = Path(r"d:\eureka_agent\test_reports\e51_userdata")


def reset_session_db():
    """每 run 前把 Data 复原到受控种子（Data_seed）——与第一轮同口径。"""
    d = USER_DATA / "Data"
    seed = USER_DATA / "Data_seed"
    if seed.exists():
        if d.exists():
            shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(seed, d)
    elif d.exists():
        shutil.rmtree(d, ignore_errors=True)


def reset_indexed_db():
    """每 run 前把 IndexedDB 复原到 IndexedDB_seed（本轮新增，见模块 docstring 2）。"""
    d = USER_DATA / "IndexedDB"
    seed = USER_DATA / "IndexedDB_seed"
    if not seed.exists():
        return False
    if d.exists():
        shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(seed, d)
    return True


def align_api_port_cache(port: int = 23334):
    """启动前把 api-server-config-cache.json 的期望口改写为顺延真实口。

    C1-r4 红证：EUREKA_API_PORT 专用 env 不进入 ApiServerConfig 加载链（谱注释语义
    与实现漂移，登记）；主进程启动只读 disk-cache（port 23333）→ 顺延 23334 →
    getStatus 自愈链持续回报 23333 → 渲染 actualPort 覆盖层被反复污染回 23333。
    处置：直接把 disk-cache 期望口写成 23334（此时打包版只占 23333，23334 必可绑），
    使 期望口==实际口，自愈/漂移判定/getStatus/渲染回退 全链同值，缺陷无输入。
    apiKey 保持不变。探针级：只写本测试实例 userData，零产品码改动。"""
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


BRIDGE_PY = Path(r"d:\eureka_agent\modules\模块0_核适配层\u0_http_bridge.py")
_bridge_proc = None


def ensure_bridge():
    """C1-r6 红证：共享桥 8770 缺席（GES 'fetch failed'、渲染层 assistant 即错、
    提示从未达核）。第一轮共享桥由共享 dev 树托管（pid 6364），现已停。
    本轮由序列器自管桥（env 缺省 8770；http_ok(/healthz) 探活，非 port_listening
    ——bridge_guardian A5 钉死口径）；序列结束时回收（只杀自己 spawn 的 pid 树）。"""
    global _bridge_proc
    try:
        r = requests.get("http://127.0.0.1:8770/healthz", timeout=2)
        if r.status_code == 200:
            log("bridge: already healthy (shared, untouched)")
            return True
    except Exception:  # noqa: BLE001
        pass
    logf = open(HERE / "bridge_e51b2.log", "ab")
    # C1-r7 红证×2：①脚本直跑 ImportError（相对导入）——须 -m 包形态；
    # ②-m 形态缺 PYTHONPATH 时 run_bridge 内 `from 模块1_治理事件日志 import ...` 炸——
    # 须 PYTHONPATH=modules;projectRoot（start_dev.py 同款环境）。
    benv = dict(os.environ)
    benv["PYTHONPATH"] = r"d:\eureka_agent\modules;d:\eureka_agent"
    _bridge_proc = subprocess.Popen(
        [PY, "-m", "modules.模块0_核适配层.u0_http_bridge"], cwd=r"d:\eureka_agent",
        env=benv, stdout=logf, stderr=subprocess.STDOUT)
    (HERE / "bridge_e51b2.pid").write_text(str(_bridge_proc.pid), encoding="utf-8")
    for _ in range(20):  # 20 × 1s
        time.sleep(1)
        try:
            r = requests.get("http://127.0.0.1:8770/healthz", timeout=2)
            if r.status_code == 200:
                log(f"bridge: spawned pid={_bridge_proc.pid} healthy")
                return True
        except Exception:  # noqa: BLE001
            continue
    log("bridge: spawn 后 20s 未健康（继续，run 内会暴露）")
    return False


def stop_bridge():
    global _bridge_proc
    if _bridge_proc and _bridge_proc.pid:
        subprocess.run(["taskkill", "/PID", str(_bridge_proc.pid), "/T", "/F"],
                       capture_output=True)
        log(f"bridge: own pid={_bridge_proc.pid} stopped")
        _bridge_proc = None


def log(msg: str):
    line = f"[{datetime.now().strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)


def wait_cdp_target(timeout_s=300):
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        try:
            tabs = requests.get(rp.cdp_url("/json/list"), timeout=4).json()
            if any(t.get("type") == "page" and "127.0.0.1:517" in t.get("url", "") for t in tabs):
                return True
        except Exception:  # noqa: BLE001
            pass
        time.sleep(5)
    return False


def main():
    tags = sys.argv[1:]
    if not tags:
        print("usage: python e51b2_sequence.py C1 A11 B11 D11 ...")
        return 2
    results = {}
    ensure_bridge()
    for tag in tags:
        arm = tag[0].upper()
        run_no = tag[1:]
        log(f"=== run {tag} (arm {arm}): reset db + indexeddb + launch ===")
        reset_session_db()
        idb = reset_indexed_db()
        apc = align_api_port_cache()
        log(f"run {tag}: indexeddb_seed_restored={idb} api_port_cache_aligned={apc}")
        try:
            os.remove(rp.runtime_ports_path())
        except OSError:
            pass
        subprocess.run([PY, str(HERE / "e51b2_launch_dev.py"), tag], check=True)
        ok = wait_cdp_target()
        log(f"run {tag}: cdp_target={'OK' if ok else 'TIMEOUT'}")
        if ok:
            time.sleep(30)  # module-top 后稳定缓冲（同第一轮口径）
            try:
                r = subprocess.run(
                    [PY, str(HERE / "e51b2_run_arm.py"), "--arm", arm, "--run", run_no, "--tag", tag],
                    timeout=40 * 60, capture_output=True, text=True, encoding="utf-8",
                    errors="replace", cwd=str(HERE))
                (HERE / f"run_{tag}_stdout.log").write_text(
                    (r.stdout or "") + "\n---STDERR---\n" + (r.stderr or ""), encoding="utf-8")
                log(f"run {tag}: run_arm rc={r.returncode}（详见 run_{tag}_stdout.log / run_{tag}.json）")
                results[tag] = r.returncode
            except subprocess.TimeoutExpired:
                log(f"run {tag}: run_arm TIMEOUT（40min 上限，驱动器被杀；dev 实例由 shutdown 兜底）")
                results[tag] = "timeout"
        else:
            results[tag] = "cdp-timeout"
        log(f"=== run {tag}: shutdown ===")
        subprocess.run([PY, str(HERE / "e51b_shutdown_own.py"), tag], check=False)
        time.sleep(25)
    stop_bridge()
    log(f"sequence done: {results}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
