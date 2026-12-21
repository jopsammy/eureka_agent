# -*- coding: utf-8 -*-
"""f13 T7.5 / D9 绿侧活测：真并行（background）双子代理三面机判（变更档步骤4）。

面①并发性：双子会话 run 区间 [created, final_updated] 交集非空（区间/单调性形态）
           + 并发推进活采样（相邻轮询两子 updated 同时前进）
           + 父回合不被阻塞（父 done 时刻 < 最后子会话终态时刻）
面②门控锁：并行执行窗内 fresh getGateState + busy 端点采样
           （现行形态：task 子会话未登记→预期 fail-open，按 tasks.md §四-14 标注
            「现行形态判据 · D1 落地后预期值将变」，命中归 B8 不另立项）
面③呈现不膨胀/不串扰：Dexie sessions 差分 + 委派区 DOM 差分（现行形态：F6-γ 零结构化
           呈现为已知缺陷归 B8）+ 治理 pending 终态清零。

红侧母本：evidence/T75/d9_fix/live_red.json + red_part_error_from_db.json
（error='Background subagents require OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS=true'）
绿侧判据（八类形态）：区间交集 / 计数 / 集合（marker）/ 结构（part input.background）。

用法：python test_reports/f13_t75_d9_green.py
"""
import json
import os
import random
import string
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import now_ms, wait_done, messages, sessions  # noqa: E402
from test_reports.f13_b4_lib import brg_post, brg_get, log_size  # noqa: E402
from test_reports.f13_b5_lib import (  # noqa: E402
    core_children_of, core_permission_pending, core_permission_reply,
    wait_ask, task_parts, cdp_eval_sync, deleg_count_dom,
)
from test_reports.f13_b5c_lib import u6store, dexie_sub_count  # noqa: E402

OUT_DIR = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\T75\d9_fix"
GATE_ROOT = "d:/eureka_agent"

GATE_FRESH = r"""
(async (root) => {
  try {
    const r = await window.api.idePanel.getGateState(root);
    return JSON.stringify({ok: true, locked: r.locked, reason: JSON.stringify((r && r.reason) || null).slice(0,160)});
  } catch (e) {
    return JSON.stringify({ok: false, err: String((e && e.message) || e).slice(0, 160)});
  }
})"""


def rnd6():
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=6))


def gate_fresh():
    try:
        return json.loads(cdp_eval_sync(f"({GATE_FRESH})({GATE_ROOT!r})"))
    except Exception as e:
        return {"err": str(e)[:150]}


def busy_snapshot():
    try:
        code, body = brg_get("/api/session/status", timeout=10)
        data = body.get("data") if isinstance(body, dict) else body
        ids = []
        if isinstance(data, list):
            for it in data:
                if isinstance(it, dict):
                    ids.append(it.get("id") or it.get("session_id") or str(it)[:80])
                else:
                    ids.append(str(it)[:80])
        return {"http": code, "n": len(ids), "ids": ids}
    except Exception as e:
        return {"err": str(e)[:150]}


def newest_eureka_session_since(t0, timeout=40):
    deadline = time.time() + timeout
    best = None
    while time.time() < deadline:
        try:
            lst = sessions()
        except Exception:
            time.sleep(2)
            continue
        for s in lst:
            if (s.get("agent") or "") != "eureka":
                continue
            created = (s.get("time") or {}).get("created") or 0
            if created >= t0 - 2000 and (best is None or created > best[1]):
                best = (s["id"], created)
        if best:
            return best[0]
        time.sleep(2)
    return None


def child_text_contains(cid, marker):
    try:
        for m in messages(cid):
            if m["info"].get("role") != "assistant":
                continue
            for p in m.get("parts", []):
                if p.get("type") == "text" and marker in (p.get("text") or ""):
                    return True
    except Exception:
        pass
    return False


def main():
    m1, m2 = "READY-D9G1-" + rnd6(), "READY-D9G2-" + rnd6()
    rec = {"case": "d9_green", "markers": [m1, m2], "t_start": time.strftime("%H:%M:%S")}

    # 子任务加长（器械修正 r1 教训：秒级任务执行窗 ~1s < 两 task 发起间隔 ~2s，
    # 区间交集判据结构性不可观测）——长文本生成拉长执行窗使真并行可采样。
    child_tmpl = (
        "第一步：逐行输出从 1 到 200 的整数，每行一个数字，不得省略、不得跳号；"
        "第二步：全部数字输出完毕后，在最后一行单独回复 {mk}（该行只含此字符串）。"
    )
    prompt = (
        "请使用 task 工具发起两次子代理委派，**每次都必须显式设置 background=true 参数**"
        "（真并行异步），两次调用参数分别为：第一次：description='f13-d9-green-a'、"
        f"prompt='{child_tmpl.format(mk=m1)}'、subagent_type='eureka'；"
        "第二次：description='f13-d9-green-b'、"
        f"prompt='{child_tmpl.format(mk=m2)}'、subagent_type='eureka'。"
        "两次调用都发起后立刻报告每个 task 工具返回的内容原文（不要改写、不要总结，原样引用）。"
    )
    rec["prompt"] = prompt

    # ---- 0) 会话建立（等价路径：已登记主会话 + CDP 激活；案35 先例 父=UI active 主会话）----
    # 器械修复（2026-09-25 探针 r1~r4 实证，dom_probe_step0*.json / sid_probe*.json）：
    #   ①浅层根因：「添加会话」按钮在「会话」页签内，#/agents 默认挂「智能体」页签 → NO_BTN；
    #   ②深层根因（结构性）：Cherry 懒登记——点击仅建 UI 占位会话，核会话在首条 UI 消息才创建，
    #     OB-8 桥接注入无核 sid 可寻址 → 原「UI 新建会话」路径对本活测结构性不可行。
    # 等价路径（任务授权「桥接建会话 + CDP 激活该会话」变体）：
    #   agents.db 取最近 updated 且核侧在场的已登记主会话 → CDP 经 fiber store dispatch
    #   runtime/setActiveSessionIdAction 激活（等价 UI 点选条目，挂载 AgentSessionMessages 订阅）。
    # 红先证（反事实）：对不存在 cherry id 的激活不得使 activeSession 等于它（rec.step0_red_probe）。
    import sqlite3 as _sq
    from test_reports.f13_b5_lib import CHERRY_DB as _DB

    ACTIVATE = r"""
    ((cherryId, agentId) => {
      const rootEl = document.getElementById('root');
      const fkey = rootEl && Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));
      if (!fkey) return JSON.stringify({err: 'no container'});
      let f = rootEl[fkey]; let store = null; let hop = 0;
      while (f && hop < 4000 && !store) {
        if (f.memoizedProps && f.memoizedProps.store && typeof f.memoizedProps.store.getState === 'function') { store = f.memoizedProps.store; break; }
        f = f.child ?? f.sibling ?? (f.return ? f.return.sibling : null);
        hop++;
      }
      if (!store) return JSON.stringify({err: 'no store'});
      const st0 = store.getState();
      const chat0 = (st0.runtime || {}).chat || {};
      const aid = agentId || chat0.activeAgentId;
      if (!aid) return JSON.stringify({err: 'no activeAgentId'});
      store.dispatch({type: 'runtime/setActiveSessionIdAction', payload: {agentId: aid, sessionId: cherryId}});
      const st1 = store.getState();
      const chat1 = (st1.runtime || {}).chat || {};
      return JSON.stringify({ok: true, agentId: aid,
        active_after: (chat1.activeSessionIdMap || {})[aid] || null});
    })"""

    try:
        cdp_eval_sync("location.hash = '#/agents'")
        time.sleep(2)
        # 选最近 updated 且核侧在场的已登记主会话（parent_session_id 为空）
        core_ids = {s.get("id") for s in sessions()}
        con = _sq.connect(_DB)
        try:
            rows = con.execute(
                "select id, agent_id, agent_session_id, updated_at from sessions "
                "where agent_session_id is not null and agent_session_id != '' "
                "and parent_session_id is null order by updated_at desc limit 20").fetchall()
        finally:
            con.close()
        cherry_id = agent_id = sid = None
        for cid, aid, asid, _upd in rows:
            if asid in core_ids:
                cherry_id, agent_id, sid = cid, aid, asid
                break
        rec["step0_candidate"] = {"cherry_id": cherry_id, "agent_id": agent_id, "core_sid": sid}
        # 红先证（反事实）：不存在的 cherry id 在映射层必须查无此行（→ 候选选择逻辑会拒绝它），
        # 且不在核 /session 集合中——即「激活未登记会话」在本器械下结构性不可判绿。
        con = _sq.connect(_DB)
        try:
            red_row = con.execute(
                "select agent_session_id from sessions where id='__d9_red_no_such__'").fetchone()
        finally:
            con.close()
        rec["step0_red_probe"] = {
            "bogus_db_row": red_row,
            "bogus_in_core": (red_row[0] if red_row else None) in core_ids,
            "pass": (red_row is None) or (red_row[0] not in core_ids),
        }
        act = json.loads(cdp_eval_sync(f"({ACTIVATE})({cherry_id!r}, {agent_id!r})"))
        rec["step0_activate"] = act
        # 器械自检（I7，DOM 类）：激活确实发生
        time.sleep(3)
        rec["step0_selftest"] = {
            "active_ok": act.get("active_after") == cherry_id,
            "core_exists": sid in core_ids if sid else False,
        }
        if not (sid and rec["step0_selftest"]["active_ok"] and rec["step0_selftest"]["core_exists"]):
            rec["verdict"] = "场景失效：等价路径会话激活未成立（器械自检不过→当前不可判定）"
            _save(rec)
            print(json.dumps(rec["verdict"], ensure_ascii=False))
            return
        rec["sid"] = sid
    except Exception as e:
        rec["verdict"] = f"场景失效：step0 异常 {str(e)[:150]}"
        _save(rec)
        print(json.dumps(rec["verdict"], ensure_ascii=False))
        return

    t0 = now_ms()

    # ---- 1) 基线采样 ----
    rec["baseline"] = {
        "u6": u6store(), "dexie": dexie_sub_count(),
        "deleg_dom": deleg_count_dom(), "busy": busy_snapshot(),
    }
    base_log = log_size()

    # ---- 2) 桥接注入（OB-8 纪律：提示词一律走桥接 prompt 通路）----
    code, body = brg_post(f"/api/session/{sid}/prompt",
                          {"prompt": {"text": prompt}, "agent": "eureka"}, timeout=60)
    rec["inject"] = {"http": code, "body": str(body)[:200], "t0": t0}

    # ---- 3~5) 统一轮询窗（器械修正 r1 教训：ask 应答/并发采样/门控采样必须落在并行窗内，
    #      不得先 wait_ask 串行 90s×3 再 wait_done 再采样——那样采样全在窗后）----
    import re as _re
    from test_reports.f13_b3_lib import new_msgs, is_done
    from test_reports.f13_b4_lib import log_new_rows
    ASK_RE = _re.compile(r"message=asking id=(per_\S+) permission=(\S+) patterns=")

    asks = []
    seen_rids = set()
    polls, gate_samples, busy_samples = [], [], []
    parent_done = False
    parent_done_ts = 0
    parent_first_text_ts = None
    stable_k = 0
    last_upd = {}
    size = base_log
    deadline = time.time() + 420
    while time.time() < deadline:
        # ask 即答（task 权限请示，rid 去重）
        try:
            for line in log_new_rows(size):
                m = ASK_RE.search(line)
                if m and m.group(2) == "task" and m.group(1) not in seen_rids:
                    seen_rids.add(m.group(1))
                    rc, rb = core_permission_reply(m.group(1), "once",
                                                   f"f13 D9 green 批准 task 委派 {len(asks)+1}")
                    asks.append({"rid": m.group(1), "reply_http": rc, "reply": str(rb)[:100],
                                 "ts": now_ms()})
        except Exception as e:
            asks.append({"err": str(e)[:120]})
        size = log_size()
        ts = now_ms()
        ch = core_children_of(sid, t0)
        polls.append({"ts": ts, "n": len(ch), "kids": {c["id"]: c.get("updated") for c in ch}})
        busy_samples.append({"ts": ts, **busy_snapshot()})
        if len(polls) % 2 == 1:
            gate_samples.append({"ts": ts, "n_kids": len(ch), **gate_fresh()})
        # 父回合观测：首条文本时刻（不被阻塞判据 b）+ done 检测
        try:
            nm = new_msgs(messages(sid), t0)
            if parent_first_text_ts is None:
                for m0 in nm:
                    info = m0.get("info") or {}
                    if info.get("role") != "assistant":
                        continue
                    for p in m0.get("parts", []):
                        if p.get("type") == "text" and (p.get("text") or "").strip():
                            parent_first_text_ts = ((info.get("time") or {}).get("updated")
                                                    or (info.get("time") or {}).get("created"))
                            break
                    if parent_first_text_ts:
                        break
            if not parent_done and is_done(nm):
                parent_done = True
                for m0 in nm:
                    info = m0.get("info") or {}
                    if info.get("role") != "assistant":
                        continue
                    if (info.get("time") or {}).get("created", 0) < t0 - 2500:
                        continue
                    parent_done_ts = max(parent_done_ts,
                                         (info.get("time") or {}).get("updated", 0),
                                         (info.get("time") or {}).get("created", 0))
        except Exception:
            pass
        if len(ch) >= 2:
            cur = {c["id"]: c.get("updated") for c in ch}
            if all(cur.get(k) == last_upd.get(k) for k in cur) and len(cur) == len(last_upd):
                stable_k += 1
            else:
                stable_k = 0
            last_upd = cur
            if stable_k >= 3:
                break
        time.sleep(2)
    rec["asks"] = asks
    rec["parent_done"] = parent_done
    rec["parent_done_ts"] = parent_done_ts
    rec["parent_first_text_ts"] = parent_first_text_ts
    rec["parent_done_ms"] = (now_ms() - t0) if parent_done else None

    children = core_children_of(sid, t0)
    rec["children_final"] = children
    rec["polls"] = polls
    rec["polls_n"] = len(polls)
    rec["gate_samples"] = gate_samples
    rec["busy_samples"] = busy_samples

    # ---- 6) 终态采样 ----
    rec["final"] = {
        "u6": u6store(), "dexie": dexie_sub_count(),
        "deleg_dom": deleg_count_dom(), "busy": busy_snapshot(),
        "pending_after": core_permission_pending(),
    }

    # ---- 7) 证据链：父 task part（含 state.time 时窗；按本轮 marker 差分过滤，器械修正 r1：
    #    父会话是复用的历史主会话，旧轮次 part 会混入）+ 子 marker ----
    from test_reports.f13_b4_lib import db_parts
    task_bg = []
    for p in db_parts(sid):
        if p.get("type") != "tool" or p.get("tool") != "task":
            continue
        st = p.get("state") or {}
        if isinstance(st, str):
            try:
                st = json.loads(st)
            except Exception:
                continue
        inp = st.get("input")
        if isinstance(inp, str):
            try:
                inp = json.loads(inp)
            except Exception:
                continue
        if not isinstance(inp, dict) or inp.get("background") is not True:
            continue
        pt = str(inp.get("prompt") or "")
        if m1 not in pt and m2 not in pt:
            continue  # 非本轮（marker 每轮唯一）
        tm = st.get("time") or {}
        out = st.get("output")
        task_bg.append({"desc": inp.get("description"), "status": st.get("status"),
                        "t_start": tm.get("start"), "t_end": tm.get("end"),
                        "output_head": (str(out)[:300] if out else None)})
    rec["task_parts_bg_true"] = task_bg
    marker_hits = {}
    for c in children:
        marker_hits[c["id"]] = {"m1": child_text_contains(c["id"], m1), "m2": child_text_contains(c["id"], m2)}
    rec["child_marker_hits"] = marker_hits

    # ---- 8) 判据归并（r1 器械修正：面②采样限定并行窗内；父不阻塞改 background 语义口径）----
    kids = children
    overlap_interval = None
    win_lo = win_hi = None
    if len(kids) >= 2:
        created = [k["created"] for k in kids]
        finals = [k["updated"] or 0 for k in kids]
        overlap_interval = max(created) < min(finals)
        win_lo, win_hi = min(created), max(finals)
    # 活采样：相邻两轮询中两子 updated 同时前进
    overlap_live = False
    for a, b in zip(polls, polls[1:]):
        common = set(a["kids"]) & set(b["kids"])
        if len(common) >= 2:
            if all((b["kids"].get(k) or 0) > (a["kids"].get(k) or 0) for k in common):
                overlap_live = True
                break
    child_ids = {k["id"] for k in kids}
    # 并行窗内采样过滤（±1.5s slack；r1 教训：采样须落在子会话存活窗内）
    def _in_win(ts):
        return win_lo is not None and win_lo - 1500 <= ts <= win_hi + 1500
    busy_in_win = [s for s in busy_samples if _in_win(s.get("ts") or 0)]
    gate_in_win = [g for g in gate_samples if _in_win(g.get("ts") or 0)]
    busy_has_child = any(child_ids & set(s.get("ids") or []) for s in busy_in_win)
    gate_locked_any = any(g.get("locked") for g in gate_in_win)
    markers_ok = (sum(1 for v in marker_hits.values() if v["m1"] or v["m2"]) >= 2)
    min_final = min((k["updated"] or 0) for k in kids) if kids else 0
    max_final = max((k["updated"] or 0) for k in kids) if kids else 0
    # 父回合不被阻塞（background 语义，双证任一成立）：
    #  (a) 两 task part 回执时刻（state.time.end = "Background task started" 返回）均 < min(子终态)
    #      ——父在任一子完成前已收齐两次回执（未被阻塞等子完成）；
    #  (b) 父 t0 后首条 assistant 文本时刻 < min(子终态)——父在子运行期间已产出文本。
    receipts_before_child_final = (
        len(task_bg) >= 2 and min_final > 0
        and all((p.get("t_end") or 0) > 0 and p["t_end"] < min_final for p in task_bg)
    )
    parent_text_before_child_final = (
        parent_first_text_ts is not None and min_final > 0 and parent_first_text_ts < min_final
    )
    parent_unblocked = receipts_before_child_final or parent_text_before_child_final
    rec["unblocked_detail"] = {
        "receipts_before_child_final": receipts_before_child_final,
        "parent_text_before_child_final": parent_text_before_child_final,
        "receipt_ends": [p.get("t_end") for p in task_bg],
        "parent_first_text_ts": parent_first_text_ts,
        "min_child_final": min_final, "max_child_final": max_final,
        "win": [win_lo, win_hi],
        "busy_in_win_n": len(busy_in_win), "gate_in_win_n": len(gate_in_win),
    }

    rec["verdict_items"] = {
        "绿侧:双子会话创建(t0差分)": len(kids) >= 2,
        "绿侧:区间交集非空(真并行)": overlap_interval,
        "绿侧:并发推进活采样(辅)": overlap_live,
        "绿侧:父回合不被阻塞(background语义)": parent_unblocked,
        "绿侧:两marker各自回传": markers_ok,
        "绿侧:background受理(task回执)": (
            len(task_bg) >= 2
            and all("Background task started" in (p.get("output_head") or "") for p in task_bg)
        ),
        "面②:并行窗busy含子会话": busy_has_child,
        "面②:并行窗gate locked(any)": gate_locked_any,
        "面②:形态标注": "现行形态判据 · D1 落地后预期值将变（task 子会话未登记→gate 预期 fail-open，归 B8）",
        "面③:呈现差分(现行形态)": {
            "dexie_before": rec["baseline"]["dexie"], "dexie_after": rec["final"]["dexie"],
            "deleg_before": rec["baseline"]["deleg_dom"], "deleg_after": rec["final"]["deleg_dom"],
            "annotation": "现行形态判据 · D1 落地后预期值将变（F6-γ task 路径零结构化呈现=已知缺陷归 B8）",
        },
        "面③:治理pending清零(不串扰)": not rec["final"]["pending_after"],
    }
    _save(rec)
    print(json.dumps(rec["verdict_items"], ensure_ascii=False, indent=1, default=str))


def _save(rec):
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "live_green.json"), "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=1, default=str)


if __name__ == "__main__":
    main()
