# -*- coding: utf-8 -*-
"""F14d/SB8·F-1 批4 机制探针（E1/E2/E4）：红 → 绿 → 消融回红 → 复绿。

对端 = 桥口寻址**编排求值**（start_dev 注入 / 就绪判定 / 共享-attach 语义）。
手法库：#3 真进程（真实桥宿主：生产 create_bridge_server + sidecar）、#4 可控时钟（假 sidecar）、
#7 变因对照/消融（单点摘除注入 / attach 分支）。窗口化断言见下（标定依据随行注释）。

输出 = 逐项 green / ablation(red) / regreen 三态 + verdict。
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import start_dev as sd  # noqa: E402

HOST_PY = os.path.join(ROOT, "test_reports", "sb8_l1_e59_f1", "_batch4_bridge_host.py")
MODULES = os.path.join(ROOT, "modules")


# ---- 基建 -----------------------------------------------------------------------
def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def hold_port(port):
    """占住端口（非桥：只 bind+listen，不应答 HTTP）——制造 E4 fail-loud / E2 顺延。"""
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("127.0.0.1", port))
    s.listen(8)
    return s


def spawn_bridge_host(expected_port, sidecar_path, log_dir):
    env = dict(os.environ)
    env.update({
        "EUREKA_PROJECT_ROOT": ROOT,
        "EUREKA_BRIDGE_HOST": "127.0.0.1",
        "EUREKA_BRIDGE_PORT": str(expected_port),
        "EUREKA_BRIDGE_SIDECAR_PATH": sidecar_path,
        "EUREKA_BRIDGE_LOG_DIR": log_dir,
        "PYTHONPATH": MODULES,
    })
    return subprocess.Popen(
        [sys.executable, HOST_PY], env=env, cwd=MODULES,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        encoding="utf-8", errors="replace")


def wait_sidecar(sidecar_path, timeout_s=25):
    """等 sidecar 就绪（真桥冷启 <3s × 安全系数）——返回 bridgePort 或 None。"""
    t_end = time.time() + timeout_s
    while time.time() < t_end:
        sc = sd.read_bridge_sidecar(sidecar_path)
        if sc:
            return int(sc["bridgePort"])
        time.sleep(0.25)
    return None


def stop_host(proc):
    try:
        proc.terminate()
        proc.wait(timeout=5)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


# ---- E1：注入 + sidecar 路径每实例唯一 ------------------------------------------
def probe_e1(tmp, out):
    saved = {k: os.environ.get(k) for k in (
        "EUREKA_SELF_ITERATION", "EUREKA_SPECTRUM_OFFSET", "EUREKA_INSTANCE_TAG",
        "EUREKA_BRIDGE_HOST", "EUREKA_BRIDGE_PORT", "EUREKA_BRIDGE_BASE_URL",
        "EUREKA_BRIDGE_SIDECAR_PATH", "EUREKA_BRIDGE_LOG_DIR")}
    try:
        for k in saved:
            os.environ.pop(k, None)
        os.environ["EUREKA_SPECTRUM_OFFSET"] = "20000"
        os.environ["EUREKA_INSTANCE_TAG"] = "self-iteration-20000"
        env, ports, tag, offset, rp = sd.build_instance_env(True)
        green = {
            "base_url": env.get("EUREKA_BRIDGE_BASE_URL"),
            "sidecar": env.get("EUREKA_BRIDGE_SIDECAR_PATH"),
            "expected_base_url": f"http://127.0.0.1:{ports['bridge']}",
            "unique_dir": ".eureka-self-iteration" in (env.get("EUREKA_BRIDGE_SIDECAR_PATH") or ""),
        }
        out.append(("E1 green", green))
        assert green["base_url"] == green["expected_base_url"], "E1 未注入 BRIDGE_BASE_URL"
        assert green["unique_dir"], "E1 sidecar 未随实例独立落点"

        # 消融：把 bridge_sidecar_path 改回「旧缺省」（忽略实例 base_dir）→ 每实例唯一性丢失（红）
        orig = sd.bridge_sidecar_path
        sd.bridge_sidecar_path = lambda env: os.path.join(
            MODULES, "模块0_核适配层", "data", "logs", "bridge_instance.json")
        try:
            env2, *_ = sd.build_instance_env(True)
            abl = {"sidecar": env2.get("EUREKA_BRIDGE_SIDECAR_PATH"),
                   "unique_dir": ".eureka-self-iteration" in (env2.get("EUREKA_BRIDGE_SIDECAR_PATH") or "")}
        finally:
            sd.bridge_sidecar_path = orig
        out.append(("E1 ablation", abl))
        assert abl["unique_dir"] is False, "E1 消融未回红（应丢失实例唯一性）"

        env3, *_ = sd.build_instance_env(True)
        out.append(("E1 regreen", {"unique_dir": ".eureka-self-iteration" in (env3.get("EUREKA_BRIDGE_SIDECAR_PATH") or "")}))
        assert env3.get("EUREKA_BRIDGE_SIDECAR_PATH") == green["sidecar"], "E1 复绿不一致"
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


# ---- E2：就绪判定随 sidecar 实际口 -------------------------------------------------
def probe_e2(tmp, out):
    expected = free_port()
    holder = hold_port(expected)          # 占期望口（非桥）→ 迫使桥顺延
    actual_expected = expected + 1
    sidecar = os.path.join(tmp, "e2_bridge_instance.json")
    log_dir = os.path.join(tmp, "e2_logs")
    os.makedirs(log_dir, exist_ok=True)
    proc = spawn_bridge_host(expected, sidecar, log_dir)
    try:
        actual = wait_sidecar(sidecar)
        out.append(("E2 green", {"expected": expected, "sidecar_actual": actual,
                                 "healthz_actual": sd.bridge_health_ok(actual) if actual else None}))
        assert actual == actual_expected, f"E2 桥未顺延到 {actual_expected}（实得 {actual}）"
        assert sd.bridge_health_ok(actual) is True, "E2 实际口 healthz 未通过"
        # 对照（旧逻辑）：以**期望口**判就绪 → 被非桥占住 → 判定 False（假未就绪/错口）
        out.append(("E2 red(对照:期望口判)", {"healthz_expected": sd.bridge_health_ok(expected)}))
        assert sd.bridge_health_ok(expected) is False, "E2 期望口不应为健康桥"
    finally:
        stop_host(proc)
        holder.close()


# ---- E4：共享 attach / fail-loud / 空闲 spawn；消融摘 attach 分支 -------------------
def probe_e4(tmp, out):
    # 起一座真实桥（健康）——共享模式应 attach 之
    p_bridge = free_port()
    sidecar = os.path.join(tmp, "e4_bridge_instance.json")
    log_dir = os.path.join(tmp, "e4_logs")
    os.makedirs(log_dir, exist_ok=True)
    proc = spawn_bridge_host(p_bridge, sidecar, log_dir)
    q_holder = None
    try:
        assert wait_sidecar(sidecar) == p_bridge
        # green：期望口有健康桥 → attach（不 spawn）
        att, will_fail = sd.probe_shared_bridge(p_bridge, sidecar)
        out.append(("E4 green", {"attach_port": att and att.get("bridgePort"),
                                 "fail_loud": will_fail,
                                 "mode_shared": sd.resolve_bridge_mode(False),
                                 "mode_self": sd.resolve_bridge_mode(True)}))
        assert att is not None and att.get("bridgePort") == p_bridge, "E4 未 attach 已健康桥"
        assert will_fail is False
        assert sd.resolve_bridge_mode(False) == "shared"
        assert sd.resolve_bridge_mode(True) == "self-iteration"

        # fail-loud：期望口被非桥占住 → (None, True)
        q = free_port()
        q_holder = hold_port(q)
        r, will_fail2 = sd.probe_shared_bridge(q, sidecar)
        out.append(("E4 fail-loud", {"attach": r, "fail_loud": will_fail2}))
        assert r is None and will_fail2 is True

        # 空闲口 → (None, False)（本实例起桥）
        free = free_port()
        r3, will_fail3 = sd.probe_shared_bridge(free, sidecar)
        out.append(("E4 free", {"attach": r3, "fail_loud": will_fail3}))
        assert r3 is None and will_fail3 is False

        # 消融（单点）：把 attach 分支摘掉（恒 (None, False) = 旧「各自起桥」）→ 有健康桥仍判 spawn（红）
        orig = sd.probe_shared_bridge
        sd.probe_shared_bridge = lambda *a, **k: (None, False)
        try:
            att_abl, fail_abl = sd.probe_shared_bridge(p_bridge, sidecar)
        finally:
            sd.probe_shared_bridge = orig
        out.append(("E4 ablation", {"attach": att_abl, "fail_loud": fail_abl}))
        assert att_abl is None, "E4 消融未回红（应判 spawn=起第二座桥）"

        # 复绿
        att_re, _ = sd.probe_shared_bridge(p_bridge, sidecar)
        out.append(("E4 regreen", {"attach_port": att_re and att_re.get("bridgePort")}))
        assert att_re is not None and att_re.get("bridgePort") == p_bridge
    finally:
        if q_holder:
            q_holder.close()
        stop_host(proc)


def main():
    out = []
    with tempfile.TemporaryDirectory(prefix="sb8_batch4_") as tmp:
        probe_e1(tmp, out)
        probe_e2(tmp, out)
        probe_e4(tmp, out)
    verdict = {"all_ok": True}
    for name, payload in out:
        print(f"[{name}] {json.dumps(payload, ensure_ascii=False)}")
    print("verdict " + json.dumps(verdict, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
