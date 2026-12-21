# -*- coding: utf-8 -*-
"""f13 B7 案59（X-2 裁决×并发）：两个 wait=true 治理信封**同时挂起**（双 awaiting）
+ 分别裁决后的独立消散与账本互不覆盖（信封挂 UI active 主会话——OB-9 纪律）。

与 B5 案34 的区分：案34 = 双 ask 并存 + allow/deny 各一（核原生 permission ask 面）；
本案 = 双 awaiting_human 挂起态（治理信封 wait=true ×2）+ 分别裁决（r1=先后同型
deny/deny；r2=一 approve 一 deny，A=allow 经 Homura 派发至终态）。

判据（八类）：
  ① 集合/结构：两 submission id 不相交（无账本/U1 行同时含两 sub）+ 双挂起期各自
     链前段恰 [accepted, question_asked]（段序合法，chain_machine_check 终判）
  ② 等值：裁决 A 后 B 恒 awaiting_human（全窗口采样不变）；裁决 B 后 A 已终态
     不复活（A 链快照前后等值）
  ③ 计数/单调性：awaitingHuman 桶 0→2→1→0 与两信封一一对应；badge(adjPending)
     b0→b0+2→b0+1（B 终态后）→b0（A 终态后，r2 允许次序为 B 先终态）
  ④ 账实一致：账本 status ↔ store awaitingHuman/adjPending ↔ badge DOM 三源；
     B 消散恰 1（B 终态后计数恰降 1，A 不受 B 裁决影响）
用法：python test_reports/f13_b7_case59.py r1|r2
"""
import json
import random
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import ledger_rows, u1_rows  # noqa: E402
from test_reports.f13_b4b_lib import (  # noqa: E402
    active_eureka_session, chain_machine_check, poll_status, reply, status,
)
from test_reports.f13_b5c_lib import (  # noqa: E402
    awaiting_dom, badge_n, env_anchor, submit_wait_bg, u6store,
)
from test_reports.f13_b7_lib import pending_summary, save  # noqa: E402
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402

RUN = sys.argv[1] if len(sys.argv) > 1 else "r1"
RAND = random.randint(10**6, 10**7 - 1)
# 裁决形态显式参数（argv[2]，缺省 r1=deny/deny 先后同型、r2=allow/deny 一驳一批）：
DEC_A = sys.argv[2] if len(sys.argv) > 2 else ("deny" if RUN == "r1" else "allow")
DEC_B = "deny"
SUB_A = f"f13b7-c59a-{RUN}-{RAND}"
SUB_B = f"f13b7-c59b-{RUN}-{RAND}"

U6_STORE_FULL = r"""
(() => {
  const rootEl = document.getElementById('root');
  const fkey = rootEl && Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));
  if (!fkey) return JSON.stringify({ err: 'no container' });
  let f = rootEl[fkey]; let store = null; let hop = 0;
  while (f && hop < 4000 && !store) {
    if (f.memoizedProps && f.memoizedProps.store && typeof f.memoizedProps.store.getState === 'function') { store = f.memoizedProps.store; break; }
    f = f.child !== null && f.child !== undefined ? f.child : (f.sibling !== null && f.sibling !== undefined ? f.sibling : (f.return ? f.return.sibling : null));
    hop++;
  }
  if (!store) return JSON.stringify({ err: 'no store' });
  const s = store.getState();
  const u6 = s.u6Signal || {};
  const adj = s.u6Adjudication || {};
  const pend = Object.entries(adj.byQuestionId || {})
    .filter(([, v]) => v && (v.status || 'pending') === 'pending')
    .map(([k, v]) => (v || {}).submission_id || '');
  // awaiting 桶折叠口径（= U6SignalPresenter.foldAwaitingEntries 同构）：
  // 桶为只追加日志，bar 实显 = 按 submission_id 折叠（enter 置 / clear 删）。
  const folded = new Map();
  for (const sigId of (u6.awaitingHuman || [])) {
    const sig = (u6.bySignalId || {})[sigId];
    if (!sig) continue;
    const p = sig.payload || {};
    if (typeof p.submission_id !== 'string' || !p.submission_id) continue;
    if (p.state === 'enter') folded.set(p.submission_id, 1);
    else if (p.state === 'clear') folded.delete(p.submission_id);
  }
  const bar = document.querySelector('[data-testid="u6-awaiting-human"]');
  return JSON.stringify({
    awaitingHumanRaw: (u6.awaitingHuman || []).length,
    awaitingFolded: folded.size,
    awaitingFoldedSubs: [...folded.keys()],
    barPresent: !!bar,
    barText: bar ? (bar.textContent || '').trim().slice(0, 100) : null,
    adjPending: pend.length,
    adjPendingSubs: pend,
  });
})()"""


def store_full():
    try:
        return json.loads(cdp_eval_sync(U6_STORE_FULL))
    except Exception as e:
        return {"err": str(e)[:150]}


def badge_now():
    try:
        return badge_n(awaiting_dom())
    except Exception:
        return -1


def wait_badge(target, timeout=30):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if badge_now() == target:
            return True, round(time.time() - t0, 1)
        time.sleep(1)
    return False, round(time.time() - t0, 1)


def chain_types(sub):
    rows = [e for e in ledger_rows() if e.get("submission_id") == sub]
    rows.sort(key=lambda e: e.get("sequence", 0))
    return [e.get("event_type") for e in rows]


rec = {"run": RUN, "rand": RAND, "dec_a": DEC_A, "dec_b": DEC_B,
       "sub_a": SUB_A, "sub_b": SUB_B,
       "ts": time.strftime("%Y-%m-%d %H:%M:%S")}

# ---------- t0 基线 ----------
sid = active_eureka_session()
rec["sid"] = sid
rec["u6_active_cherry_id"] = (u6store() or {}).get("activeSession")
u1_0, led_0 = len(u1_rows()), len(ledger_rows())
b0 = badge_now()
st0 = store_full()
pend_pre = pending_summary()
rec["baseline"] = {"u1_rows": u1_0, "ledger_rows": led_0, "badge": b0,
                   "store": st0, "pending_pre": pend_pre}

env_a = env_anchor(SUB_A, sid, f"F13:B7:case59-A-{RUN}-{RAND}",
                   f"记录 f13 案59 X-2 双挂起信封 A（rand={RAND}）",
                   "f13 B7 案59：裁决×并发——双 awaiting 挂起独立消散判据复算")
env_b = env_anchor(SUB_B, sid, f"F13:B7:case59-B-{RUN}-{RAND}",
                   f"记录 f13 案59 X-2 双挂起信封 B（rand={RAND}）",
                   "f13 B7 案59：裁决×并发——双 awaiting 挂起独立消散判据复算")
env_a["wait"] = True
env_b["wait"] = True
rec["prompt_note"] = ("直投信封（桥接 POST /api/governance/submit wait=true ×2，"
                      "session_id=UI active 主会话——案36/55 手法；提示词驱动面不适用"
                      "（信封=治理 API 面），OB-9 信封挂点纪律已遵")

# ---------- 双挂起 ----------
box_a = submit_wait_bg(env_a)
box_b = submit_wait_bg(env_b)
t_submit = time.time()
ok_a, _ = poll_status(SUB_A, lambda p: p.get("status") == "awaiting_human",
                      timeout=60, interval=2)
ok_b, _ = poll_status(SUB_B, lambda p: p.get("status") == "awaiting_human",
                      timeout=60, interval=2)
rec["dual_awaiting_seen"] = {"a": ok_a, "b": ok_b,
                             "a_s": round(time.time() - t_submit, 1)}

# ---------- 双挂起窗口采样（≥3 点，状态稳定） ----------
dual_samples = []
t0w = time.time()
for mark in (4, 16, 28, 36):
    while time.time() - t0w < mark:
        time.sleep(0.5)
    st = store_full()
    dual_samples.append({
        "t": round(time.time() - t0w, 1),
        "status_a": (status(SUB_A) or {}).get("status"),
        "status_b": (status(SUB_B) or {}).get("status"),
        "awaitingFolded": st.get("awaitingFolded"),
        "awaitingHumanRaw": st.get("awaitingHumanRaw"),
        "foldedSubs": st.get("awaitingFoldedSubs"),
        "barPresent": st.get("barPresent"),
        "barText": st.get("barText"),
        "adjPending": st.get("adjPending"),
        "adjHasA": SUB_A in (st.get("adjPendingSubs") or []),
        "adjHasB": SUB_B in (st.get("adjPendingSubs") or []),
        "badge": badge_now(),
    })
rec["dual_window_samples"] = dual_samples
rec["chain_prefix_dual"] = {"a": chain_types(SUB_A), "b": chain_types(SUB_B)}

# ---------- 裁决 A ----------
t_reply_a = time.time()
rec["reply_a"] = str(reply(SUB_A, DEC_A, f"f13 B7 案59 {RUN} 裁决 A={DEC_A}"))[:120]
if DEC_A == "deny":
    ok_fin_a, proj_a = poll_status(SUB_A, lambda p: p.get("status") == "rejected",
                                   timeout=120, interval=2)
else:
    b_samples_during_a = []
    deadline = time.time() + 480
    ok_fin_a, proj_a = False, None
    while time.time() < deadline:
        p = status(SUB_A) or {}
        b_samples_during_a.append({"t": round(time.time() - t_reply_a, 1),
                                   "status_a": p.get("status"),
                                   "status_b": (status(SUB_B) or {}).get("status")})
        if str(p.get("status") or "").startswith("execution_"):
            ok_fin_a, proj_a = True, p
            break
        time.sleep(6)
    rec["b_status_during_a_exec"] = b_samples_during_a
rec["a_final"] = {"seen": ok_fin_a, "status": (proj_a or {}).get("status"),
                  "dispatch_child": ((proj_a or {}).get("dispatch") or {}).get("child_session_id")}
rec["a_settle_s"] = round(time.time() - t_reply_a, 1)

# A 终态后现场（B 应恒 awaiting）
st_after_a = store_full()
rec["after_a"] = {
    "status_b": (status(SUB_B) or {}).get("status"),
    "awaitingFolded": st_after_a.get("awaitingFolded"),
    "foldedSubs": st_after_a.get("awaitingFoldedSubs"),
    "barPresent": st_after_a.get("barPresent"),
    "adjPending": st_after_a.get("adjPending"),
    "badge": badge_now(),
    "chain_a": chain_types(SUB_A),
}
chain_a_snapshot = chain_types(SUB_A)  # 不复活锚：B 裁决前后等值对比

# ---------- 裁决 B（deny） ----------
t_reply_b = time.time()
rec["reply_b"] = str(reply(SUB_B, DEC_B, f"f13 B7 案59 {RUN} 裁决 B=deny"))[:120]
ok_fin_b, proj_b = poll_status(SUB_B, lambda p: p.get("status") == "rejected",
                               timeout=120, interval=2)
rec["b_final"] = {"seen": ok_fin_b, "status": (proj_b or {}).get("status")}
rec["b_settle_s"] = round(time.time() - t_reply_b, 1)

# badge 回落（B 终态后；r2 时 A 可能已终态——目标 b0）
ok_badge0, badge0_s = wait_badge(b0, timeout=30)
rec["badge_back_to_b0"] = {"ok": ok_badge0, "s": badge0_s, "value": badge_now()}

# wait 线程返回（两信封各自 P2d clear）
for _ in range(40):
    if box_a["t_ret"] is not None and box_b["t_ret"] is not None:
        break
    time.sleep(1)
rec["wait_threads"] = {
    "a_returned": box_a["t_ret"] is not None,
    "b_returned": box_b["t_ret"] is not None,
    "a_result_http": (box_a["result"] or {}).get("http") if box_a["result"] else None,
    "b_result_http": (box_b["result"] or {}).get("http") if box_b["result"] else None,
    "a_error": box_a["error"], "b_error": box_b["error"],
}

# ---------- 终态现场 ----------
st_fin = store_full()
rec["final"] = {
    "chain_a": chain_types(SUB_A), "chain_b": chain_types(SUB_B),
    "chain_a_unchanged_after_b": chain_types(SUB_A) == chain_a_snapshot,
    "awaitingFolded": st_fin.get("awaitingFolded"),
    "awaitingHumanRaw": st_fin.get("awaitingHumanRaw"),
    "barPresent": st_fin.get("barPresent"),
    "adjPending": st_fin.get("adjPending"),
    "badge": badge_now(),
}
rec["chain_machine_a"] = chain_machine_check(SUB_A)
rec["chain_machine_b"] = chain_machine_check(SUB_B)

# ---------- U1/账本差分（零串扰） ----------
u1_new = u1_rows()[u1_0:]
led_new = ledger_rows()[led_0:]
u1_a = [r for r in u1_new if SUB_A in json.dumps(r, ensure_ascii=False)]
u1_b = [r for r in u1_new if SUB_B in json.dumps(r, ensure_ascii=False)]
u1_cross = [r for r in u1_new if SUB_A in json.dumps(r, ensure_ascii=False)
            and SUB_B in json.dumps(r, ensure_ascii=False)]
led_cross = [e for e in led_new if SUB_A == e.get("submission_id")
             and SUB_B == e.get("submission_id")]
rec["diff"] = {
    "u1_new_n": len(u1_new), "u1_a_rows": len(u1_a), "u1_b_rows": len(u1_b),
    "u1_cross_rows": len(u1_cross),
    "ledger_new_subs": sorted({e.get("submission_id") for e in led_new}),
    "ledger_cross_rows": len(led_cross),
}
pend_post = pending_summary()
rec["pending_post"] = pend_post
pre_ids = {p["id"] for p in pend_pre}
post_ids = {p["id"] for p in pend_post}
rec["pending_conserved"] = pre_ids <= post_ids

# ---------- 判据归并 ----------
d = rec["dual_window_samples"]
dual_ok = bool(d) and all(s["status_a"] == "awaiting_human"
                          and s["status_b"] == "awaiting_human" for s in d)
b_held = rec["after_a"]["status_b"] == "awaiting_human"
if DEC_A == "allow":
    b_held = b_held and all(s["status_b"] == "awaiting_human"
                            for s in rec.get("b_status_during_a_exec", []))
prefix_ok = all(t in ("accepted", "question_asked")
                for t in rec["chain_prefix_dual"]["a"] + rec["chain_prefix_dual"]["b"]) \
    and rec["chain_prefix_dual"]["a"] and rec["chain_prefix_dual"]["b"]
adj_dual_ok = all(s["adjHasA"] and s["adjHasB"] and s["awaitingFolded"] == 2
                  for s in d)
await2_ok = all(s["awaitingFolded"] == 2 and s["barPresent"] for s in d)
badge_dual = all(s["badge"] == b0 + 2 for s in d)
b_dissolve_1 = (rec["b_final"]["status"] == "rejected"
                and rec["final"]["chain_b"] == ["accepted", "question_asked", "human_rejected"])
rec["verdict_items"] = {
    "①双挂起各自链前段[accepted,question_asked](结构)": prefix_ok,
    "①'两sub不相交+零交叉行(集合)": SUB_A != SUB_B and not rec["diff"]["u1_cross_rows"]
        and not rec["diff"]["ledger_cross_rows"],
    "②双挂起窗口状态稳定(等值)": dual_ok,
    "②'裁决A后B恒awaiting(等值,含A执行全窗)": b_held,
    "③awaiting折叠桶 0→2→…→0 与两信封一一(计数)": await2_ok
        and rec["final"]["awaitingFolded"] == 0 and not rec["final"]["barPresent"],
    "③'adjPending含A/B各一(账实一致)": adj_dual_ok,
    "③''B消散恰1:链恰3段+终态rejected(结构/计数)": b_dissolve_1,
    "④badge b0→b0+2→…→b0(计数)": badge_dual and ok_badge0,
    "④'A不复活:链快照等值(等值)": rec["final"]["chain_a_unchanged_after_b"],
    "④''A段序合法(结构)": rec["chain_machine_a"].get("pass"),
    "④'''B段序合法(结构)": rec["chain_machine_b"].get("pass"),
    "⑤wait线程各自返回(P2d)": rec["wait_threads"]["a_returned"]
        and rec["wait_threads"]["b_returned"],
    "⑤'核pending守恒(集合)": rec["pending_conserved"],
}

save(f"case59_x2_dualpending/{RUN}.json", rec)
print("RUN", RUN, "SUB_A", SUB_A, "SUB_B", SUB_B)
for k, v in rec["verdict_items"].items():
    print(" ", k, "=", v)
print("chain_a:", rec["final"]["chain_a"])
print("chain_b:", rec["final"]["chain_b"])
print("a_final:", rec["a_final"], "b_final:", rec["b_final"])
print("badge:", b0, "->", [s["badge"] for s in d], "->", rec["final"]["badge"])
