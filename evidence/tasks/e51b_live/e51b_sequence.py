# -*- coding: utf-8 -*-
"""E51-b 活测：实验序列编排器。

流程/run：launch（E34 多开钩子）→ 等 CDP target 就绪 → run_arm（对照实验本体）
        → shutdown_own（只关自己进程树）→ 缓冲 25s。
用法：python e51b_sequence.py A1 B1   （tag 列表；tag 首字母=臂别）
输出：test_reports/e51b_live/sequence_{ts}.log（逐步结果）
"""
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import requests

# E59：CDP 经端口谱/runtime_ports.json 自动发现（不再硬编码端口）。
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import runtime_ports as rp  # noqa: E402

HERE = Path(r"d:\eureka_agent\test_reports\e51b_live")
PY = sys.executable
USER_DATA = Path(r"d:\eureka_agent\test_reports\e51_userdata")


def reset_session_db():
    """每 run 前把 Data 复原到受控种子（Data_seed）。

    设计原意 = 空库起点同构。实测（2026-10-02）：空库触发 AgentPage 的
    「server disabled / 无会话」空态 ⇒ 无 textarea，探针无法起跑（wait_page_ready 超时）。
    故改用**受控种子**（e57 Data 快照：含 agents + 会话）——A/B 两臂起点**逐字节同构**，
    仍达成「起点一致、消除跨 run 会话树递增」的初衷；差异 = 非空会话列表（如实登记为偏差）。
    需在上个 run 的进程树已关闭后调用（shutdown 后有 25s 缓冲）。"""
    d = USER_DATA / "Data"
    seed = USER_DATA / "Data_seed"
    if seed.exists():
        if d.exists():
            shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(seed, d)
    elif d.exists():
        shutil.rmtree(d, ignore_errors=True)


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
        print("usage: python e51b_sequence.py A1 B1 ...")
        return 2
    results = {}
    for tag in tags:
        arm = tag[0].upper()
        run_no = tag[1:]
        log(f"=== run {tag}: reset db + launch ===")
        reset_session_db()
        # 清掉上一 run 的运行时口文件（防把上一轮残留当本实例读数）
        try:
            os.remove(rp.runtime_ports_path())
        except OSError:
            pass
        subprocess.run([PY, str(HERE / "e51b_launch_dev.py"), tag], check=True)
        ok = wait_cdp_target()
        log(f"run {tag}: cdp_target={'OK' if ok else 'TIMEOUT'}")
        if ok:
            time.sleep(30)  # module-top 后稳定缓冲（STARTUP §二 就绪口径）
            try:
                r = subprocess.run(
                    [PY, str(HERE / "e51b_run_arm.py"), "--arm", arm, "--run", run_no, "--tag", tag],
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
    log(f"sequence done: {results}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
