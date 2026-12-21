# -*- coding: utf-8 -*-
"""f13 B7 案65（最边缘组·超长会话 ≥50 轮终态，D-B7-2 缺口回填，CS-01 × K5 · 域D5）。

先例：B3 案10（20 轮，核 20+20 + marker 等值 20/20 + UI⊆核 2/2 已闭合）——本案推到
≥50 轮 + 第 51 轮终态探测轮。checklist 口径：超长会话 = 案10 计数层已闭合 + ≥50 轮
终态由 B7 回填（本案）。

世界线纪律：全新独立核会话（桥接 POST /api/session 新建，agent=eureka——OB-8 提示词
驱动一律桥接 prompt 通路，与产品 sendKernelPrompt 同端点同 payload 形态）；唯一
marker 前缀 f13_c65；禁碰 UI active 会话 ses_f3347e160ffe8lyWqw2bAAZaK6；并行案64
（深度嵌套 ≥6 层，f13_c64 世界线）同窗运行——对账按 marker/标题隔离归因。

判据（八类形态）：
  L1 计数——核 50 轮窗 user==50 且 assistant==50（+探测轮后 51/51；messages API）；
  L2 等值——50 个 marker 全部在场（核 assistant part 流 join 50/50，R{N} 逐个命中）；
  L3 UI⊆核——数据路径层（桥接 GET /api/session/:sid/message = UI 历史召回投影同源
     端点，EurekaAgentService.fetchKernelSessionMessages:1753 经桥接消费）51/51 等值；
     DOM 层（D1 重判 2026-09-25，变更档 模块0-20260925-02：懒登记口径已否决）=
     桥建会话经 D1 核镜像应登记入 agents.db；UI 侧栏经来源默认过滤仅显示用户面，
     故侧栏缺席属设计内，但 DB 无登记行 = 红（「不判红」豁免条款已删除）；
     首屏外=AGENT_PAGE_SIZE 分页设计内；
  L4 压缩双侧判据（陷阱 8：「压缩」≠「裁剪」）——50 短轮预期不触发压缩；「无压缩
     迹象」结论附观测面：part_type_hist 无 compaction 类 part + 消息零 "compacted"
     剪枝标记 + 核日志窗零 compact/summar 行 + 计数连续无断层（102 恰无折叠）；
     若观测到压缩迹象 → 须双侧证据（未压缩需高+真溢出）方下结论；
  L5 会话终态健康——第 51 轮探测轮正常完成（marker 命中 + busy 释放，长会话不悬挂）；
  L6 收口对账——core pending=0（本案会话）、gate unlocked（busy 归因隔离并行案64）、
     K2C/C2C 差分全归因（证据显式标注并行世界线）。

三值：全绿=成立；任一核侧判据红=不成立（红归因分叉：器械 vs 产品——产品缺陷走
popper-sword-coding 六步 + rules-6 变更档 + ledger D-B7-B 顺延）；场景失效（注入
丢失/回合未完成经 rescue 仍失败）=该轮次无效重跑不计数（红侧证据保留）。

用法：
  python test_reports/f13_b7_case65.py r1|r2
  python test_reports/f13_b7_case65.py redfirst r1|r2
  python test_reports/f13_b7_case65.py closeout
"""
import json
import os
import re
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import messages, new_msgs, now_ms, sessions, wait_done  # noqa: E402
from test_reports.f13_b4_lib import LOG, brg_get, brg_post, log_new_rows, log_size  # noqa: E402
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b6a_lib import (  # noqa: E402
    core_ids, db_session_ids, ports_green,
)
from test_reports.f13_b7_lib import save  # noqa: E402

N_ROUNDS = 50
MARK = "f13_c65-R%d-done"
PROBE_N = 51
PROBE_MARK = "f13_c65-R51-probe"
MARK_RES = re.compile(r"f13_c65-[A-Za-z0-9_\-]+")
WS_ROOT = "d:/eureka_agent"
UI_ACTIVE_FORBIDDEN = "ses_f3347e160ffe8lyWqw2bAAZaK6"  # 禁碰（并行世界线纪律）
EV_DIR = "case65_long50"


def prompt_text(n):
    if n == PROBE_N:
        return ("这是第51轮（终态探测轮）。请只回复这一行：" + PROBE_MARK)
    return "这是第%d轮。请只回复这一行：%s" % (n, MARK % n)


def round_marker(n):
    return PROBE_MARK if n == PROBE_N else MARK % n


# ---------- 会话/消息面 ----------

def create_session_bridge():
    code, body = brg_post("/api/session", {"agent": "eureka"}, timeout=30)
    sid = None
    if isinstance(body, dict):
        d = body.get("data") if isinstance(body.get("data"), dict) else body
        sid = d.get("id")
    return code, sid, body


def send_round(sid, text, timeout=300):
    """桥接 prompt 注入一轮并轮询核侧完成。返回 {http, done, dt_s, snaps_n}。"""
    t_inj = now_ms()
    code, body = brg_post(f"/api/session/{sid}/prompt",
                          {"prompt": {"text": text}, "agent": "eureka"}, timeout=60)
    _msgs, done, _snaps = wait_done(sid, t_inj, timeout=timeout)
    return {"http": code, "done": done, "dt_s": round((now_ms() - t_inj) / 1000, 1)}


def asst_user_joins(msgs):
    asst, user = [], []
    for m in msgs:
        blob = "".join(p.get("text", "") for p in m.get("parts", []) if p.get("type") == "text")
        (asst if m["info"].get("role") == "assistant" else
         user if m["info"].get("role") == "user" else []).append(blob)
    return "\n".join(asst), "\n".join(user)


def part_type_hist(msgs):
    hist = {}
    for m in msgs:
        for p in m.get("parts", []):
            hist[p.get("type")] = hist.get(p.get("type"), 0) + 1
    return hist


# ---------- 投影端点（L3 数据路径层 = UI 历史召回同源） ----------

def projection_fetch(sid):
    code, body = brg_get(f"/api/session/{sid}/message", timeout=60)
    proj = (body or {}).get("data") if isinstance(body, dict) else None
    rows = proj if isinstance(proj, list) else []
    user_join = "\n".join(str(r.get("content") or "") for r in rows if r.get("type") == "user")
    asst_join = "\n".join(str(r.get("content") or "") for r in rows if r.get("type") == "assistant")
    return {"http": code, "n": len(rows),
            "user_join_len": len(user_join), "asst_join_len": len(asst_join),
            "_user_join": user_join, "_asst_join": asst_join}


# ---------- UI 侧栏结构性探针（只读 + 路由还原） ----------

SIDEBAR_PROBE = r"""
(() => {
  const body = document.body.innerText || '';
  return JSON.stringify({href: location.href,
    c65_hits: (body.match(/f13_c65/g) || []).length,
    c64_hits: (body.match(/f13_c64/g) || []).length,
    bodyLen: body.length});
})()"""


def ui_sidebar_probe():
    try:
        before = str(cdp_eval_sync("location.href"))
    except Exception as e:
        return {"err": "cdp_unreachable: %s" % str(e)[:100]}
    navigated = False
    if "#/agents" not in before:
        try:
            cdp_eval_sync("location.hash = '#/agents'")
            navigated = True
            time.sleep(4)
        except Exception as e:
            return {"err": "nav_failed: %s" % str(e)[:100], "href_before": before}
    try:
        raw = cdp_eval_sync(SIDEBAR_PROBE)
        snap = json.loads(raw) if isinstance(raw, str) else {"raw": str(raw)[:200]}
    except Exception as e:
        snap = {"err": str(e)[:120]}
    if navigated:
        try:
            orig_hash = ("#" + before.split("#", 1)[1]) if "#" in before else "/"
            cdp_eval_sync("location.hash = %s" % json.dumps(orig_hash))
        except Exception:
            pass
    snap["href_before"] = before
    snap["navigated_for_probe"] = navigated
    # D1 重判（2026-09-25，变更档 模块0-20260925-02）：懒登记口径已否决，终态口径=核有的 cherry 也应有
    snap["note"] = ("agents 页侧栏数据源=agents.db sessions 表（useSessions→EurekaAgentService），"
                    "D1 终态口径：桥建核会话应经核镜像登记入 DB——DB 无登记行即红（懒登记「不判红」"
                    "豁免已删除）；侧栏缺席=来源默认过滤（仅显示用户面）设计内，不构成登记豁免；"
                    "DOM 面先例=B3 案10（20 轮 UI 世界线已闭合）")
    return snap


# ---------- L6：busy / gate / pending / 三方差分 ----------

def busy_table():
    try:
        code, body = brg_get("/api/session/status", timeout=10)
        data = (body or {}).get("data") if isinstance(body, dict) else None
        return {"http": code, "ids": data if isinstance(data, list) else [],
                "shape": "id_list"}
    except Exception as e:
        return {"http": None, "ids": [], "err": str(e)[:120]}


GATE_FRESH = r"""
(async (root) => {
  try {
    const r = await window.api.idePanel.getGateState(root);
    return JSON.stringify({ok: true, locked: r.locked, reason: r.reason});
  } catch (e) {
    return JSON.stringify({ok: false, err: String((e && e.message) || e).slice(0, 200)});
  }
})"""


def gate_fresh(root=WS_ROOT):
    try:
        return json.loads(cdp_eval_sync("(%s)(%s)" % (GATE_FRESH, json.dumps(root))))
    except Exception as e:
        return {"ok": False, "err": str(e)[:150]}


def session_title_map():
    try:
        return {s.get("id"): {"title": (s.get("title") or "")[:70], "agent": s.get("agent"),
                              "parentID": s.get("parentID"),
                              "updated": (s.get("time") or {}).get("updated")}
                for s in sessions()}
    except Exception as e:
        return {"__err": str(e)[:120]}


def core_pending_raw():
    import urllib.request
    from test_reports.f13_b3_lib import CORE
    return json.loads(urllib.request.urlopen(f"{CORE}/permission", timeout=10).read())


def ksets():
    kid = core_ids()
    dbset, db_total = db_session_ids()
    if not isinstance(kid, set):
        return {"err": "core_ids failed"}
    return {"k2c": sorted(kid - dbset), "c2k": sorted(dbset - kid),
            "core_n": len(kid), "db_valid_n": len(dbset), "db_total_rows": db_total}


def poll_terminal(sid, timeout=150, interval=6):
    """终态轮询：本案 sid 退出 busy + gate unlocked（或 locked 全归因并行）。"""
    t0 = time.time()
    trail = []
    while time.time() - t0 < timeout:
        b = busy_table()
        g = gate_fresh()
        mine_busy = sid in b.get("ids", [])
        rec = {"t": round(time.time() - t0, 1), "busy_n": len(b.get("ids", [])),
               "mine_busy": mine_busy, "gate_locked": (g or {}).get("locked"),
               "busy_ids": b.get("ids", [])[:8]}
        trail.append(rec)
        if (not mine_busy) and (g or {}).get("locked") is False:
            return {"terminal": True, "elapsed_s": rec["t"], "trail": trail[-4:],
                    "busy_final": b.get("ids", []), "gate_final": g}
        time.sleep(interval)
    b = busy_table()
    g = gate_fresh()
    titles = session_title_map()
    attr = []
    for bid in b.get("ids", []):
        t = titles.get(bid) or {}
        attr.append({"id": bid, "title": t.get("title"), "agent": t.get("agent")})
    return {"terminal": False, "elapsed_s": round(time.time() - t0, 1), "trail": trail[-4:],
            "busy_final": b.get("ids", []), "gate_final": g, "busy_attributed": attr}


# ---------- 主流程 ----------

def cmd_run(run):
    rnd_note = time.strftime("%Y-%m-%d %H:%M:%S")
    ev = {"case": "case65_long50", "run": run, "ts_start": rnd_note,
          "n_rounds": N_ROUNDS, "probe_round": PROBE_N,
          "design": ("桥接新建独立核会话 → 50 轮 marker 问答（轮间 wait_done 轮询）→ "
                     "第 51 轮终态探测轮 → L1-L6 全链对账；OB-8 桥接 prompt 通路；"
                     "marker 前缀 f13_c65；禁碰 UI active 会话"),
          "forbidden_ui_session_untouched": UI_ACTIVE_FORBIDDEN}
    # ---- t0 自检（I7 进程类：四端口+核 health） ----
    ev["t0_ports"] = ports_green()
    if not all(ev["t0_ports"].values()):
        ev["verdict"] = "场景失效（t0 端口自检未全绿，重跑不计数）"
        save(f"{EV_DIR}/{run}.json", ev); print(ev["verdict"]); return
    ev["t0_ksets"] = ksets()
    ev["t0_log_size"] = log_size()
    ev["t0_pending_n"] = len(core_pending_raw())
    t0 = now_ms()
    ev["t0"] = t0

    # ---- 新建独立会话 ----
    code, sid, body = create_session_bridge()
    ev["create_session"] = {"http": code, "sid": sid,
                            "body_head": str(body)[:160]}
    if code != 200 or not sid:
        ev["verdict"] = "场景失效（桥接建会话失败 http=%s）" % code
        save(f"{EV_DIR}/{run}.json", ev); print(ev["verdict"]); return
    if sid == UI_ACTIVE_FORBIDDEN:
        ev["verdict"] = "场景失效（撞禁碰会话——理论不可达，防御性检查）"
        save(f"{EV_DIR}/{run}.json", ev); print(ev["verdict"]); return
    ev["sid"] = sid
    print("session:", sid, flush=True)

    # ---- 50 + 1 轮（每轮：桥接注入 → 核侧轮询 done；失败 rescue 重发一次） ----
    rounds, rescues = [], []
    fail_round = None
    for n in range(1, N_ROUNDS + 2):
        text = prompt_text(n)
        r = send_round(sid, text)
        rec = {"n": n, "http": r["http"], "done": r["done"], "dt_s": r["dt_s"]}
        if not (r["http"] == 200 and r["done"]):
            time.sleep(5)
            r2 = send_round(sid, text)
            rec["rescue"] = {"http": r2["http"], "done": r2["done"], "dt_s": r2["dt_s"]}
            rescues.append(n)
            rec["http"], rec["done"], rec["dt_s"] = r2["http"], r2["done"], r2["dt_s"]
        rounds.append(rec)
        print("  round %d/51 done=%s %.1fs%s" % (n, rec["done"], rec["dt_s"],
                                                 " [rescued]" if "rescue" in rec else ""), flush=True)
        # 即时落盘（进程中断可续读）
        ev["rounds"] = rounds
        ev["rounds_done_n"] = sum(1 for x in rounds if x.get("done"))
        save(f"{EV_DIR}/{run}.json", ev)
        if not rec["done"]:
            fail_round = n
            break
        time.sleep(1.5)
    ev["rescue_rounds"] = rescues
    if fail_round is not None or ev["rounds_done_n"] != N_ROUNDS + 1:
        ev["verdict"] = ("场景失效（轮%d 经 rescue 仍未完成，完成 %d/51，重跑不计数；红侧证据保留）"
                         % (fail_round or -1, ev["rounds_done_n"]))
        save(f"{EV_DIR}/{run}.json", ev); print(ev["verdict"]); return

    # ---- 核侧终值 ----
    msgs = messages(sid)
    m0 = new_msgs(msgs, t0 - 60000)  # 会话为本案新建——全部消息均属本案
    n_user = sum(1 for m in m0 if m["info"].get("role") == "user")
    n_asst = sum(1 for m in m0 if m["info"].get("role") == "assistant")
    asst_join, user_join = asst_user_joins(m0)
    mark_hits = [n for n in range(1, N_ROUNDS + 1) if (MARK % n) in asst_join]
    probe_hit = PROBE_MARK in asst_join
    user_prompt_hits = [n for n in range(1, N_ROUNDS + 1) if (MARK % n) in user_join]
    hist = part_type_hist(m0)
    raw_json = json.dumps(msgs, ensure_ascii=False)
    log_rows = log_new_rows(ev["t0_log_size"])
    log_compact_hits = [l[:200] for l in log_rows
                        if re.search(r"compact|summar", l, re.I)][:12]
    log_sid_lines = sum(1 for l in log_rows if sid in l)

    a = ev["asserts"] = {
        # L1 计数（总口径 51/51 含探测轮；50 轮窗口径 50/50）
        "L1_user_eq_50": n_user == N_ROUNDS + 1, "L1_asst_eq_50": n_asst == N_ROUNDS + 1,
        "L1_user_50window_eq_50": len(user_prompt_hits) == N_ROUNDS,
        "L1_probe_user_present": PROBE_MARK in user_join,
        "L1_counts": {"user": n_user, "asst": n_asst, "msgs_total": len(msgs),
                      "msgs_this_run": len(m0)},
        # L2 等值
        "L2_mark_hits_n": len(mark_hits),
        "L2_mark_miss": [n for n in range(1, N_ROUNDS + 1) if n not in mark_hits],
        # L5 终态健康
        "L5_probe_done": rounds[-1].get("done") is True,
        "L5_probe_marker_hit": probe_hit,
        # L4 压缩观测面（无压缩迹象的四侧证据）
        "L4_part_type_hist": hist,
        "L4_compaction_part_n": hist.get("compaction", 0),
        "L4_compacted_flag_n": raw_json.count('"compacted"'),
        "L4_log_compact_hits_n": len(log_compact_hits),
        "L4_log_compact_hits_sample": log_compact_hits[:3],
        "L4_log_window_lines": len(log_rows), "L4_log_sid_lines": log_sid_lines,
        "L4_continuity_no_fold": (n_user + n_asst == 2 * (N_ROUNDS + 1)
                                  and len(msgs) == 2 * (N_ROUNDS + 1)),
        # I7 器械自检（注入类：注入内容核侧可检索）
        "I7_user_prompt_hits_n": len(user_prompt_hits),
    }
    a["L1_ok"] = (a["L1_user_eq_50"] and a["L1_asst_eq_50"]
                  and a["L1_user_50window_eq_50"] and a["L1_probe_user_present"])
    a["L2_ok"] = a["L2_mark_hits_n"] == N_ROUNDS
    a["L4_no_compaction_signs"] = (a["L4_compaction_part_n"] == 0
                                    and a["L4_compacted_flag_n"] == 0
                                    and a["L4_log_compact_hits_n"] == 0
                                    and a["L4_continuity_no_fold"])
    a["L5_ok"] = a["L5_probe_done"] and a["L5_probe_marker_hit"]
    a["I7_inject_verified"] = a["I7_user_prompt_hits_n"] == N_ROUNDS

    # ---- L3：投影端点（数据路径层）+ UI 侧栏结构性探针 ----
    proj = projection_fetch(sid)
    proj_user_hits = [n for n in range(1, N_ROUNDS + 1) if (MARK % n) in proj["_user_join"]]
    proj_asst_hits = [n for n in range(1, N_ROUNDS + 1) if (MARK % n) in proj["_asst_join"]]
    proj_probe = PROBE_MARK in proj["_asst_join"]
    ev["projection"] = {"http": proj["http"], "n": proj["n"],
                        "user_join_len": proj["user_join_len"],
                        "asst_join_len": proj["asst_join_len"],
                        "user_hits_n": len(proj_user_hits),
                        "asst_hits_n": len(proj_asst_hits),
                        "probe_hit": proj_probe}
    a["L3_projection_ok"] = (proj["http"] == 200
                             and len(proj_user_hits) == N_ROUNDS
                             and len(proj_asst_hits) == N_ROUNDS and proj_probe)
    ev["ui_sidebar_probe"] = ui_sidebar_probe()
    ev["ui_sidebar_probe"]["mine_sid_in_list_expectation"] = (
        "absent（来源默认过滤=设计内）；DB 登记行应有（D1 核镜像）——未登记即红")

    # ---- L5/L6：终态（busy 释放 + gate）与 pending ----
    term = poll_terminal(sid)
    ev["terminal"] = term
    pend = core_pending_raw()
    mine_pend = [p for p in pend if p.get("sessionID") == sid]
    ev["pending"] = {"global_n": len(pend), "mine_n": len(mine_pend),
                     "parallel_attr_note": "global 非零项按 sessionID 归因（并行案64 ask 挂起属预期世界线）",
                     "global_sessions": sorted({str(p.get("sessionID")) for p in pend})[:8]}
    a["L6_pending_mine_eq_0"] = len(mine_pend) == 0
    a["L6_mine_not_busy_terminal"] = term.get("terminal") is True or (
        sid not in (term.get("busy_final") or []))
    a["L6_gate"] = {"final": term.get("gate_final"),
                    "terminal": term.get("terminal"),
                    "busy_attributed": term.get("busy_attributed"),
                    "parallel_worldline_note": "gate locked 若出现且 busy 全归因并行案64 会话 → 并行世界线，非本案红"}

    # ---- 会话登记信息（差分归因锚） ----
    tmap = session_title_map()
    ev["session_meta"] = tmap.get(sid) or {"note": "不在核 /session 100 窗内（窗推移正常）"}

    # ---- verdict ----
    l6_ok = a["L6_pending_mine_eq_0"] and a["L6_mine_not_busy_terminal"] and (
        (term.get("gate_final") or {}).get("locked") is False or term.get("terminal") is True)
    core_ok = a["L1_ok"] and a["L2_ok"] and a["L5_ok"] and a["I7_inject_verified"]
    if not core_ok:
        ev["verdict"] = ("不成立（红）：L1=%s L2=%s L5=%s I7=%s —— 见 asserts 明细"
                         % (a["L1_ok"], a["L2_ok"], a["L5_ok"], a["I7_inject_verified"]))
    elif not a["L3_projection_ok"]:
        ev["verdict"] = ("不成立（红）：L3 投影层缺口 user=%d/50 asst=%d/50 probe=%s"
                         % (len(proj_user_hits), len(proj_asst_hits), proj_probe))
    elif not l6_ok:
        ev["verdict"] = ("不成立（红）：L6 终态/pending/gate 未闭合——%s"
                         % json.dumps({"pending_mine": len(mine_pend),
                                       "gate": (term.get("gate_final") or {}).get("locked"),
                                       "busy_attr": term.get("busy_attributed")},
                                      ensure_ascii=False))
    else:
        comp = ("无压缩迹象（观测面：compaction part=%d + compacted 剪枝标记=%d + 核日志窗 "
                "compact/summar 行=%d + 计数连续 102 无折叠；陷阱 8 双侧判据——未观测到压缩"
                "迹象，无需溢出侧证据）"
                % (a["L4_compaction_part_n"], a["L4_compacted_flag_n"],
                   a["L4_log_compact_hits_n"]))
        ev["verdict"] = (
            "成立（L1 计数 51/51 含探测轮（50 轮窗 50+50）；L2 marker 等值 %d/50 + 探测轮命中；"
            "L3 投影层 51/51 等值 + DOM 层经来源默认过滤不可达（设计内）；登记判据见 closeout"
            "（D1 终态口径：K2C 应为 0，未登记即红）；"
            "L4 %s；L5 探测轮正常完成不悬挂；L6 pending=0/gate unlocked/K2C 差分归因见 closeout）"
            % (a["L2_mark_hits_n"], comp))
    save(f"{EV_DIR}/{run}.json", ev)
    print("kernel: user=%d asst=%d mark_hits=%d/50 probe=%s compaction_signs=%s"
          % (n_user, n_asst, a["L2_mark_hits_n"], probe_hit, not a["L4_no_compaction_signs"]))
    print("projection: user=%d/50 asst=%d/50 | terminal=%s pending_mine=%d gate_locked=%s"
          % (len(proj_user_hits), len(proj_asst_hits), term.get("terminal"),
             len(mine_pend), (term.get("gate_final") or {}).get("locked")))
    print("verdict:", ev["verdict"])


# ---------- 红先证（I8） ----------

def _expect_assert(fn):
    try:
        fn()
        return {"assertion_error_raised": False}
    except AssertionError as e:
        return {"assertion_error_raised": True, "msg": str(e)[:160]}


def cmd_redfirst(run):
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                        ".trae", "documents", "f13-infra-sweep", "evidence", "B7",
                        EV_DIR, "%s.json" % run)
    with open(path, encoding="utf-8") as f:
        ev = json.load(f)
    sid = ev.get("sid")
    msgs = messages(sid)
    asst_join, user_join = asst_user_joins(msgs)
    n_user = sum(1 for m in msgs if m["info"].get("role") == "user")

    def assert_markers_in(join, marks):
        missing = [m for m in marks if m not in join]
        assert not missing, "markers missing: %s" % missing[:5]

    # RED（反事实断言，期望 AssertionError）
    red1 = _expect_assert(lambda: assert_markers_in(asst_join, ["f13_c65-R99-done"]))
    red2 = _expect_assert(lambda: assert_nuser(n_user))
    # GREEN（正向断言，期望通过）
    green_marks = [MARK % n for n in range(1, N_ROUNDS + 1)] + [PROBE_MARK]
    green = _expect_assert(lambda: assert_markers_in(asst_join, green_marks))
    out = {"case": "case65_long50_redfirst", "run": run, "sid": sid,
           "red1_fake_marker_R99": red1, "red2_wrong_user_count_49": red2,
           "green_all_51_markers": green,
           "note": ("I8：RED=反事实（不存在的 R99 marker / 错误计数 49）期望 AssertionError；"
                    "GREEN=51 个真 marker 全中期望通过；两者同时成立方判判据非恒真")}
    red_ok = red1["assertion_error_raised"] and red2["assertion_error_raised"]
    green_ok = not green["assertion_error_raised"]
    out["verdict"] = ("判据非恒真成立（RED 2/2 起 AssertionError + GREEN 通过）"
                      if red_ok and green_ok else
                      "红先证失败（判据恒真嫌疑——禁止用于判绿）")
    p = save(f"{EV_DIR}/redfirst_{run}.json", out)
    print(json.dumps({k: out[k] for k in ("red1_fake_marker_R99", "red2_wrong_user_count_49",
                                          "green_all_51_markers")}, ensure_ascii=False))
    print("verdict:", out["verdict"], "saved:", p)


def assert_nuser(n):
    assert n == 49, "n_user=%d != 49" % n


# ---------- 收口对账 ----------

def cmd_closeout():
    base = None
    for run in ("r1", "r2"):
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                            ".trae", "documents", "f13-infra-sweep", "evidence", "B7",
                            EV_DIR, "%s.json" % run)
        with open(path, encoding="utf-8") as f:
            ev = json.load(f)
        if ev.get("t0_ksets") and base is None:
            base = ev["t0_ksets"]
    fin = ksets()
    tmap = session_title_map()
    new_k2c = sorted(set(fin.get("k2c", [])) - set((base or {}).get("k2c", [])))
    new_c2k = sorted(set(fin.get("c2k", [])) - set((base or {}).get("c2k", [])))
    attr = []
    for sid in new_k2c:
        t = tmap.get(sid) or {}
        title = str(t.get("title") or "")
        if "f13_c65" in title or sid in _case65_sids():
            who = "本案65（f13_c65 世界线）"
        elif "f13_c6" in title or "嵌套" in title:
            who = "并行案64 世界线（f13_c64 深度嵌套）"
        elif t.get("agent") in ("homura",) or "health" in title.lower():
            who = "探活/Homura 子会话"
        else:
            who = "未归类（待主线程复核）"
        attr.append({"id": sid, "title": title[:70], "agent": t.get("agent"),
                     "parentID": t.get("parentID"), "attributed": who})
    runs = {}
    for run in ("r1", "r2"):
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                            ".trae", "documents", "f13-infra-sweep", "evidence", "B7",
                            EV_DIR, "%s.json" % run)
        with open(path, encoding="utf-8") as f:
            ev = json.load(f)
        runs[run] = {"sid": ev.get("sid"), "verdict": ev.get("verdict"),
                     "rounds_done": ev.get("rounds_done_n"),
                     "rescue_rounds": ev.get("rescue_rounds"),
                     "asserts_ok": {k: ev.get("asserts", {}).get(k) for k in
                                    ("L1_ok", "L2_ok", "L3_projection_ok",
                                     "L4_no_compaction_signs", "L5_ok")}}
    pend = core_pending_raw()
    term_like = poll_terminal(_case65_sids()[0] if _case65_sids() else "", timeout=30)
    out = {"case": "case65_long50_closeout", "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
           "runs": runs,
           "recon": {"t0_base_k2c_n": len((base or {}).get("k2c", [])),
                     "t0_base_c2k_n": len((base or {}).get("c2k", [])),
                     "final": {k: fin.get(k) for k in ("core_n", "db_valid_n", "db_total_rows")},
                     "final_k2c_n": len(fin.get("k2c", [])),
                     "final_c2k_n": len(fin.get("c2k", [])),
                     "new_k2c_n": len(new_k2c), "new_c2k_n": len(new_c2k),
                     "new_k2c_attributed": attr,
                     "new_c2k": new_c2k[:10]},
           "pending_final": {"global_n": len(pend),
                             "sessions": sorted({str(p.get("sessionID")) for p in pend})[:8]},
           "gate_busy_final": term_like,
           "parallel_worldline": {
               "case64_deepnest": ("并行同窗（f13_c64 marker/嵌套 task 子会话；D1 终态口径下亦应登记，"
                                   "入 K2C 即须逐条归因，不再属预期放行）"),
               "ui_active_session": "ses_f3347e160ffe8lyWqw2bAAZaK6 全程未触碰（禁碰纪律）"},
           "d1_note": ("D1 重判（2026-09-25，变更档 模块0-20260925-02）：懒登记口径已否决，"
                       "终态口径=核有的 cherry 也应有——new_k2c 应为 0；非 0 逐条归因到具体会话 id "
                       "与成因，未归因即红"),
           "unattributed_left": [x for x in attr if x["attributed"].startswith("未归类")]}
    # D1 硬判据：new_k2c 应为 0（核镜像全覆盖）；非 0 即红（归因明细仅作红侧证据，不构成放行）
    out["recon_ok"] = (out["recon"]["new_k2c_n"] == 0) and out["recon"]["new_c2k_n"] == 0
    p = save(f"{EV_DIR}/closeout.json", out)
    print(json.dumps({"runs": {k: v["verdict"] for k, v in runs.items()},
                      "new_k2c_n": len(new_k2c), "unattributed": len(out["unattributed_left"]),
                      "new_c2k_n": out["recon"]["new_c2k_n"], "recon_ok": out["recon_ok"]},
                     ensure_ascii=False, indent=1))
    print("saved:", p)


def _case65_sids():
    out = []
    for run in ("r1", "r2"):
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                            ".trae", "documents", "f13-infra-sweep", "evidence", "B7",
                            EV_DIR, "%s.json" % run)
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                out.append(json.load(f).get("sid"))
    return [s for s in out if s]


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "r1"
    if cmd == "redfirst":
        cmd_redfirst(sys.argv[2] if len(sys.argv) > 2 else "r1")
    elif cmd == "closeout":
        cmd_closeout()
    else:
        cmd_run(cmd)
