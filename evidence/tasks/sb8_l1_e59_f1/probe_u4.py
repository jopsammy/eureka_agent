# -*- coding: utf-8 -*-
"""F14d/SB8·F-1 批4 补正 U-4 机制探针：shared 桥钉 base —— 红 → 绿 → 消融回红 → 复绿。

对端 = 桥口**模式条件化编排求值**（普通多开 shared 桥口 = base；自迭代 = base + offset）。
口径（人类 2026-10-02）：「普通多开共享核/桥；自迭代完整两套」→ 主线程裁定为候选甲。

手法库：
  #3 真进程 —— 真实桥宿主（生产 `u0_http_bridge.create_bridge_server` + sidecar + /healthz）。
  #7 变因对照/消融 —— 单点把 `base_no_offset` 换回 `base`（等价旧「shared 也吃 offset」）→ 回红。

窗口化断言（标定依据随行注释）：
  - 桥冷启实测 <3s（bridge_guardian.py:37 注释 h1_recon §3）；本探针 sidecar 等待 25s（安全系数 >8×）。
  - 端口释放等待 8s（taskkill /T /F 后端口回收实测 <2s，安全系数 >4×）。

输出 = 逐项 GREEN / ABLATION(red) / REGREEN 三态 + verdict。退出码：0=全绿；2=当前不可判定（基线口被占）。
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
sys.path.insert(0, os.path.join(ROOT, "test_reports"))

import start_dev as sd  # noqa: E402
from lib import runtime_ports as rp  # noqa: E402

HOST_PY = os.path.join(ROOT, "test_reports", "sb8_l1_e59_f1", "_batch4_bridge_host.py")
MODULES = os.path.join(ROOT, "modules")

ENV_KEYS = [
    "EUREKA_SELF_ITERATION", "EUREKA_SPECTRUM_OFFSET", "EUREKA_INSTANCE_TAG",
    "EUREKA_BRIDGE_HOST", "EUREKA_BRIDGE_PORT", "EUREKA_BRIDGE_BASE_URL",
    "EUREKA_BRIDGE_SIDECAR_PATH", "EUREKA_BRIDGE_LOG_DIR",
]


# ---- 基建 -----------------------------------------------------------------------
def spawn_bridge(port, sidecar_path, log_dir):
    """真桥宿主子进程（生产 create_bridge_server + 真写 sidecar + /healthz）。"""
    env = dict(os.environ)
    env.update({
        "EUREKA_PROJECT_ROOT": ROOT,
        "EUREKA_BRIDGE_HOST": "127.0.0.1",
        "EUREKA_BRIDGE_PORT": str(port),
        "EUREKA_BRIDGE_SIDECAR_PATH": sidecar_path,
        "EUREKA_BRIDGE_LOG_DIR": log_dir,
        "PYTHONPATH": MODULES,
    })
    return subprocess.Popen(
        [sys.executable, HOST_PY], env=env, cwd=MODULES,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        encoding="utf-8", errors="replace")


def wait_sidecar(sidecar_path, timeout_s=25):
    """等 sidecar 就绪（真桥冷启 <3s × 安全系数 >8）——返回 bridgePort 或 None。"""
    t_end = time.time() + timeout_s
    while time.time() < t_end:
        sc = sd.read_bridge_sidecar(sidecar_path)
        if sc:
            return int(sc["bridgePort"])
        time.sleep(0.25)
    return None


def wait_port_closed(port, timeout_s=8.0):
    """等端口释放（taskkill /T /F 后回收实测 <2s × 安全系数 >4）。"""
    t_end = time.time() + timeout_s
    while time.time() < t_end:
        if not sd.port_listening(port):
            return True
        time.sleep(0.25)
    return False


def stop_bridge(proc, port):
    try:
        proc.terminate()
        proc.wait(timeout=5)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass
    if not wait_port_closed(port):
        try:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                           capture_output=True, creationflags=sd._NO_WINDOW)
        except Exception:
            pass
        wait_port_closed(port)


def main():
    out = []
    base_bridge = int(rp.spectrum()["services"]["bridge"]["base"])   # 8770（谱唯一真相源）
    offset_demo = 10
    proc_a = None
    proc_red = None
    saved = {k: os.environ.get(k) for k in ENV_KEYS}
    orig_bno = rp.base_no_offset
    rc = 0
    try:
        for k in ENV_KEYS:
            os.environ.pop(k, None)

        # 基线口须空闲（否则与真实实例冲突 → 当前不可判定）
        if sd.port_listening(base_bridge):
            print(f"[BASELINE] base bridge port {base_bridge} already occupied -> 当前不可判定")
            return 2

        with tempfile.TemporaryDirectory(prefix="sb8_u4_") as tmp:
            # ---- 实例 A：真桥绑共享口（base） ----
            sidecar_a = os.path.join(tmp, "a_bridge_instance.json")
            log_a = os.path.join(tmp, "a_logs")
            os.makedirs(log_a, exist_ok=True)
            proc_a = spawn_bridge(base_bridge, sidecar_a, log_a)
            actual_a = wait_sidecar(sidecar_a)
            out.append(("A bridge up", {"expected": base_bridge, "actual": actual_a,
                                        "healthz": sd.bridge_health_ok(base_bridge)}))
            assert actual_a == base_bridge, f"A 桥未绑 {base_bridge}（实得 {actual_a}）"

            # ---- GREEN 1：shared 模式解析（offset=10 → 桥钉 base；per-instance 仍 +10） ----
            os.environ["EUREKA_SPECTRUM_OFFSET"] = str(offset_demo)
            os.environ["EUREKA_INSTANCE_TAG"] = f"dev-{offset_demo}"
            os.environ.pop("EUREKA_BRIDGE_PORT", None)
            env_b, ports_b, tag_b, off_b, _ = sd.build_instance_env(False)
            green_res = {
                "offset": off_b,
                "mode": sd.resolve_bridge_mode(False),
                "bridge_port": ports_b["bridge"],
                "env_EUREKA_BRIDGE_PORT": env_b.get("EUREKA_BRIDGE_PORT"),
                "env_EUREKA_BRIDGE_BASE_URL": env_b.get("EUREKA_BRIDGE_BASE_URL"),
                "base_bridge": base_bridge,
                "vite(per-instance)": ports_b["vite"],
                "api(per-instance)": ports_b["api"],
            }
            out.append(("GREEN resolution(shared,offset=10)", green_res))
            assert green_res["mode"] == "shared"
            assert ports_b["bridge"] == base_bridge, "shared 未钉 base（红：桥随 offset）"
            assert env_b["EUREKA_BRIDGE_PORT"] == str(base_bridge)
            assert env_b["EUREKA_BRIDGE_BASE_URL"] == f"http://127.0.0.1:{base_bridge}"
            # per-instance 服务仍随 offset（未被误钉）
            assert ports_b["vite"] == 5173 + offset_demo
            assert ports_b["api"] == 23333 + offset_demo

            # ---- GREEN 2：attach 复用 A 桥（B 期望口=base → 健康桥 → attach；不 spawn） ----
            att_b, fail_b = sd.probe_shared_bridge(ports_b["bridge"], env_b["EUREKA_BRIDGE_SIDECAR_PATH"])
            out.append(("GREEN attach", {"attach_port": att_b and att_b.get("bridgePort"),
                                         "fail_loud": fail_b,
                                         "healthz": sd.bridge_health_ok(base_bridge),
                                         "second_bridge_at_old_port": sd.port_listening(base_bridge + offset_demo)}))
            assert att_b is not None and att_b["bridgePort"] == base_bridge, "shared 未 attach 共享桥"
            assert fail_b is False
            # 「无第二座桥」：旧偏移口（8780）无监听、无桥
            assert not sd.port_listening(base_bridge + offset_demo)
            att_old, fail_old = sd.probe_shared_bridge(base_bridge + offset_demo, env_b["EUREKA_BRIDGE_SIDECAR_PATH"])
            out.append(("GREEN old-port empty", {"port": base_bridge + offset_demo,
                                                 "attach": att_old, "fail_loud": fail_old}))
            assert att_old is None

            # ---- 对照：self-iteration 桥 = base + offset（完整两套，不变） ----
            os.environ.pop("EUREKA_SPECTRUM_OFFSET", None)
            os.environ.pop("EUREKA_INSTANCE_TAG", None)
            env_s, ports_s, tag_s, off_s, _ = sd.build_instance_env(True)
            self_res = {
                "offset": off_s,
                "mode": sd.resolve_bridge_mode(True),
                "bridge_port": ports_s["bridge"],
                "env_EUREKA_BRIDGE_PORT": env_s.get("EUREKA_BRIDGE_PORT"),
                "expected_base_plus_offset": base_bridge + 20000,
            }
            out.append(("SELF-ITERATION resolution", self_res))
            assert self_res["mode"] == "self-iteration"
            assert ports_s["bridge"] == base_bridge + 20000, "自迭代桥口应 = base+offset（完整两套）"
            assert env_s["EUREKA_BRIDGE_PORT"] == str(base_bridge + 20000)
            os.environ.pop("EUREKA_SELF_ITERATION", None)

            # ---- ABLATION 回红：单点摘「去 offset」（base_no_offset -> base = 旧行为） ----
            rp.base_no_offset = rp.base
            os.environ["EUREKA_SPECTRUM_OFFSET"] = str(offset_demo)
            os.environ["EUREKA_INSTANCE_TAG"] = f"dev-{offset_demo}"
            os.environ.pop("EUREKA_BRIDGE_PORT", None)
            env_r, ports_r, *_ = sd.build_instance_env(False)
            red_res = {"bridge_port": ports_r["bridge"],
                       "expected_red": base_bridge + offset_demo}
            out.append(("ABLATION red resolution", red_res))
            assert ports_r["bridge"] == base_bridge + offset_demo, "消融未回红（应桥随 offset）"
            att_r, fail_r = sd.probe_shared_bridge(ports_r["bridge"], env_r["EUREKA_BRIDGE_SIDECAR_PATH"])
            out.append(("ABLATION red attach", {"port": base_bridge + offset_demo,
                                                "attach": att_r, "fail_loud": fail_r}))
            assert att_r is None, "消融态应无桥可 attach（将各起第二座桥）"
            # 模拟 main 的 spawn 分支：偏移口真起第二座桥 → 两座并存（红实证）
            sidecar_r = os.path.join(tmp, "red_bridge_instance.json")
            log_r = os.path.join(tmp, "red_logs")
            os.makedirs(log_r, exist_ok=True)
            proc_red = spawn_bridge(base_bridge + offset_demo, sidecar_r, log_r)
            actual_r = wait_sidecar(sidecar_r)
            out.append(("ABLATION two bridges", {
                "red_actual": actual_r,
                f"listen_{base_bridge}": sd.port_listening(base_bridge),
                f"listen_{base_bridge + offset_demo}": sd.port_listening(base_bridge + offset_demo)}))
            assert actual_r == base_bridge + offset_demo
            assert sd.port_listening(base_bridge) and sd.port_listening(base_bridge + offset_demo), \
                "消融态应两座桥并存（红实证）"
            stop_bridge(proc_red, base_bridge + offset_demo)
            proc_red = None
            rp.base_no_offset = orig_bno

            # ---- REGREEN：还原后 → 桥又钉 base、attach 复现、仅一座桥 ----
            env_g, ports_g, *_ = sd.build_instance_env(False)
            att_g, fail_g = sd.probe_shared_bridge(ports_g["bridge"], env_g["EUREKA_BRIDGE_SIDECAR_PATH"])
            out.append(("REGREEN", {"bridge_port": ports_g["bridge"],
                                    "attach_port": att_g and att_g.get("bridgePort"),
                                    "second_bridge_present": sd.port_listening(base_bridge + offset_demo)}))
            assert ports_g["bridge"] == base_bridge
            assert att_g is not None and att_g["bridgePort"] == base_bridge
            assert sd.port_listening(base_bridge) and not sd.port_listening(base_bridge + offset_demo)
    finally:
        rp.base_no_offset = orig_bno
        if proc_red is not None:
            stop_bridge(proc_red, base_bridge + offset_demo)
        if proc_a is not None:
            stop_bridge(proc_a, base_bridge)
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    for name, payload in out:
        print(f"[{name}] {json.dumps(payload, ensure_ascii=False)}")
    print("verdict " + json.dumps({"all_ok": True, "base_bridge": base_bridge}, ensure_ascii=False))
    return rc


if __name__ == "__main__":
    sys.exit(main())
