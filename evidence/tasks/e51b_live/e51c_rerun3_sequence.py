# -*- coding: utf-8 -*-
"""E51-c 三批修复后四臂会话级复验：序列编排器（第五轮）。

与 e51c_rerun2_sequence.py（第四轮）的差异（显式登记）：
1. run_arm 换 e51c_rerun3_arm.py（round 标记 5 + 三批修复 rerun_context；其余逐行同型）。
2. launch/shutdown 沿用 e51b2_launch_dev.py / e51b_shutdown_own.py（无臂语义，零改）。
3. Data/IndexedDB 种子复原 + api 端口缓存对齐 + 桥自管：与第二/三/四轮完全同口径
   （IndexedDB_seed 含 SA0 时代 9 个 WRITING 残块——C 臂疾病前态载体，三批修复后
   预期 backfill 回填帧带 restored=true → 渲染层诞生即 FAILED 终态；每 run 复原保证
   疾病前态可重复注入）。
4. R3 纪律：全程复用 e51_userdata 谱系（F14a_73 已证 run_A9 置标持久化）。
用法：python e51c_rerun3_sequence.py C23 A23 B23 D23
输出：test_reports/e51b_live/sequence_rerun3_{ts}.log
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
    """每 run 前把 Data 复原到受控种子（Data_seed）——与第二轮同口径。"""
    d = USER_DATA / "Data"
    seed = USER_DATA / "Data_seed"
    if seed.exists():
        if d.exists():
            shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(seed, d)
    elif d.exists():
        shutil.rmtree(d, ignore_errors=True)


def reset_indexed_db():
    """每 run 前把 IndexedDB 复原到 IndexedDB_seed（C 臂疾病前态：9 个 WRITING 残块）。"""
    d = USER_DATA / "IndexedDB"
    seed = USER_DATA / "IndexedDB_seed"
    if not seed.exists():
        return False
    if d.exists():
        shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(seed, d)
    return True


def align_api_port_cache(port: int = 23334):
    """启动前把 api-server-config-cache.json 的期望口改写为顺延真实口（同第二轮）。"""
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


def archive_stale_runtime_files():
    """归档非 dev-default 谱的 runtime_ports*.json 死残留（2026-10-03 红证：C21 cdp-timeout）。

    根因：rp._runtime_files() 多文件合并按文件序后写胜出，字母序最后的
    runtime_ports_self-iteration-20000.json 覆盖 dev-default 的 cdp=9333 → 探针探
    29333 死口 300s 超时。批5 孤儿实例（dev-10/dev-20/self-iteration）进程已死、
    端口已释（归属校验过 pid 23740/23108/21468 均不在、5183/5193/9343/9353/29333
    无监听）→ 其发现文件归档隔离（可逆，不删除）。"""
    import glob as _glob
    archived = []
    keep = str(USER_DATA.parent / "runtime_ports.json")
    arc_dir = USER_DATA.parent / "runtime_ports_archive_batch5"
    arc_dir.mkdir(exist_ok=True)
    for p in sorted(_glob.glob(str(USER_DATA.parent / "runtime_ports*.json"))):
        if os.path.normpath(p) == os.path.normpath(keep):
            continue
        dst = arc_dir / os.path.basename(p)
        shutil.move(p, dst)
        archived.append(os.path.basename(p))
    return archived


_bridge_proc = None


def ensure_bridge():
    """自管桥 8770（http_ok(/healthz) 探活）；序列结束时只回收自己 spawn 的 pid 树。"""
    global _bridge_proc
    try:
        r = requests.get("http://127.0.0.1:8770/healthz", timeout=2)
        if r.status_code == 200:
            log("bridge: already healthy (shared, untouched)")
            return True
    except Exception:  # noqa: BLE001
        pass
    logf = open(HERE / "bridge_e51b2.log", "ab")
    benv = dict(os.environ)
    benv["PYTHONPATH"] = r"d:\eureka_agent\modules;d:\eureka_agent"
    _bridge_proc = subprocess.Popen(
        [PY, "-m", "modules.模块0_核适配层.u0_http_bridge"], cwd=r"d:\eureka_agent",
        env=benv, stdout=logf, stderr=subprocess.STDOUT)
    (HERE / "bridge_e51b2.pid").write_text(str(_bridge_proc.pid), encoding="utf-8")
    for _ in range(20):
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
        print("usage: python e51c_rerun3_sequence.py C23 A23 B23 D23 ...")
        return 2
    results = {}
    ensure_bridge()
    stale = archive_stale_runtime_files()
    if stale:
        log(f"archived stale runtime_ports files: {stale}")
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
            time.sleep(30)  # module-top 后稳定缓冲（同前两轮口径）
            try:
                r = subprocess.run(
                    [PY, str(HERE / "e51c_rerun3_arm.py"), "--arm", arm, "--run", run_no, "--tag", tag],
                    timeout=40 * 60, capture_output=True, text=True, encoding="utf-8",
                    errors="replace", cwd=str(HERE))
                (HERE / f"run_{tag}_stdout.log").write_text(
                    (r.stdout or "") + "\n---STDERR---\n" + (r.stderr or ""), encoding="utf-8")
                log(f"run {tag}: run_arm rc={r.returncode}（详见 run_{tag}_stdout.log / run_{tag}.json）")
                results[tag] = r.returncode
            except subprocess.TimeoutExpired:
                log(f"run {tag}: run_arm TIMEOUT（40min 上限；dev 实例由 shutdown 兜底）")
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
