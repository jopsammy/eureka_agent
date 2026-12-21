# -*- coding: utf-8 -*-
"""T7.5 D4 活测：域外 target contract 信封经桥接受理被拒（裁决 D4 前置校验）。

零污染设计：只投域外信封（拒收=零副作用，无账本事务/无 U6 卡）；域内受理绿对照
由单测 test_domain_three_layer_targets_accepted 承载，不在活测污染真实账本。
"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4b_lib import submit_direct, status, active_eureka_session  # noqa: E402

OUT = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\T75\d4_fix\live_outside_rejected.json"

sid = active_eureka_session() or "sess_t75_d4_live"
env = {
    "session_id": sid,
    "submission_type": "contract",
    "submission_id": "f13t75-d4-live-%d" % int(time.time()),
    "initiator": "eureka",
    "target": "probe-targets/t75_d4_live_probe.schema.json",  # 案19 同形态域外
    "what": "T7.5 活测：验证域外 target 受理被拒（裁决 D4 硬准则前置校验）",
    "why": "f13 支线 T7.5 落地人类裁决 D4——契约只能存在于契约内",
    "excluded_alternatives": [],
    "contract": {"semver": "1.0.0->1.1.0", "impact": "无（拒收路径）"},
}

rec = {"envelope": env, "t": time.strftime("%Y-%m-%dT%H:%M:%S")}
raw_submit = submit_direct(env)
if isinstance(raw_submit, tuple):
    r = raw_submit[1] if len(raw_submit) > 1 else {}
    if isinstance(r, str):
        r = json.loads(r)
    rec["submit_http_code"] = raw_submit[0]
else:
    r = raw_submit
rec["submit"] = r
raw_status = status(env["submission_id"])
if isinstance(raw_status, tuple):
    raw_status = raw_status[1] if len(raw_status) > 1 else {}
    if isinstance(raw_status, str):
        raw_status = json.loads(raw_status)
rec["status_after"] = raw_status
r = rec["submit"]
if isinstance(r, dict) and isinstance(r.get("data"), dict):
    r = r["data"]  # 桥接响应载荷包装层（body.data）
ok = r.get("ok")
rej = r.get("rejected")
msg = str(r.get("message") or "")
rec["checks"] = {
    "c1_rejected_flag": ok is False and rej == "target_domain",
    "c2_actionable_reason": ("public/schema" in msg and "public/interface_stub" in msg
                             and "public/config_template" in msg and "probe-targets" in msg),
    "c3_no_ledger_tx": str(rec["status_after"].get("status")) == "unknown",
}
rec["verdict"] = "通过" if all(rec["checks"].values()) else "失败"
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(rec, fh, ensure_ascii=False, indent=1)
print(json.dumps({"verdict": rec["verdict"], "checks": rec["checks"],
                  "submit_ok": ok, "rejected": rej}, ensure_ascii=False))
