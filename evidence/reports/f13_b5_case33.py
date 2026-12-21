# -*- coding: utf-8 -*-
"""f13 B5 案33（D-B5-3a，CS-14 多会话并发）：并发驱动框架首案。
S1/S2 两核会话（桥接新建），经桥接 prompt 通路各注入极简问答 marker，
时间窗重叠（先 S1 不等完成即注入 S2）。
判据：①两会话各自核侧完整（等值：各自 marker 回复命中）②会话/消息零串台
（集合：消息 id 集 ∩=∅ + marker 零交叉）③两会话登记行应有（D1 终态口径：桥接新建
会话经核镜像登记入 agents.db）+ UI 侧无同名重影（结构）④并发期核事件流无交叉污染
（核日志差分按 sessionID 归因 + U1 差分归因）。
用法：python test_reports/f13_b5_case33.py r1|r2
"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import messages, new_msgs, now_ms  # noqa: E402
from test_reports.f13_b4_lib import ledger_rows, log_new_rows, log_size, u1_rows  # noqa: E402
from test_reports.f13_b5_lib import deleg_zone_dom, db_child_rows, save  # noqa: E402
from test_reports.f13_b5c_lib import (  # noqa: E402
    brg_create_session, dexie_sub_count, fire_prompt_async, marker_hit,
)

RUN = sys.argv[1] if len(sys.argv) > 1 else "r1"
M1 = f"f13-c33-{RUN}-s1-mk"
M2 = f"f13-c33-{RUN}-s2-mk"
P1 = f"只回复这一行文本：{M1}"
P2 = f"只回复这一行文本：{M2}"

rec = {"run": RUN, "m1": M1, "m2": M2, "p1": P1, "p2": P2}
rec["baseline"] = {"u1_rows": len(u1_rows()), "ledger_rows": len(ledger_rows()),
                   "log_size": log_size(), "dexie": dexie_sub_count()}

# ---- 并发注入（判据核心：时间窗重叠）----
s1, c1 = brg_create_session("eureka")
s2, c2 = brg_create_session("eureka")
rec["sessions"] = {"s1": s1, "s1_http": c1, "s2": s2, "s2_http": c2}
assert s1 and s2 and s1 != s2, f"新建会话失败: {s1} {s2}"

t0 = now_ms()
log0 = rec["baseline"]["log_size"]
f1 = fire_prompt_async(s1, P1)
gap_ms = now_ms() - t0  # 注入间隔（重叠证据：S2 在 S1 完成前注入）
f2 = fire_prompt_async(s2, P2)
rec["inject"] = {"f1": f1, "gap_ms": gap_ms, "f2": f2}

# ---- 并发期时间线采样（核侧 vs DOM 侧；T16 候选②素材）----
from test_reports.f13_b3_lib import is_done  # noqa: E402

timeline, d1, d2 = [], False, False
deadline = time.time() + 300
while time.time() < deadline and not (d1 and d2):
    snap = {"t": round((now_ms() - t0) / 1000, 1)}
    for tag, sid, mk in (("1", s1, M1), ("2", s2, M2)):
        if (d1 if tag == "1" else d2):
            continue
        try:
            m0 = new_msgs(messages(sid), t0)
            blob = " ".join((p.get("text") or "") for m in m0 for p in m.get("parts", [])
                            if p.get("type") == "text")
            snap[f"s{tag}"] = {"n": len(m0), "hit": mk in blob,
                               "last": (m0[-1]["info"].get("role") if m0 else None)}
            if mk in blob and is_done(m0):
                if tag == "1":
                    d1 = True
                else:
                    d2 = True
        except Exception as e:
            snap[f"s{tag}"] = {"err": str(e)[:60]}
    timeline.append(snap)
    time.sleep(3)
rec["timeline"] = timeline[-24:]
rec["done"] = {"s1": d1, "s2": d2}

# ---- 判据①：各自 marker 回复命中（等值）----
m1_all = messages(s1)
m2_all = messages(s2)
b1 = " ".join((p.get("text") or "") for m in m1_all for p in m.get("parts", []) if p.get("type") == "text")
b2 = " ".join((p.get("text") or "") for m in m2_all for p in m.get("parts", []) if p.get("type") == "text")
rec["marker_check"] = {"s1_hit": M1 in b1, "s2_hit": M2 in b2,
                       "s1_assistant_tail": [t[:120] for t in b1.split("\n") if t.strip()][:2],
                       "s2_assistant_tail": [t[:120] for t in b2.split("\n") if t.strip()][:2]}

# ---- 判据②：零串台（集合）----
ids1 = {m["info"].get("id") for m in m1_all}
ids2 = {m["info"].get("id") for m in m2_all}
rec["crosstalk"] = {
    "msg_id_intersect": sorted(ids1 & ids2),
    "s1_contains_m2": M2 in b1,
    "s2_contains_m1": M1 in b2,
}

# ---- 判据③：登记面 + UI 重影（D1 重判（2026-09-25，变更档 模块0-20260925-02）：懒登记口径已否决，
# 终态口径=核有的 cherry 也应有——桥接新建会话 S1/S2 应各有登记行，缺行即红）----
rec["ui"] = {
    "zone": deleg_zone_dom(),
    "db_s1": db_child_rows(agent_session_id=s1),
    "db_s2": db_child_rows(agent_session_id=s2),
    "dexie_after": dexie_sub_count(),
}
# 同名重影检查：UI body 内 M1/M2 marker 文本计数（若有渲染应恰各 1 次会话）
try:
    from test_reports.f13_b5_lib import cdp_eval_sync
    ghost = json.loads(cdp_eval_sync(
        "(() => JSON.stringify({m1: (document.body.innerText||'').includes('" + M1 + "'),"
        " m2: (document.body.innerText||'').includes('" + M2 + "'),"
        " href: location.href}))()"))
    rec["ui"]["ghost_probe"] = ghost
except Exception as e:
    rec["ui"]["ghost_probe"] = {"err": str(e)[:120]}

# ---- 判据④：并发期核事件流归因（核日志差分 + U1 差分）----
log_rows = log_new_rows(log0)
s1_rows = [l[:200] for l in log_rows if s1 in l]
s2_rows = [l[:200] for l in log_rows if s2 in l]
cross_rows = [l[:200] for l in log_rows if (M1 in l and s2 in l) or (M2 in l and s1 in l)]
u1_new = u1_rows()[rec["baseline"]["u1_rows"]:]
rec["stream_attribution"] = {
    "log_rows_total": len(log_rows), "s1_rows_n": len(s1_rows), "s2_rows_n": len(s2_rows),
    "s1_s2_overlap_rows_n": len([l for l in log_rows if s1 in l and s2 in l]),
    "marker_cross_rows": cross_rows[:6],
    "u1_new_rows": len(u1_new),
    "u1_new_kinds": sorted({r.get("event_type") or r.get("kind") or "?" for r in u1_new})[:8],
}

# ---- 汇总 ----
rec["verdict_items"] = {
    "①S1完整(marker命中+done)": rec["marker_check"]["s1_hit"] and d1,
    "①S2完整(marker命中+done)": rec["marker_check"]["s2_hit"] and d2,
    "②消息id集交集为空": not rec["crosstalk"]["msg_id_intersect"],
    "②S1零含M2": not rec["crosstalk"]["s1_contains_m2"],
    "②S2零含M1": not rec["crosstalk"]["s2_contains_m1"],
    "③登记行(预期=2,D1核镜像)": len(rec["ui"]["db_s1"]) + len(rec["ui"]["db_s2"]) == 2,
    "③无同名重影(marker唯一归属)": (rec["ui"].get("ghost_probe") or {}).get("m1", None) is False
    and (rec["ui"].get("ghost_probe") or {}).get("m2", None) is False,
    "④核日志marker零交叉": not cross_rows,
    "④U1新增(问答轮预期0)": len(u1_new),
    "注入重叠(gap<完成窗)": gap_ms < 20000,
}
save(f"case33_d_b5_3a_concurrent/{RUN}.json", rec)
print("RUN", RUN, "s1", s1[-10:], "s2", s2[-10:], "gap_ms", gap_ms)
for k, v in rec["verdict_items"].items():
    print(" ", k, "=", v)
