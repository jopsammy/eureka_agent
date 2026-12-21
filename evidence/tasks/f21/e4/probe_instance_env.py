# -*- coding: utf-8 -*-
"""F21/E4 R.4.2 探针：第二实例最小 env 路径推导实证。

在子进程内注入与 start_dev.py build_instance_env 等价的最小 env
（EUREKA_SPECTRUM_OFFSET=100 + EUREKA_PROJECT_ROOT），
用 start_dev.py 实际消费的 test_reports/lib/runtime_ports.py 复算
第二实例端口/tag/落点；主控进程做红先证（反事实断言）+ 绿断言两跑。
零进程拉起、零端口占用。
"""
import sys
import json

sys.path.insert(0, r"D:\eureka_agent\test_reports\lib")
import runtime_ports as rp

actual = {
    "offset": rp.offset(),
    "instance_tag": rp.instance_tag(),
    "vite": rp.base("vite"),
    "cdp": rp.base("cdp"),
    "api": rp.base("api"),
    "kernel": rp.base("kernel"),
    "bridge_no_offset": rp.base_no_offset("bridge"),
    "runtime_ports_path": rp.runtime_ports_path(),
}
print("ACTUAL=" + json.dumps(actual, ensure_ascii=False))

expect = json.loads(sys.argv[1])
for k, v in expect.items():
    assert actual[k] == v, f"{k}: expect {v!r} got {actual[k]!r}"
print("ALL_EXPECTATIONS_HOLD")
