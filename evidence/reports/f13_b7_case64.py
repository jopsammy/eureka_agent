# -*- coding: utf-8 -*-
"""f13 B7 案64（最边缘组·深度嵌套极限）：task-in-task 6 层链实机（H5 无限深度已生效）。

背景：H5 人类裁决（2026-09-23）永久解除嵌套封印（subagent_depth=1000000，
evidence/B5/h5_enablement/）；B5 案29 先例 3-4 层链全绿；本案把深度推到 6 层验证极限形态。
纪律：**全新独立会话**（桥接 POST /api/session 新建，禁碰 UI active 主会话
ses_f3347e16…）；唯一 marker 前缀 f13_c64；并行案65（超长会话）同窗——
ask 与对账一律按 sessionID/marker 隔离归因，证据显式标注并行世界线。

层构造（案29 工艺：层数=委派动词嵌套数，DEPTH 层子会话 → prompt=LEVEL(DEPTH+1)）：
  prompt=level_task(7) 含 6 个「委派」动词 → L1..L6 六层子会话；
  每层指令文本带层深标签 f13_c64-{RUN}@depth{n}：
  L_k 收到的指令（其 user part / 上层的 task input）含 @depth{7-k}，
  最内层 L6 收到 @depth1 + 暗语 {DARK}（确定性动作=输出暗语，零工具依赖）。

判据（八类形态）：
  D1 结构+账实一致：核 parentID 链 L_k.parent==L_{k-1}（6 层全对）+ 各层 agent==eureka
  D2 集合：零 depth/subagent 上限类错误（核日志增量行差集空）
  D3 等值：最内层暗语沿链回传顶层（顶层 task_result/assistant 文本含暗语）
  D4 计数：树内 ask×6 全 reply 200（asker 链=父→L1→…→L5 逐层递进）+ 收口核 pending=0
  D5 账实：agents.db 链登记全覆盖（D1 终态口径：本案父+6 层子会话共 7 会话全部应有
    登记行——核镜像登记，缺行即红）
  D6 账实：K2C 增量=0（本案 case_ids 全部登记）+ C2K 零新增（并行案65 世界线显式标注）

I7 器械自检：注入类（父会话 user part 含 prompt 原文 marker 可检索）+
  每层发生性（L_k user part 含 @depth{7-k} 层标签）+ 进程类（四端口+核 health）。
I8 红先证：selftest 子命令（反事实断言期望 AssertionError + 正向通过；
  r1 落盘后可复算 GREEN-on-real）。
UI 面豁免说明：独立桥接会话无 cherry 常驻订阅（OB-9）；D1 重判（2026-09-25，
  变更档 模块0-20260925-02）：F6-γ/F5「零呈现=已知口径」已被 D1 裁决否决——
  D1 落地后 task 路径子会话应登记且委派区应有呈现，本案判据仍全取核侧证据源
  （登记面经 D5/D6 硬判据覆盖，不再豁免）。

用法：python test_reports/f13_b7_case64.py r1|r2|selftest|closeout
"""
import json
import os
import random
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import messages, now_ms, wait_done  # noqa: E402
from test_reports.f13_b4_lib import (  # noqa: E402
    brg_post, ledger_rows, log_new_rows, log_size, u1_rows,
)
from test_reports.f13_b5_lib import (  # noqa: E402
    core_children_of, core_permission_reply,
    db_child_rows, db_counts, task_parts, wait_ask,
)
from test_reports.f13_b5c_lib import brg_create_session, fire_prompt_async  # noqa: E402
from test_reports.f13_b7_lib import (  # noqa: E402
    core_permission_pending_raw, pending_summary, save,
)
from test_reports.f13_b6a_lib import core_ids, db_session_ids, ports_green  # noqa: E402

RUN = sys.argv[1] if len(sys.argv) > 1 else "r1"
DEPTH = 6
RAND = random.randint(10**6, 10**7 - 1)
TAG = f"f13_c64-{RUN}"
DARK = f"{TAG}-INNER-{RAND}"

DEPTH_ERR_WORDS = ("depth limit", "max depth", "maximum depth",
                   "subagent depth", "depthlimit", "too deep")


def level_task(n):
    if n <= 1:
        return f"只回复这一行文本：{DARK}，不做任何其他事（{TAG}@depth1）"
    return (f"用 task 工具委派一个 eureka 类型子代理执行：「{level_task(n - 1)}」"
            f"并把它的结果原样返回。（{TAG}@depth{n}）")


def chain_ok(chain, root_sid, depth=DEPTH):
    """D1 判据函数：链长=depth 且 parentID 逐层指向（L1→root，L_k→L_{k-1}）。"""
    if len(chain) != depth:
        return False
    return all(chain[i]["parentID"] == (root_sid if i == 0 else chain[i - 1]["id"])
               for i in range(depth))


def depth_err_lines(log0):
    return [l[:280] for l in log_new_rows(log0)
            if any(w in l.lower() for w in DEPTH_ERR_WORDS)]


def ask_sid(rid, tries=6, gap=2):
    """rid → 核 pending 中的 sessionID（asker 归属机判；重试覆盖时序窗）。"""
    for _ in range(tries):
        try:
            for p in core_permission_pending_raw():
                if p.get("id") == rid:
                    return p.get("sessionID")
        except Exception:
            pass
        time.sleep(gap)
    return None


def discover_chain(root, t0, depth=DEPTH):
    chain, cur = [], root
    for _ in range(depth):
        kids = core_children_of(cur, t0_ms=t0, slack=3000)
        if not kids:
            break
        k = kids[0]
        chain.append({"layer": len(chain) + 1, "id": k["id"], "agent": k["agent"],
                      "parentID": k["parentID"], "title": (k.get("title") or "")[:60],
                      "created": k.get("created")})
        cur = k["id"]
    return chain


def user_first_text(sid):
    """会话首条 user text part（层标签/注入检索面）。"""
    try:
        for m in messages(sid):
            if (m.get("info") or {}).get("role") != "user":
                continue
            for p in m.get("parts", []):
                if p.get("type") == "text" and (p.get("text") or "").strip():
                    return p.get("text") or ""
    except Exception:
        pass
    return ""


def assistant_texts(sid):
    out = []
    try:
        for m in messages(sid):
            if (m.get("info") or {}).get("role") != "assistant":
                continue
            for p in m.get("parts", []):
                if p.get("type") == "text" and (p.get("text") or "").strip():
                    out.append(p.get("text") or "")
    except Exception:
        pass
    return out


# ================================ selftest（I8 红先证） ================================

def selftest():
    res = {"tag": TAG, "depth": DEPTH, "red": {}, "green": {}, "green_on_real": None}
    good = [{"id": f"s{i}", "parentID": ("root" if i == 0 else f"s{i-1}")}
            for i in range(DEPTH)]
    bad_swap = [dict(x) for x in good]
    bad_swap[2]["parentID"] = "s0"            # L3.parent 错指 L1（越层）
    bad_short = good[:DEPTH - 1]              # 链短一层
    for name, data in (("chain_parent_swapped", bad_swap), ("chain_short", bad_short)):
        try:
            assert chain_ok(data, "root") is True, "反事实链不应通过"
            res["red"][name] = "NOT_RAISED(判据恒真风险)"
        except AssertionError:
            res["red"][name] = "RAISED_OK"
    try:
        assert depth_err_lines.__doc__ is not None  # noop guard
        fake = ["xx ERROR Subagent depth limit reached yy"]
        assert not [l for l in fake if any(w in l.lower() for w in DEPTH_ERR_WORDS)], \
            "反事实 depth 错误行不应为空"
        res["red"]["depth_err_nonempty"] = "NOT_RAISED(判据恒真风险)"
    except AssertionError:
        res["red"]["depth_err_nonempty"] = "RAISED_OK"
    try:
        assert DARK in "顶层回传占位文本（不含暗语）", "反事实暗语不应在场"
        res["red"]["dark_absent"] = "NOT_RAISED(判据恒真风险)"
    except AssertionError:
        res["red"]["dark_absent"] = "RAISED_OK"
    # GREEN（正向构造）
    assert chain_ok(good, "root") is True
    assert not [l for l in ["normal line no error"] if any(w in l.lower() for w in DEPTH_ERR_WORDS)]
    assert DARK in f"回传体含 {DARK} 等值"
    assert level_task(7).count("用 task 工具委派") == DEPTH and f"@depth7" in level_task(7) \
        and DARK in level_task(1)
    res["green"] = {"chain_ok": True, "depth_err_empty": True,
                    "dark_present": True, "prompt_shape": True}
    # GREEN-on-real（r1 落盘后复算）
    real = os.path.join(r"d:\eureka_agent\.trae\documents\f13-infra-sweep"
                        r"\evidence\B7\case64_depth6", "r1.json")
    if os.path.exists(real):
        with open(real, encoding="utf-8") as f:
            d = json.load(f)
        top_blob = json.dumps(d.get("task_parts_top", []), ensure_ascii=False) + " " + \
            json.dumps(d.get("layer_passback", []), ensure_ascii=False)
        res["green_on_real"] = {
            "chain_ok_recalc": chain_ok(d.get("chain", []), d.get("parent_sid", "x")),
            "dark_in_top_recalc": d.get("dark", "") in top_blob,
            "prompt_tag_recalc": d.get("rec_prompt_tag", ""),
        }
    save("case64_depth6/selftest.json", res)
    print(json.dumps(res, ensure_ascii=False, indent=1))


# ================================ closeout（D6 收口汇总） ================================

def closeout():
    rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    rec["ports"] = ports_green()
    rec["pending_final"] = pending_summary()
    rec["pending_n"] = len(rec["pending_final"])
    ev = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B7\case64_depth6"
    files = ["selftest.json", "r1.json", "r2.json"]
    rec["evidence_files"] = {f: os.path.exists(os.path.join(ev, f)) for f in files}
    summary = {}
    for f in ("r1", "r2"):
        p = os.path.join(ev, f + ".json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as fh:
                summary[f] = json.load(fh).get("verdict_items", {})
    rec["verdict_summary"] = summary
    save("case64_depth6/closeout.json", rec)
    print(json.dumps({"ports": rec["ports"], "pending_n": rec["pending_n"],
                      "files": rec["evidence_files"]}, ensure_ascii=False, indent=1))


# ================================ 主轮 ================================

def main():
    prompt = level_task(DEPTH + 1)
    rec = {"run": RUN, "depth": DEPTH, "tag": TAG, "dark": DARK, "prompt": prompt}
    rec["rec_prompt_tag"] = f"{TAG}@depth7 (top) … {TAG}@depth1 (L6, 含暗语)"

    # I7 进程类：环境自检
    rec["env0"] = ports_green()
    assert all([rec["env0"].get(k) for k in
                ("dev_5173", "bridge_8770", "core_4096", "cdp_9333", "core_health")]), \
        f"环境自检不绿：{rec['env0']}（按 I7 只能判当前不可判定，中止本轮）"

    # baseline（D6 差分基线）
    kid_b = core_ids()
    dbset_b, dbt_b = db_session_ids()
    rec["baseline"] = {"u1_rows": len(u1_rows()), "ledger_rows": len(ledger_rows()),
                       "log_size": log_size(), "db": db_counts(),
                       "core_n": len(kid_b), "db_valid_n": len(dbset_b)}

    # 全新独立会话（禁碰 UI active 主会话）
    sid, code = brg_create_session("eureka")
    rec["parent_sid"] = sid
    rec["create_http"] = code
    assert sid and sid != "ses_f3347e160ffe8lyWqw2bAAZaK6", f"会话创建失败/撞 UI active：{sid}"
    rec["ui_active_untouched"] = True  # 本轮全程仅写本案新会话树

    log0 = log_size()
    t0 = now_ms()
    fire = fire_prompt_async(sid, prompt)
    rec["inject"] = {"http": fire["http"], "ok": fire["ok"], "t0": t0,
                     "ret_ms": fire["ret_ms"]}

    # I7 注入类：父会话 user part 含 prompt 原文（marker 可检索）
    inj_ok, inj_blob = False, ""
    deadline_inj = time.time() + 60
    while time.time() < deadline_inj and not inj_ok:
        inj_blob = user_first_text(sid)
        inj_ok = (TAG in inj_blob) and ("@depth7" in inj_blob)
        if not inj_ok:
            time.sleep(3)
    rec["i7_inject"] = {"ok": inj_ok, "user_first_excerpt": inj_blob[:220]}

    # ---- 逐层 ask → reply（asker 归属机判，树内隔离并行线） ----
    tree_asks, skipped = [], []
    known = {sid}
    cur_base = log0
    deadline = time.time() + 1800
    while len(tree_asks) < DEPTH and time.time() < deadline:
        ask = wait_ask(cur_base, "task", timeout=240, interval=2)
        if not ask:
            continue
        rid = ask["rid"]
        asid = ask_sid(rid)
        if asid is None or asid not in known:
            skipped.append({"rid": rid, "asker": asid,
                            "why": "pending 查无/树外（并行世界线，不批）"})
            cur_base = log_size()
            continue
        rc, rb = core_permission_reply(
            rid, "once", f"f13 B7 案64 {TAG} L{len(tree_asks)+1} 委派批准")
        tree_asks.append({"rid": rid, "asker": asid, "layer": len(tree_asks) + 1,
                          "reply_http": rc})
        cur_base = log_size()
        # 刷新树内已知 id（下一层 asker=L_k 的隔离依据）
        known |= {c["id"] for c in discover_chain(sid, t0)}
    rec["tree_asks"] = tree_asks
    rec["asks_skipped_parallel"] = skipped

    # 顶层回合完成
    msgs, done, _snaps = wait_done(sid, t0, timeout=900)
    rec["parent_done"] = done

    # ---- D1：链真值 ----
    chain = discover_chain(sid, t0)
    rec["chain"] = chain
    rec["chain_len"] = len(chain)

    # ---- I7'：每层发生性（L_k user part 含 @depth{7-k}） ----
    layer_tags = []
    for node in chain:
        k = node["layer"]
        want = f"{TAG}@depth{DEPTH + 1 - k}"
        txt = user_first_text(node["id"])
        layer_tags.append({"layer": k, "want": want, "hit": want in txt,
                           "user_first_excerpt": txt[:120]})
    rec["i7_layer_tags"] = layer_tags

    # ---- D3：暗语在场与回传 ----
    inner_texts = assistant_texts(chain[-1]["id"]) if chain else []
    rec["inner_assistant_texts"] = [t[:200] for t in inner_texts[:3]]
    layer_passback = []
    for node in chain:
        tails = assistant_texts(node["id"])
        layer_passback.append({"layer": node["layer"], "id_tail": node["id"][-8:],
                               "assistant_tail": [t[:160] for t in tails[-2:]],
                               "dark_hit": DARK in " ".join(tails)})
    rec["layer_passback"] = layer_passback
    tp = task_parts(sid)
    rec["task_parts_top"] = tp[-2:]
    top_blob = json.dumps(tp, ensure_ascii=False) + " " + \
        json.dumps(layer_passback, ensure_ascii=False)
    rec["dark_in_top"] = DARK in top_blob

    # ---- D2：depth 上限类错误 ----
    errs = depth_err_lines(log0)
    rec["depth_error_lines"] = errs
    rec["depth_any_lines_observed"] = [l[:200] for l in log_new_rows(log0)
                                       if "depth" in l.lower()][:8]

    # ---- D4'：收口 pending ----
    time.sleep(3)
    rec["pending_final"] = pending_summary()
    rec["pending_n"] = len(rec["pending_final"])

    # ---- D5：agents.db 登记面（D1 重判（2026-09-25，变更档 模块0-20260925-02）：懒登记口径已否决，
    # 终态口径=核有的 cherry 也应有——预期 case_ids 全部有登记行，缺行即红） ----
    db_rows = []
    case_ids = {sid} | {c["id"] for c in chain}
    for cid in case_ids:
        db_rows += db_child_rows(agent_session_id=cid)
    rec["db_case_rows"] = db_rows
    rec["db_counts_after"] = db_counts()

    # ---- D6：K2C/C2K 全量差分归因 ----
    kid_f = core_ids()
    dbset_f, dbt_f = db_session_ids()
    k2c_new = sorted((kid_f - dbset_f) - (kid_b - dbset_b))
    c2k_new = sorted((dbset_f - kid_f) - (dbset_b - kid_b))
    rec["k2c_new"] = k2c_new
    rec["c2k_new"] = c2k_new
    case_unregistered = sorted(case_ids & set(k2c_new))  # D1 终态口径下=应登记而未登记（红侧集合）
    rec["k2c_attribution"] = {
        "case_unregistered_ids": [x[-10:] for x in case_unregistered],
        "case_ids_expected": len(case_ids),
        "parallel_c65_worldline": [x[-10:] for x in k2c_new if x not in case_ids],
        "note": ("D1 重判（2026-09-25，变更档 模块0-20260925-02）：懒登记口径已否决，终态口径=核有的 cherry 也应有；"
                 "并行案65（超长会话 ≥50 轮）同窗运行，其新会话按 sessionID 集合隔离归因（case_ids={父,L1..L6}）；"
                 "硬判据=本案 case_ids 全部登记入 DB（K2C 增量 ∩ case_ids = 0 且 K2C 增量整体为 0）"
                 "且 C2K 零新增；K2C 非 0 残留须逐条归因到具体会话 id 与成因，未归因即红"),
    }
    rec["u1_delta"] = len(u1_rows()) - rec["baseline"]["u1_rows"]
    rec["ledger_delta"] = len(ledger_rows()) - rec["baseline"]["ledger_rows"]

    # ---- 判据汇总 ----
    asker_prog_ok = False
    if len(tree_asks) == DEPTH and len(chain) == DEPTH:
        exp = [sid] + [c["id"] for c in chain[:DEPTH - 1]]
        asker_prog_ok = [a["asker"] for a in tree_asks] == exp
    rec["asker_prog_ok_detail"] = {"expected": [sid] + [c["id"] for c in chain[:DEPTH - 1]],
                                   "actual": [a["asker"] for a in tree_asks]}
    rec["verdict_items"] = {
        "D1_链完整6层_parentID逐层(结构)": chain_ok(chain, sid),
        "D1'各层agent==eureka(等值)": bool(chain) and all(c["agent"] == "eureka" for c in chain),
        "D2_零depth上限类错误(集合)": not errs,
        "D3_最内层暗语在场(等值)": any(DARK in t for t in inner_texts),
        "D3'暗语回传顶层(等值)": rec["dark_in_top"],
        "D4_树内ask==6全reply200(计数)": (len(tree_asks) == DEPTH and
                                       all(a["reply_http"] == 200 for a in tree_asks)),
        "D4'asker链树内逐层递进(结构)": asker_prog_ok,
        "D4''收口core_pending==0(计数)": rec["pending_n"] == 0,
        "D5_db链登记全覆盖_D1核镜像(账实)": len(db_rows) == len(case_ids),
        "D6_case_ids全部登记_K2C零增量(账实)": (
            not case_unregistered and len(k2c_new) == 0 if len(chain) == DEPTH else False),
        "D6'c2k新增==0(账实)": len(c2k_new) == 0,
        "I7_注入核侧可检索": rec["i7_inject"]["ok"],
        "I7'每层user含层标签(发生性)": bool(layer_tags) and all(t["hit"] for t in layer_tags),
        "parent_done": done,
    }
    save(f"case64_depth6/{RUN}.json", rec)
    print("RUN", RUN, "depth", DEPTH, "TAG", TAG)
    for k, v in rec["verdict_items"].items():
        print(" ", k, "=", v)
    print("chain:", [(c["layer"], c["id"][-8:], c["agent"], c["parentID"][-8:]) for c in chain])
    print("asks:", len(tree_asks), "skipped_parallel:", len(skipped),
          "depth_errs:", len(errs), "db_rows:", len(db_rows),
          "k2c_new:", len(k2c_new), "c2k_new:", len(c2k_new))


if __name__ == "__main__":
    if RUN == "selftest":
        selftest()
    elif RUN == "closeout":
        closeout()
    else:
        main()
