# -*- coding: utf-8 -*-
"""f42 7G-2 证据探针：/healthz.governance 折叠可见 + 降级不终止 HTTP 服务。

不连核、不连 8770；本进程起随机端口桥实例，只读副本账本。
代码级时间墙：deadline.run_with_wall(60s)。
"""
import json
import os
import sys
import threading
import urllib.request

ROOT = r"D:\eureka_agent"
HARNESS = os.path.join(ROOT, "test_reports", "f42", "_harness")
sys.path.insert(0, HARNESS)
sys.path.insert(0, os.path.join(ROOT, "modules"))
from deadline import Deadline, run_with_wall  # noqa: E402

OUT = os.path.join(ROOT, "test_reports", "f42", "wiring", "evidence", "ledger_robustness")
PRE = os.path.join(
    ROOT, "modules", "模块3_控制面闸门", "data",
    "submission_events.jsonl.bak_20261127_pre_repair",
)


def _get(url):
    with urllib.request.urlopen(url, timeout=5) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


def main():
    d = Deadline(45.0, label="healthz-governance-probe", iterations_cap=50)
    import 模块0_核适配层.u0_http_bridge as bridge
    import 模块0_核适配层.u0_governance_consumer as gov

    work = os.path.join(OUT, "healthz_work")
    os.makedirs(work, exist_ok=True)
    ledger_copy = os.path.join(work, "pre_repair_copy.jsonl")
    with open(PRE, "rb") as src, open(ledger_copy, "wb") as dst:
        dst.write(src.read())

    # 账本初始化：容错加载折叠 1 处（status=ok + repairs=1，可观测非静默）
    gov.reset_submission_store(ledger_copy)
    report_init = gov.submission_ledger_health()

    server = bridge.create_bridge_server("127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d" % server.server_address[1]
    result = {"ledger_health_after_load": report_init}
    try:
        d.check()
        status1, body1 = _get(base + "/healthz")
        result["healthz_ok"] = {"http": status1, "governance": body1.get("data", {}).get("governance")}

        # 强制治理账本不可用（模拟加载失败）→ healthz 必须可见 degraded，HTTP 仍 200
        gov._SUBMISSION_STORE = None
        gov._SUBMISSION_STORE_ERROR = RuntimeError("probe forced ledger unavailable")
        gov._update_submission_ledger_health(
            status="degraded", degraded=True,
            reason="submission ledger unavailable: RuntimeError: probe forced ledger unavailable",
        )
        d.check()
        status2, body2 = _get(base + "/healthz")
        result["healthz_degraded"] = {"http": status2, "governance": body2.get("data", {}).get("governance")}
        status3, body3 = _get(base + "/healthz")
        result["service_alive_after_degraded"] = status3 == 200
        result["deadline"] = d.summary()
    finally:
        server.shutdown()
        server.server_close()
        gov.reset_submission_store(ledger_copy)

    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "healthz_probe.json"), "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    run_with_wall(main, 60.0, hard_exit=True, exit_code=124, label="healthz-governance-probe")
