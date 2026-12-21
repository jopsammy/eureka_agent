# -*- coding: utf-8 -*-
"""F14d/SB8·F-1 批4 探针辅助：真实桥宿主（生产 create_bridge_server + write_bridge_instance_sidecar）。

用途：E2/E4 探针需要一个**真实桥进程**（真 bind + 真 sidecar + 真 /healthz）。本宿主只走
生产路径（u0_http_bridge.create_bridge_server / write_bridge_instance_sidecar / serve_forever），
不镜像实现；env 驱动 host/port/sidecar 路径（与 start_dev 注入同形）。

由 probe_batch4.py 以子进程拉起；stdout 打印 READY <actual_port> 供会合。
"""
import os
import sys

ROOT = os.environ.get("EUREKA_PROJECT_ROOT") or r"d:\eureka_agent"
sys.path.insert(0, os.path.join(ROOT, "modules"))

from 模块0_核适配层 import u0_http_bridge as b  # noqa: E402

srv = b.create_bridge_server()
actual = srv.server_address[1]
b.write_bridge_instance_sidecar(actual)
print(f"READY {actual}", flush=True)
try:
    srv.serve_forever()
finally:
    b.clear_bridge_instance_sidecar()
