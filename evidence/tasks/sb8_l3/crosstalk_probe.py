# -*- coding: utf-8 -*-
"""E60（F14d/SB8·L3）：「无跨实例串扰」可判定义 —— 跨进程实测探针。

手法：#1 双路并发（两实例真进程）+ #3 真进程（真 spawn / 真监听口 / 真落盘）。
对端 = 寻址 / 端口 / instanceTag 归属求值（确定性机制）。

三条可判定义实测：
  1. 寻址不串：两实例各持自己的桥监听口（真 bind，非同一口）——由本探针真端口断言。
  2. 观测不串：L1 已证 CDP 各持一口（redgreen_cdp）；本探针聚焦副作用归属面。
  3. 副作用可辨认归属：两实例各写各自 `bridge_instance.json`，instanceTag **非空且不同值**，
     且各自桥日志目录互异（账本/日志按文件路径即可归因到实例）。

两实例**共享同一核 base URL**（23296 之外的 EUREKA_KERNEL_BASE_URL 故意指向同一个 4096），
以复现 E60「浅隔离允许共享核/桥」的现实；判据不要求隔离核/桥，只要求**串扰可判**。

只读/隔离：真起两个**临时桥进程**（端口 0 = 随机，非 5173/9333/23333/8770/4096），
落点写入 evidence 临时目录，结束即终止；不触碰正在运行的 dev/正式版。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))  # test_reports/.. = 项目根
MODULES = os.path.join(ROOT, 'modules')
EV = os.path.join(ROOT, '.trae', 'documents', 'f14-session-abstraction', 'evidence', 'SB8', 'L3_e60_e61')
INST_ROOT = os.path.join(EV, 'raw', 'crosstalk_instances')
OUT = os.path.join(EV, 'raw', 'crosstalk_probe.json')

NODE_PY = sys.executable


def listening_pids(port: int) -> list[int]:
    out = subprocess.run(['netstat', '-ano'], capture_output=True, text=True).stdout
    pids = set()
    for line in out.splitlines():
        parts = line.split()
        if (len(parts) >= 5 and parts[0].upper() == 'TCP'
                and parts[1].endswith(f':{port}') and parts[3].upper() == 'LISTENING'):
            try:
                pids.add(int(parts[4]))
            except ValueError:
                pass
    return sorted(pids)


def spawn_instance(tag: str, shared_kernel: str) -> dict:
    inst_dir = os.path.join(INST_ROOT, tag)
    log_dir = os.path.join(inst_dir, 'logs')
    os.makedirs(log_dir, exist_ok=True)
    env = dict(os.environ)
    env['PYTHONPATH'] = MODULES
    env['EUREKA_BRIDGE_HOST'] = '127.0.0.1'
    env['EUREKA_BRIDGE_PORT'] = '0'  # 随机口（本探针不占正常端口段）
    env['EUREKA_INSTANCE_TAG'] = tag
    env['EUREKA_BRIDGE_LOG_DIR'] = log_dir
    env['EUREKA_KERNEL_BASE_URL'] = shared_kernel  # 故意共享核
    env['EUREKA_SPECTRUM_OFFSET'] = '0'
    env['EUREKA_RUNTIME_PORTS_FILE'] = os.path.join(inst_dir, 'runtime_ports.json')
    if tag.startswith('self-iteration'):
        env['EUREKA_SELF_ITERATION'] = '1'
        env['EUREKA_SPECTRUM_OFFSET'] = '20000'
    stdout_file = open(os.path.join(inst_dir, 'bridge_stdout.log'), 'w', encoding='utf-8')
    proc = subprocess.Popen(
        [NODE_PY, '-m', '模块0_核适配层.u0_http_bridge'],
        cwd=os.path.join(MODULES, '模块0_核适配层'), env=env,
        stdout=stdout_file, stderr=subprocess.STDOUT)
    return {'tag': tag, 'proc': proc, 'log_dir': log_dir, 'inst_dir': inst_dir,
            'shared_kernel': shared_kernel, 'stdout_file': stdout_file}


def wait_sidecar(inst: dict, timeout_s: float = 40.0) -> dict | None:
    path = os.path.join(inst['log_dir'], 'bridge_instance.json')
    t_end = time.time() + timeout_s
    while time.time() < t_end:
        if os.path.isfile(path):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except (OSError, ValueError):
                pass
        if inst['proc'].poll() is not None:
            return None
        time.sleep(0.4)
    return None


def main() -> int:
    os.makedirs(INST_ROOT, exist_ok=True)
    shared_kernel = 'http://127.0.0.1:4096'  # 共享核（浅隔离允许）
    insts = [
        spawn_instance('dev-default', shared_kernel),
        spawn_instance('self-iteration-20000', shared_kernel),
    ]
    try:
        sides = []
        for inst in insts:
            side = wait_sidecar(inst)
            pid = inst['proc'].pid
            actual_ports = []
            if side:
                actual_ports = listening_pids(int(side.get('bridgePort', 0)))
            sides.append({
                'tag': inst['tag'],
                'pid': pid,
                'proc_alive': inst['proc'].poll() is None,
                'log_dir': inst['log_dir'],
                'sidecar': side,
                'sidecar_pid_matches': bool(side) and side.get('pid') == pid,
                'bridge_port_listening_by_pid': pid in actual_ports,
            })
        tags = [s['sidecar'].get('instanceTag') if s['sidecar'] else None for s in sides]
        ports = [s['sidecar'].get('bridgePort') if s['sidecar'] else None for s in sides]
        log_dirs = [s['log_dir'] for s in sides]
        verdict = {
            'both_sidecars_present': all(s['sidecar'] for s in sides),
            'i7_sidecar_pid_matches_proc': all(s['sidecar_pid_matches'] for s in sides),
            'i7_bridge_port_belongs_to_pid': all(s['bridge_port_listening_by_pid'] for s in sides),
            'instanceTag_non_empty': all(t for t in tags),
            'instanceTag_distinct': len(set(tags)) == len(tags) and all(t for t in tags),
            'bridge_ports_distinct': len(set(ports)) == len(ports) and all(ports),
            'log_dirs_distinct': len(set(log_dirs)) == len(log_dirs),
            'shared_kernel_same': len({s['sidecar'].get('kernelBaseUrl') for s in sides if s['sidecar']}) == 1,
        }
        payload = {
            'instances': sides,
            'tags': tags,
            'ports': ports,
            'shared_kernel': shared_kernel,
            'verdict': verdict,
        }
        with open(OUT, 'w', encoding='utf-8') as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0 if all(verdict.values()) else 1
    finally:
        for inst in insts:
            try:
                inst['proc'].terminate()
            except Exception:
                pass
        for inst in insts:
            try:
                inst['proc'].wait(timeout=10)
            except Exception:
                try:
                    inst['proc'].kill()
                except Exception:
                    pass


if __name__ == '__main__':
    raise SystemExit(main())
