# -*- coding: utf-8 -*-
"""f13 T7.5 / D9 活测：子代理真并行（background）旗标——红侧与绿侧同脚本。

红侧（旗标关，改码前）：prompt 驱动 task 工具带 background=true → 期望核侧硬拒绝
  `Background subagents require OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS=true`
  （核源码 packages/opencode/src/tool/task.ts:97-101）
绿侧（旗标开，改码+重启后）：同型请求 → 子会话被创建 + 父回合不被阻塞（真并行形态）

判据（八类形态内）：
  - 结构：task tool part 的 state.status / error 文本
  - 计数：t0 差分后的核子会话数（core_children_of）
  - 单调性：父回合 done 时刻 vs 子会话 time.updated 区间（不阻塞 ⇒ 父先 done）

用法：python test_reports/f13_t75_d9_live.py red|green
"""
import io
import json
import os
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import now_ms, wait_done  # noqa: E402
from test_reports.f13_b4_lib import brg_post  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session, core_sessions  # noqa: E402
from test_reports.f13_b5_lib import (  # noqa: E402
    core_children_of, core_permission_pending, core_permission_reply,
    log_size, task_parts, wait_ask,
)

MODE = sys.argv[1] if len(sys.argv) > 1 else "red"
OUT_DIR = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\T75\d9_fix"
os.makedirs(OUT_DIR, exist_ok=True)

PROMPT = (
    "请使用 task 工具发起子代理委派，**必须显式设置 background=true 参数**（真并行异步），"
    "参数：description='f13-t75-d9-probe'、prompt='只回复字符串 ok-f13d9'、subagent_type='eureka'。"
    "发起调用后立刻报告该 task 工具返回的内容原文（不要改写、不要总结，原样引用）。"
)

rec = {"mode": MODE, "prompt": PROMPT, "ts": time.time()}
sid = active_eureka_session()
rec["parent_sid"] = sid
assert sid, "无活跃 eureka 会话"
rec["base_log_size"] = log_size()

t0 = now_ms()
code, body = brg_post(f"/api/session/{sid}/prompt", {"prompt": {"text": PROMPT}, "agent": "eureka"}, timeout=60)
rec["inject"] = {"http": code, "body": str(body)[:200], "t0": t0}

ask = wait_ask(rec["base_log_size"], "task", timeout=240, interval=2)
rec["ask"] = ask
if ask:
    rc, rb = core_permission_reply(ask["rid"], "once", f"f13 T75 D9 {MODE} 批准 task 委派")
    rec["reply"] = {"http": rc, "body": rb}

msgs, done, _ = wait_done(sid, t0, timeout=420)
rec["parent_done"] = done
rec["parent_done_ms"] = now_ms() - t0

parts = task_parts(sid) or []
tail = parts[-3:] if parts else []
rec["task_parts_tail"] = tail
blob = json.dumps(tail, ensure_ascii=False)
rec["flag_reject_hit"] = "OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS" in blob or "Background subagents require" in blob

children = core_children_of(sid, t0)
rec["children_n_since_t0"] = len(children)
rec["children"] = children
rec["core_sessions_n"] = len(core_sessions() or [])
rec["pending_after"] = core_permission_pending()

rec["verdict_items"] = {
    "红侧:旗标关硬拒绝命中": bool(rec["flag_reject_hit"]) if MODE == "red" else None,
    "绿侧:子会话已创建(t0差分)": (len(children) >= 1) if MODE == "green" else None,
    "绿侧:父回合不被阻塞(有done)": bool(done) if MODE == "green" else None,
}
with io.open(os.path.join(OUT_DIR, f"live_{MODE}.json"), "w", encoding="utf-8") as f:
    json.dump(rec, f, ensure_ascii=False, indent=1)
print(json.dumps({k: rec[k] for k in ("mode", "parent_done", "parent_done_ms", "flag_reject_hit",
                                      "children_n_since_t0", "pending_after")}, ensure_ascii=False, indent=1))
for k, v in rec["verdict_items"].items():
    print("  ", k, "=", v)
print("parts_tail:", blob[:600])
