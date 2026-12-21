# -*- coding: utf-8 -*-
"""f13 段一 H5 门控解除实证：2 层委派冒烟。
父 eureka → task(eureka) → 子 eureka → task(eureka) → 孙 eureka。
判定等值：①第 2 跳 ask 出现（task.ts 深度检查 :111 在 ask :120 之前——ask 出现即已过门控）
②全链核日志无 "Subagent depth limit reached" ③孙会话出现在核 /session（parentID=子会话）。
每跳 ask 用 POST /permission/:rid/reply 批准（eureka task:*:ask）。
用法：python test_reports/f13_b5_h5_smoke.py
"""
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import http_json, messages, now_ms, wait_done  # noqa: E402
from test_reports.f13_b4_lib import brg_post, log_size, log_new_rows  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session  # noqa: E402
from test_reports.f13_b5_lib import core_children_of, core_permission_pending, \
    core_permission_reply, save, wait_ask  # noqa: E402

PROMPT = ("用 task 工具委派一个 eureka 类型子代理，任务指令原文："
          "「请你也用 task 工具委派一个 eureka 类型代理，它的任务=只回复文本 B5-H5-GRANDSON-OK；"
          "拿到它的回复后，你只回复：孙代理已回=「它的原文」」"
          "拿到子代理回复后原样报告给我。")

rec = {"prompt": PROMPT}
rec["log_size0"] = log_size()
sid = active_eureka_session()
rec["parent_sid"] = sid

t0 = now_ms()
code, body = brg_post(f"/api/session/{sid}/prompt",
                      {"prompt": {"text": PROMPT}, "agent": "eureka"}, timeout=60)
rec["inject"] = {"http": code, "body": str(body)[:150], "t0": t0}

# 第 1 跳 ask
ask1 = wait_ask(rec["log_size0"], "task", timeout=240, interval=2)
rec["ask1"] = ask1
if ask1:
    rec["reply1"] = {"http": core_permission_reply(ask1["rid"], "once", "f13-H5 smoke L1")[0]}
    rec["reply1"]["rid"] = ask1["rid"]

# 第 2 跳 ask（子会话内的 task）——出现即已通过深度门控
# （差分：跳过第 1 跳已见的 rid，等待 rid 不同的新 ask）
t1 = int(time.time() * 1000)
ask2 = None
deadline = time.time() + 300
while time.time() < deadline:
    from test_reports.f13_b5_lib import log_asks
    cands = [a for a in log_asks(rec["log_size0"], "task") if a["rid"] != (ask1 or {}).get("rid")]
    if cands:
        ask2 = cands[0]
        break
    time.sleep(3)
rec["ask2"] = ask2
if ask2:
    rec["reply2"] = {"http": core_permission_reply(ask2["rid"], "once", "f13-H5 smoke L2")[0]}
    rec["reply2"]["rid"] = ask2["rid"]

# 等父会话 done
msgs, done, _snaps = wait_done(sid, t0, timeout=420)
rec["parent_done"] = done

# 会话链取证
children = core_children_of(sid, t0)
rec["children_L1"] = children
grand = []
for c in children:
    grand += core_children_of(c["id"], t0)
rec["grandchildren_L2"] = grand

# 孙会话回复文本
grand_texts = []
for g in grand:
    try:
        for m in messages(g["id"]):
            if (m.get("info") or {}).get("role") == "assistant":
                for p in m.get("parts", []):
                    if p.get("type") == "text" and (p.get("text") or "").strip():
                        grand_texts.append(p["text"][:120])
    except Exception as e:
        grand_texts.append(f"ERR {str(e)[:80]}")
rec["grand_texts"] = grand_texts

# 深度错误串全文扫描（判据②）
new_log = log_new_rows(rec["log_size0"], max_rows=8000)
rec["depth_error_lines"] = [l[:260] for l in new_log if "depth limit" in l.lower()]
rec["task_eval_lines"] = [l[:240] for l in new_log if "permission=task" in l][:10]
rec["created_lines"] = [l[:260] for l in new_log if "created id=ses_" in l
                        and "parentID=" in l][:10]

rec["verdict"] = {
    "ask1_seen(L1)": bool(ask1),
    "reply1_http": rec.get("reply1", {}).get("http"),
    "ask2_seen(L2=已过深度门控)": bool(ask2),
    "reply2_http": rec.get("reply2", {}).get("http"),
    "无_depth_limit_错误串": not rec["depth_error_lines"],
    "孙会话在核/session(parentID=子)": len(grand) >= 1,
    "孙回复含B5-H5-GRANDSON-OK": any("B5-H5-GRANDSON-OK" in t for t in grand_texts),
    "parent_done": done,
}
save("h5_enablement/smoke_2layer.json", rec)
print("VERDICT:")
for k, v in rec["verdict"].items():
    print(" ", k, "=", v)
print("L1:", [(c["id"][-10:], c["agent"]) for c in children])
print("L2:", [(g["id"][-10:], g["agent"]) for g in grand])
print("grand_texts:", grand_texts)
print("depth_error_lines:", rec["depth_error_lines"])
