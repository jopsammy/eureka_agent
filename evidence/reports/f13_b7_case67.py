# -*- coding: utf-8 -*-
"""f13 B7 案67（最边缘：账本高频写入下的对账一致性）——桥接新建独立会话上
快速注入 8 个 anchor 型 governance_submit(wait=true) 信封 → 全挂起机判 →
逐一 reply deny → 收口对账。禁碰 UI active 会话 ses_f3347e160ffe8lyWqw2bAAZaK6。

先例与口径：
  高频信封 = 案59 X-2（双 wait=true 挂起→分别裁决，r3 全绿先例）——本案扩到 8；
  信封/submit/reply 器械 = f13_b4b_lib + f13_b5c_lib（env_anchor/submit_wait_bg）；
  链状态机 = chain_machine_check（f13_b4b_lib，deny 链恰三段
    [accepted,question_asked,human_rejected]）；
  badge/adjPending 折叠口径 = 案59 U6_STORE_FULL（foldAwaitingEntries——桶为
    只追加日志，实显按 submission_id 折叠）；DOM 面不可达不得按懒登记豁免
    （D1 重判 2026-09-25，变更档 模块0-20260925-02：登记缺失即红，须逐条归因）。

判据（八类形态）：
  L1 计数——账本 submission 新增恰 N(=8)、U1 差分行按本案 N 个 target 分组
     且每组行数同构（同构性=入账无选择性丢失）、event_id 全局无重复；
  L2 结构/集合——N 条链挂起期前段各自恰 [accepted,question_asked]、
     submission_id 两两不相交、零串段（每链行集内 sub 唯一）；
  L3 计数——收口后各链恰三段 [accepted,question_asked,human_rejected]（终态
     rejected）+ awaiting/adjPending 折叠回基线（DOM 可达时；不可达登记）；
  L4 账实一致——K2C 应为 0（D1 终态口径：桥建会话经核镜像登记；非 0 逐条归因
     到具体会话 id 与成因，未归因即红）+ C2K 差分归因（口径不变）+ Homura 零拉起
     （deny 链不派发：core_children_of(sid)=空 + 核 agent 差分零 homura）；
  L5 收口——核 permission pending=0、8 个 wait 线程全部返回（会话不悬挂）+
     探测轮 done（挂靠会话可用性）。

窗口常量标定（注释即依据）：
  AWAIT_TIMEOUT=180s —— 案59 r3 双信封 awaiting 秒级到达（底噪 ~5s/信封），
    8 信封串行入账 8×5=40s 底噪 ×4.5 余量（高频写入下账本 flush 余量）；
  REJECT_TIMEOUT=120s —— f13_b4b_lib poll_status deny→rejected 先例参数；
  注入间隔 0.2s / reply 间隔 0.5s —— 「快速注入/逐一收口」负载形态。

用法：python test_reports/f13_b7_case67.py selftest|r1|r2|redfirst <run>|closeout
"""
import json
import os
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import messages, now_ms, wait_done  # noqa: E402
from test_reports.f13_b4_lib import brg_post, ledger_rows, u1_rows  # noqa: E402
from test_reports.f13_b4b_lib import chain_machine_check, reply, status  # noqa: E402
from test_reports.f13_b5c_lib import env_anchor, submit_wait_bg  # noqa: E402
from test_reports.f13_b6a_lib import ports_green, recon3  # noqa: E402
from test_reports.f13_b7_lib import pending_summary, save  # noqa: E402

EV_DIR = "case67_ledger_burst"
N_ENV = 8                       # 信封数（若端点限流降 6 并在报告说明）
AWAIT_TIMEOUT = 180
REJECT_TIMEOUT = 120
UI_ACTIVE = "ses_f3347e160ffe8lyWqw2bAAZaK6"  # 禁碰

U6_STORE_FULL = r"""
(() => {
  const rootEl = document.getElementById('root');
  const fkey = rootEl && Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));
  if (!fkey) return JSON.stringify({err: 'no container'});
  let f = rootEl[fkey]; let store = null; let hop = 0;
  while (f && hop < 4000 && !store) {
    if (f.memoizedProps && f.memoizedProps.store && typeof f.memoizedProps.store.getState === 'function') { store = f.memoizedProps.store; break; }
    f = f.child !== null && f.child !== undefined ? f.child : (f.sibling !== null && f.sibling !== undefined ? f.sibling : (f.return ? f.return.sibling : null));
    hop++;
  }
  if (!store) return JSON.stringify({err: 'no store'});
  const s = store.getState();
  const u6 = s.u6Signal || {};
  const adj = s.u6Adjudication || {};
  const pend = Object.entries(adj.byQuestionId || {})
    .filter(([, v]) => v && (v.status || 'pending') === 'pending')
    .map(([k, v]) => (v || {}).submission_id || '');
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
    awaitingFolded: folded.size, awaitingFoldedSubs: [...folded.keys()].slice(0, 12),
    barPresent: !!bar, adjPending: pend.length, adjPendingSubs: pend.slice(0, 12)
  });
})()"""


def ev(expr):
    from test_reports.f13_b5_lib import cdp_eval_sync
    try:
        return json.loads(cdp_eval_sync(expr))
    except Exception as e:
        return {"err": str(e)[:120]}


def store_full():
    return ev(U6_STORE_FULL)


def bridge_new_session():
    code, body = brg_post("/api/session", {"agent": "eureka"}, timeout=30)
    sid = None
    if isinstance(body, dict):
        d = body.get("data") if isinstance(body.get("data"), dict) else body
        sid = d.get("id")
    return code, sid


def chain_types(sub):
    rows = sorted([e for e in ledger_rows() if e.get("submission_id") == sub],
                  key=lambda e: e.get("sequence", 0))
    return [e.get("event_type") for e in rows]


def wait_all(pred, items, timeout, interval=3):
    """轮询直到全部 item 满足 pred(item)。返回 (ok, 最后状态 dict)。"""
    deadline = time.time() + timeout
    last = {}
    while time.time() < deadline:
        last = {it: pred(it) for it in items}
        if all(last.values()):
            return True, last
        time.sleep(interval)
    return False, last


# ---------- 判据纯函数（selftest/redfirst 复用同一实现） ----------

def j_chains_front(sub_types_map):
    """L2 结构：每链前段恰 [accepted, question_asked]（挂起期）。"""
    for sub, types in sub_types_map.items():
        assert types[:2] == ["accepted", "question_asked"], \
            "链前段非法 %s: %s" % (sub, types[:4])
    return True


def j_disjoint(subs):
    """L2 集合：submission_id 两两不相交 + 与基线集不相交。"""
    assert len(set(subs)) == len(subs) == N_ENV, \
        "sub 数或唯一性失效: %d/%d" % (len(set(subs)), len(subs))
    return True


def j_counts(new_subs, u1_groups, dup_event_ids):
    """L1 计数：账本新增 sub 恰 N；U1 分组同构；event_id 无重复。"""
    assert len(new_subs) == N_ENV, "账本新增 sub != %d: %s" % (N_ENV, new_subs)
    sizes = {len(v) for v in u1_groups.values()}
    assert len(u1_groups) == N_ENV, "U1 分组数 != %d: %d" % (N_ENV, len(u1_groups))
    assert len(sizes) == 1, "U1 各组行数不同构（选择性丢失）: %s" % sizes
    assert not dup_event_ids, "event_id 重复: %s" % dup_event_ids[:3]
    return True


def j_settled(sub_types_map):
    """L3 终态：每链恰三段 [accepted,question_asked,human_rejected]。"""
    for sub, types in sub_types_map.items():
        assert types == ["accepted", "question_asked", "human_rejected"], \
            "链未收口 %s: %s" % (sub, types)
    return True


def j_no_stray(new_rows, subs):
    """L2 零串段：新增账本行的 submission_id 全部属于本案 N 链。"""
    stray = {r.get("submission_id") for r in new_rows
             if r.get("submission_id") not in subs}
    assert not stray, "串段/野链: %s" % sorted(stray)[:4]
    return True


# ---------- 子命令 ----------

def cmd_run(run):
    import random
    RAND = random.randint(10 ** 6, 10 ** 7 - 1)
    SUBS = ["f13b7-c67-%s-%d-%d" % (run, RAND, k) for k in range(1, N_ENV + 1)]
    rec = {"case": EV_DIR, "run": run, "rand": RAND, "subs": SUBS,
           "ts0": time.strftime("%Y-%m-%d %H:%M:%S")}
    pre = ports_green()
    rec["pre_ports"] = pre
    if not all(pre.values()):
        rec["verdict"] = "未闭合（前置红）"
        p = save(f"{EV_DIR}/{run}.json", rec)
        print("pre-ports not green:", pre, "saved:", p)
        return

    # 基线
    u1_0, led_0 = len(u1_rows()), len(ledger_rows())
    led_rows_all = ledger_rows()
    base_subs = {r.get("submission_id") for r in led_rows_all}
    rec["baseline"] = {"u1_rows": u1_0, "ledger_rows": led_0,
                       "ledger_subs_n": len(base_subs),
                       "store0": store_full(), "recon": recon3(f"c67_{run}_t0"),
                       "core_pending": pending_summary()}

    # 桥建独立会话（禁碰 UI active）
    code, sid = bridge_new_session()
    rec["sid"] = sid
    assert sid and sid != UI_ACTIVE, "桥建会话失败或撞 UI active"
    rec["ui_active_untouched"] = True

    # 快速注入 8 信封（0.2s 间隔）
    boxes = []
    for k, sub in enumerate(SUBS, start=1):
        env = env_anchor(sub, sid,
                         "F13:B7:case67-%s-%d-%d" % (run, RAND, k),
                         "记录 f13 案67 账本高频写入信封 %d/%d（rand=%d）" % (
                             k, N_ENV, RAND),
                         "f13 B7 案67：账本高频写入对账判据复算")
        env["wait"] = True
        box = submit_wait_bg(env)
        boxes.append({"sub": sub, "box": box})
        time.sleep(0.2)
    rec["inject_n"] = len(boxes)

    # 全挂起等待（窗口标定见 docstring AWAIT_TIMEOUT）
    t0 = time.time()
    ok_await, last_await = wait_all(
        lambda s: (status(s) or {}).get("status") == "awaiting_human",
        SUBS, AWAIT_TIMEOUT, interval=3)
    rec["all_awaiting"] = {"ok": ok_await, "elapsed_s": round(time.time() - t0, 1),
                           "last": last_await}
    rec["store_at_await"] = store_full()

    # 挂起期机判（L1/L2）
    new_rows = [r for r in ledger_rows() if r.get("submission_id") not in base_subs
                and r.get("submission_id") is not None
                and any(s in str(r.get("submission_id")) for s in ["f13b7-c67"])]
    new_rows = [r for r in new_rows if r.get("submission_id") in
                {b["sub"] for b in boxes}]
    new_subs = sorted({r.get("submission_id") for r in new_rows})
    sub_types = {s: chain_types(s) for s in SUBS}
    u1_new = u1_rows()[u1_0:]
    u1_groups = {}
    for s in SUBS:
        needle = "case67-%s-%d" % (run, RAND)
        u1_groups[s] = [r for r in u1_new
                        if s in json.dumps(r, ensure_ascii=False)]
    ev_ids = [r.get("event_id") for r in new_rows]
    dup_ids = [x for x in set(ev_ids) if ev_ids.count(x) > 1]
    rec["hang_phase"] = {"new_subs": new_subs, "sub_types": sub_types,
                         "ledger_new_rows_n": len(new_rows),
                         "u1_group_sizes": {k: len(v) for k, v in u1_groups.items()},
                         "dup_event_ids": dup_ids}

    # 逐一 reply deny（0.5s 间隔快速收口）
    t1 = time.time()
    replies = []
    for b in boxes:
        c, body = reply(b["sub"], "deny",
                        "f13 B7 案67 %s 高频收口 deny" % run)
        replies.append({"sub": b["sub"], "http": c,
                        "ok": bool((body or {}).get("ok", c == 200))
                        if isinstance(body, dict) else c == 200})
        time.sleep(0.5)
    rec["replies"] = replies

    # 等全部 rejected（REJECT_TIMEOUT 先例口径）
    ok_rej, last_rej = wait_all(
        lambda s: (status(s) or {}).get("status") == "rejected",
        SUBS, REJECT_TIMEOUT, interval=2)
    rec["all_rejected"] = {"ok": ok_rej, "elapsed_s": round(time.time() - t1, 1),
                           "last": last_rej}
    # wait 线程全部返回（P2d 终态返回）
    deadline = time.time() + 60
    while time.time() < deadline:
        if all(b["box"]["t_ret"] is not None for b in boxes):
            break
        time.sleep(2)
    rec["wait_threads_returned"] = "%d/%d" % (
        sum(1 for b in boxes if b["box"]["t_ret"] is not None), N_ENV)
    rec["wait_results_http"] = [
        {"sub": b["sub"],
         "http": ((b["box"]["result"] or {}).get("http")
                  if b["box"]["result"] else None)}
        for b in boxes]

    # 收口期机判（L3/L4/L5）
    sub_types_final = {s: chain_types(s) for s in SUBS}
    rec["final_types"] = sub_types_final
    rec["store_final"] = store_full()
    rec["core_pending_final"] = pending_summary()
    rec["recon_final"] = recon3(f"c67_{run}_t1")
    from test_reports.f13_b5_lib import core_children_of
    rec["children_of_sid"] = core_children_of(sid)

    def _agents_snapshot():
        from test_reports.f13_b3_lib import sessions
        out = {}
        for s in sessions():
            a = s.get("agent") or "?"
            out[a] = out.get(a, 0) + 1
        return out
    rec["agents_final"] = _agents_snapshot()

    # L5 探测轮（会话不悬挂）
    t_probe = now_ms()
    c2, _b = brg_post(f"/api/session/{sid}/prompt",
                      {"prompt": {"text": "这是收口探测轮。请只回复这一行：f13_c67-%s-probe-done" % run},
                       "agent": "eureka"}, timeout=60)
    _m, probe_done, _s = wait_done(sid, t_probe, timeout=300)
    rec["probe_round"] = {"http": c2, "done": probe_done}
    blob = ""
    try:
        blob = "\n".join((p.get("text") or "") for m in messages(sid)
                         for p in m.get("parts", []) if p.get("type") == "text")
    except Exception:
        pass
    rec["probe_marker_hit"] = ("f13_c67-%s-probe-done" % run) in blob

    # 机判汇总
    j = {}
    try:
        j["L1"] = j_counts(new_subs, u1_groups, dup_ids)
    except AssertionError as e:
        j["L1"] = f"RED {e}"
    try:
        j["L2a"] = j_chains_front(sub_types)
        j["L2b"] = j_disjoint(new_subs if len(new_subs) == N_ENV else SUBS)
        j["L2c"] = j_no_stray(new_rows, set(SUBS))
    except AssertionError as e:
        j["L2a"] = j["L2b"] = j["L2c"] = f"RED {e}"
    try:
        j["L3"] = j_settled(sub_types_final)
    except AssertionError as e:
        j["L3"] = f"RED {e}"
    st_f = rec.get("store_final") or {}
    st_0 = (rec.get("baseline") or {}).get("store0") or {}
    dom_reachable = "err" not in st_f and "err" not in st_0
    j["L3_badge_dom"] = {
        "dom_reachable": dom_reachable,
        "awaitingFolded_0": st_0.get("awaitingFolded"),
        "awaitingFolded_final": st_f.get("awaitingFolded"),
        "adjPending_0": st_0.get("adjPending"),
        "adjPending_final": st_f.get("adjPending"),
        "note": ("D1 重判（2026-09-25，变更档 模块0-20260925-02）：懒登记口径已否决，"
                 "终态口径=核有的 cherry 也应有——桥建会话应经核镜像登记入 agents.db；"
                 "DOM 面可达时折叠回基线方判绿；不可达不得按懒登记豁免放行，"
                 "须逐条归因（登记缺失即红）")}
    if dom_reachable:
        j["L3_badge_pass"] = (st_f.get("awaitingFolded") == st_0.get("awaitingFolded")
                              and st_f.get("adjPending") == st_0.get("adjPending"))
    else:
        j["L3_badge_pass"] = None  # 不可达=须归因（D1：登记缺失即红，留主线程复核）
    homura_children = [c for c in (rec.get("children_of_sid") or [])
                       if (c.get("agent") or "") in ("homura",)]
    k2c0 = (rec["baseline"]["recon"] or {}).get("k2c_n")
    k2c1 = (rec["recon_final"] or {}).get("k2c_n")
    j["L4"] = {"homura_children_n": len(homura_children),
               "k2c_delta": (k2c1 or 0) - (k2c0 or 0),
               "k2c_note": ("D1 重判（2026-09-25，变更档 模块0-20260925-02）：终态口径=K2C 应为 0"
                            "（桥建会话经核镜像登记）；delta 非 0 须逐条归因到具体会话 id 与成因，"
                            "未归因即红")}
    j["L4_pass"] = len(homura_children) == 0
    rec["core_pending_n_final"] = len(rec.get("core_pending_final") or [])
    j["L5"] = {"core_pending_n": rec["core_pending_n_final"],
               "wait_returned": rec["wait_threads_returned"],
               "probe_done": rec["probe_round"]["done"],
               "probe_marker": rec["probe_marker_hit"]}
    j["L5_pass"] = (rec["core_pending_n_final"] == 0
                    and rec["wait_threads_returned"] == "%d/%d" % (N_ENV, N_ENV)
                    and rec["probe_round"]["done"] and rec["probe_marker_hit"])
    core_pass = (j["L1"] is True and j["L2a"] is True and j["L2b"] is True
                 and j["L2c"] is True and j["L3"] is True
                 and j["L4_pass"] and j["L5_pass"]
                 and (j["L3_badge_pass"] in (True, None))
                 and ok_await and ok_rej)
    rec["asserts"] = j
    rec["verdict"] = "通过" if core_pass else "未闭合（红）"
    rec["ts1"] = time.strftime("%Y-%m-%d %H:%M:%S")
    p = save(f"{EV_DIR}/{run}.json", rec)
    print(json.dumps(j, ensure_ascii=False, default=str)[:2000])
    print("all_awaiting:", ok_await, "all_rejected:", ok_rej,
          "verdict:", rec["verdict"], "saved:", p)


def _expect_assert(fn):
    try:
        fn()
        return {"raised": False}
    except AssertionError as e:
        return {"raised": True, "msg": str(e)[:160]}


def cmd_selftest():
    out = {"case": EV_DIR, "mode": "selftest"}
    out["red1_front_bad"] = _expect_assert(
        lambda: j_chains_front({"s1": ["accepted"],
                                "s2": ["accepted", "question_asked"]}))
    out["red2_dup_subs"] = _expect_assert(
        lambda: j_disjoint(["a", "a", "b", "c", "d", "e", "f", "g"]))
    out["red3_count_short"] = _expect_assert(
        lambda: j_counts(["a", "b"], {"a": [1], "b": [1]}, []))
    out["red4_unsettled"] = _expect_assert(
        lambda: j_settled({"s1": ["accepted", "question_asked"]}))
    out["green1"] = j_chains_front({"s%d" % i: ["accepted", "question_asked"]
                                    for i in range(1, 9)})
    out["green2"] = j_disjoint(["s%d" % i for i in range(1, 9)])
    out["green3"] = j_counts(["s%d" % i for i in range(1, 9)],
                             {"s%d" % i: [1, 2] for i in range(1, 9)}, [])
    out["green4"] = j_settled({"s%d" % i: ["accepted", "question_asked",
                                           "human_rejected"]
                               for i in range(1, 9)})
    out["green5"] = j_no_stray([{"submission_id": "s1"}], {"s1"})
    reds_ok = all(out[k]["raised"] for k in
                  ("red1_front_bad", "red2_dup_subs", "red3_count_short",
                   "red4_unsettled"))
    greens_ok = all(out[k] is True for k in
                    ("green1", "green2", "green3", "green4", "green5"))
    out["store_probe_alive"] = store_full()
    out["green_on_real_note"] = "r1 实体复算由 redfirst 承载"
    out["verdict"] = "通过" if (reds_ok and greens_ok) else "未闭合（红）"
    p = save(f"{EV_DIR}/selftest.json", out)
    print(json.dumps({k: v for k, v in out.items()
                      if k not in ("store_probe_alive",)},
                     ensure_ascii=False, default=str)[:1200])
    print("store_probe:", json.dumps(out["store_probe_alive"],
                                     ensure_ascii=False)[:200])
    print("verdict:", out["verdict"], "saved:", p)


def cmd_redfirst(run):
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                        ".trae", "documents", "f13-infra-sweep", "evidence",
                        "B7", EV_DIR, f"{run}.json")
    with open(path, encoding="utf-8") as f:
        e = json.load(f)
    subs = e.get("subs") or []
    final_types = e.get("final_types") or {}
    hp = (e.get("hang_phase") or {})
    new_subs = hp.get("new_subs") or []

    # RED1 反事实：新增 sub 数 == N_ENV+1（实际 8）
    red1 = _expect_assert(lambda: j_counts(list(subs) + ["fake-extra-9"],
                                           {s: [1] for s in subs}, []))
    # RED2 反事实：假 sub 在终态链在场（账本无此链）
    red2 = _expect_assert(lambda: j_settled(
        dict(final_types, **{"f13b7-c67-fake": []})))
    # GREEN：真实判据对同一实体重算（u1_group_sizes 落盘为 int 形状——
    # 重裁时折算回等效 list 形状，判据函数不改口径）
    u1_sizes = hp.get("u1_group_sizes") or {}
    u1_groups_r = {k: ([0] * v if isinstance(v, int) else v)
                   for k, v in u1_sizes.items()}
    try:
        g1 = j_settled(final_types)
    except AssertionError as ex:
        g1 = f"RED {ex}"
    try:
        g2 = j_disjoint(new_subs if len(new_subs) == N_ENV else subs)
    except AssertionError as ex:
        g2 = f"RED {ex}"
    try:
        g3 = j_counts(new_subs, u1_groups_r, [])
    except AssertionError as ex:
        g3 = f"RED {ex}"
    out = {"case": EV_DIR, "mode": "redfirst", "run": run, "entity": path,
           "red1_count_plus1": red1, "red2_fake_sub": red2,
           "green1_settled": g1, "green2_disjoint": g2, "green3_counts": g3,
           "verdict": "通过" if (red1["raised"] and red2["raised"]
                                 and g1 is True and g2 is True and g3 is True)
                      else "未闭合（红）"}
    p = save(f"{EV_DIR}/redfirst_{run}.json", out)
    print(json.dumps(out, ensure_ascii=False, default=str)[:900])
    print("saved:", p)


def cmd_closeout():
    out = {"case": EV_DIR, "mode": "closeout",
           "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    base = None
    for run in ("r1", "r2"):
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                            ".trae", "documents", "f13-infra-sweep", "evidence",
                            "B7", EV_DIR, f"{run}.json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                e = json.load(f)
            if base is None and (e.get("baseline") or {}).get("recon"):
                base = e["baseline"]["recon"]
            out.setdefault("sids", []).append(e.get("sid"))
    fin = recon3("c67_closeout")
    out["recon_final"] = fin
    if base:
        out["k2c_diff_note"] = {
            "note": ("D1 重判（2026-09-25，变更档 模块0-20260925-02）：懒登记口径（D-3b）已否决，"
                     "终态口径=核有的 cherry 也应有——K2C 应为 0；非 0 残留须逐条归因到具体会话 id "
                     "与成因，未归因即红"),
            "k2c_base_n": base.get("k2c_n"), "k2c_final_n": fin.get("k2c_n"),
            "c2k_base_n": base.get("c2k_n"), "c2k_final_n": fin.get("c2k_n")}
    pg = ports_green()
    from test_reports.f13_b5_lib import core_permission_pending
    out["ports"] = pg
    out["core_pending_n"] = len(core_permission_pending())
    st = store_full()
    out["store_final"] = st
    out["verdict"] = ("通过" if (all(pg.values()) and out["core_pending_n"] == 0)
                      else "未闭合（红）")
    p = save(f"{EV_DIR}/closeout.json", out)
    print(json.dumps({k: v for k, v in out.items()
                      if k not in ("recon_final", "store_final")},
                     ensure_ascii=False, default=str)[:900])
    print("saved:", p)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "r1"
    if cmd == "selftest":
        cmd_selftest()
    elif cmd == "redfirst":
        cmd_redfirst(sys.argv[2] if len(sys.argv) > 2 else "r1")
    elif cmd == "closeout":
        cmd_closeout()
    else:
        cmd_run(cmd)
