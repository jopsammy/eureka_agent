# -*- coding: utf-8 -*-
"""e9 · F19 R4 live 闭环复证（closure；新 dev 实例已载 R4 主进程代码，运行期实证：
  日志 `delegation hot watch started` + `F19 R4a: view delegation restore emitted`）。

（基线 = e9_nest2_live.py 快照 e9_nest2_live.presnap.py，sha256:
  97AAFEBB5BD92A681958F5B1E17B4737EBFA636EB33117B4F82C61963DC82E24；
  本副本 = 最小修复 + 闭环判据增强，与基线差异逐条登记于 doc["instrument_meta"]["changes"]：
   c1 NEEDLE_L2 常量 E9→E8（基线 L48 vs 提示词 L55-61 注入针不匹配 ⇒ 旧跑 F4 判据恒假/器械假红）；
   c2 OUT/截图加 closure 时间戳（不覆盖既有证据）；
   c3 轮询节拍 3s→1.0s（首见时延分辨率）；
   c4 登记时延以 DB 行 created_at 为准（免轮询粒度）+ 保留探针首见双值；
   c5 结构完成（parent+L1+L2+needle）后排空窗 STRUCTURE_TAIL_S 即收口（不空等 deadline）；
   c6 无 chain_ok 但结构在时仍跑 post_faces（结构兜底取证）；
   c7 S9 owner 改 netstat 直解（双栈去重；修基线 port_owners PowerShell Hashtable 序列化 bug）；
   c8 code_freshness（运行期 R4 日志证据）替代旧 staleness 静态假设；
   c9 post_faces 增强：L2 块状态轮询（UNKNOWN→终态轨迹）/ Dexie topic 过滤 / subview DOM 锚计数；
   --- run 2 追加（器械修复，针对 run 1 发现）---
   c10 主视图块轮询改「全量 subagent 块 × childSessionId 首见表」——run 1 实证 store 读模型
       metadata.topicId 恒 null ⇒ 按 topic 过滤恒空（器械假空；blocks 实际在场）；
   c11 L1 子视图 L2 块采样细化（0.5s × 40，命中后 +8s 过渡窗）——争取捕获 UNKNOWN→终态轨迹；
   c12 attempt 顺序 A2 先行（run 1 实证 A2 稳定构链；A1 因环境核死亡假败）；
   c13 逐 attempt 核 4096 owner 快照（at_send/at_end）+ baseline 移至锁内（窗口内稳定性可核）。）

目的：经 cherry dev 渲染层（CDP 9333 + playwright trusted 输入）向**新建主会话**注入两级
委派提示词（2 动词 ⇒ L1+L2 两层子会话），L2 叶子任务 = 回复含 NEEDLE-E8NEST-L2。
核侧逐轮反查（/session parentID 链 + /message needle）。

判据（构造成功 = chain_ok）：parent needle 核侧可检索 ∧ L1(parentID=主) ∧ L2(parentID=L1)
  ∧ L2 消息含 NEEDLE-L2 ∧ 三层核终态（last assistant completed）。
失败形态登记：F1 发送未达核 / F2 主未委派 / F3 L1 展平 / F4 L2 空回无 needle / F5 超时。

器械自检：S1 connect / S2 store / S4 kernel+db / S5 新会话建立 / S7 trusted 输入 /
  S-inject needle 核侧可检索 / S9 全程 4096 owner PID 不变（零进程操作）。
纯观测探针：零进程操作、零 dev 重启；证据前缀 test_reports/f19_live/e9_nest2_live_closure_*。
"""
import asyncio
import datetime
import hashlib
import json
import os
import sqlite3
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
F16 = os.path.abspath(os.path.join(HERE, "..", "f16_live"))
sys.path.insert(0, F16)
sys.path.insert(0, os.path.join(F16, "pw_probe"))

from e5_case_lib import ensure_dev_window_visible  # noqa: E402
from pw_lib import pw_connect, ev, log  # noqa: E402
from pw_e2lib import (  # noqa: E402
    GET_ACTIVE_JS, prepare, install_trust_probe, get_trust_events, trust_summary,
    press_enter, wait_for, LOADING_STATE_JS,
)
from e2_human_input import cdp_lock  # noqa: E402
from e6c_restored_construct import type_into_textarea_robust  # noqa: E402

CORE = "http://127.0.0.1:4096"
AGENTS_DB = os.path.expandvars(r"%APPDATA%\CherryStudioDev\Data\agents.db")
STAMP = time.strftime("%Y%m%d_%H%M%S")
OUT = os.path.join(HERE, f"e9_nest2_live_closure2_{STAMP}.json")
NEEDLE_L2 = "NEEDLE-E8NEST-L2"  # c1 修复：与 PROMPTS 注入针逐字一致（基线误为 E9 ⇒ 判据恒假）
DEADLINE_S = 540  # 单尝试总窗（3 层 LLM 回合实测底噪 ~2-4min，×2 安全余量）
STRUCTURE_TAIL_S = 120  # c5：结构+needle 齐后等终态/过渡的排空窗（秒）

PROMPTS = {
    "A1": ("【E8NEST-A1】请立即用 task 工具委派一个 subagent_type=eureka 的子代理去执行任务T，"
           "并把它的返回结果原样转述给我。任务T的原文是：『请立即用 task 工具委派一个 "
           "subagent_type=eureka 的子代理去执行任务U，并把它的返回结果原样转述给你。"
           "任务U的原文是：「请直接回复一行字，内容就是：NEEDLE-E8NEST-L2」』。"),
    "A2": ("【E8NEST-A2】用 task 工具拉起一个 eureka 子代理，让它做这件事："
           "『用 task 工具再拉起一个 eureka 子代理，让它只回复一行 NEEDLE-E8NEST-L2，"
           "并把结果原样返回』，然后把结果原样返回给我。"),
    "A3": ("【E8NEST-A3】用 task 工具调度 subagent_type=eureka 的子代理执行："
           "「用 task 工具调度 subagent_type=eureka 的子代理执行：『回复 NEEDLE-E8NEST-L2』并返回结果」"
           "并返回结果。"),
}

FIND_ADD_BTN_JS = r"""(() => {
  const btn = Array.from(document.querySelectorAll('button'))
    .find(b => /^(添加会话|新建会话)$/.test((b.textContent || '').trim())
              || /^(添加会话|新建会话|New Session)$/.test((b.getAttribute('title') || '').trim()));
  if (!btn) return { found: false, n_btns: document.querySelectorAll('button').length };
  let n = 0, p = btn.parentElement;
  while (p) {
    if (p.scrollHeight > p.clientHeight + 50 && p.clientHeight > 50) { p.scrollTop = 0; n++; }
    p = p.parentElement;
  }
  try { btn.scrollIntoView({ block: 'start' }); } catch (e) {}
  const r = btn.getBoundingClientRect();
  let hitOk = false;
  if (r.width > 0 && r.height > 0) {
    const el = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
    hitOk = !!el && (el === btn || btn.contains(el) || el.contains(btn));
  }
  return { found: true, scrolled: n, hitOk,
           x: r.x + r.width / 2, y: r.y + r.height / 2, rect: { x: r.x, y: r.y, w: r.width, h: r.height } };
})()"""


def db_fresh_rows(t_after_ms, lookback_extra_h=6):
    """近 lookback 小时全行取出，python 侧按 ISO 时间解析过滤（避免字符串比较边界）。"""
    import datetime
    try:
        c = sqlite3.connect(f"file:{AGENTS_DB}?mode=ro", uri=True)
        rows = list(c.execute(
            "SELECT id, agent_session_id, parent_session_id, source, created_at FROM sessions "
            "ORDER BY created_at DESC LIMIT 80"))
        c.close()
    except Exception:  # noqa: BLE001
        return []
    out = []
    for r in rows:
        try:
            ts = datetime.datetime.fromisoformat(str(r[4]).replace("Z", "+00:00")).timestamp() * 1000
        except Exception:  # noqa: BLE001
            continue
        if ts >= t_after_ms:
            out.append(r)
    return out

STORE_BLOCKS_JS = r"""(() => {
  const topic = __TOPIC__;
  const st = window.store.getState();
  const out = [];
  for (const b of Object.values(st.messageBlocks.entities || {})) {
    if (b && b.type === 'subagent' && (b.metadata && b.metadata.topicId) === topic) {
      out.push({ id: b.id, status: b.status, childSessionId: b.childSessionId || null,
                 childKernelSessionId: (b.metadata && b.metadata.childKernelSessionId) || null,
                 decision: (b.decision || '').slice(0, 40), createdAt: b.createdAt });
    }
  }
  return { ok: true, blocks: out };
})()"""

DOM_QUICK_JS = r"""(() => {
  const bar = document.querySelector('[data-gov-block="delegated-running"]');
  const g = document.querySelector('[data-gov-block="delegation-group"]');
  return {
    runBar: document.querySelectorAll('[data-gov-block="delegated-running"]').length,
    runCount: bar ? bar.getAttribute('data-delegated-running-count') : null,
    group: g ? { total: g.getAttribute('data-delegation-total'), running: g.getAttribute('data-delegation-running'),
                 done: g.getAttribute('data-delegation-done'), failed: g.getAttribute('data-delegation-failed') } : null,
    blocks: document.querySelectorAll('[data-gov-block="delegated-block"]').length,
    delegatedEntries: document.querySelectorAll('[data-delegation-role]').length,
  };
})()"""


def kernel_get(path, timeout=6):
    try:
        with urllib.request.urlopen(f"{CORE}{path}", timeout=timeout) as r:
            return json.loads(r.read())
    except Exception as e:  # noqa: BLE001
        return {"__err__": str(e)[:120]}


def kernel_sessions():
    d = kernel_get("/session")
    return d if isinstance(d, list) else []


def smeta(s):
    return {"id": s.get("id"), "parentID": s.get("parentID"), "title": s.get("title"),
            "agent": s.get("agent"), "created": (s.get("time") or {}).get("created")}


def kernel_msgs(kernel_id):
    d = kernel_get(f"/session/{kernel_id}/message")
    if isinstance(d, dict) and d.get("__err__"):
        return None
    return d if isinstance(d, list) else (d.get("messages") or [])


def needle_in(kernel_id, needle):
    msgs = kernel_msgs(kernel_id)
    if msgs is None:
        return False
    return any(needle in json.dumps(m, ensure_ascii=False) for m in msgs)


def kernel_terminal(kernel_id):
    msgs = kernel_msgs(kernel_id)
    if not msgs:
        return False
    info = (msgs[-1] or {}).get("info") or {}
    return bool(info.get("role") == "assistant" and (info.get("time") or {}).get("completed"))


def db_rows_by_kernel(kernel_ids):
    try:
        c = sqlite3.connect(f"file:{AGENTS_DB}?mode=ro", uri=True)
        out = {}
        for kid in kernel_ids:
            rows = list(c.execute(
                "SELECT id, name, agent_session_id, parent_session_id, source, created_at "
                "FROM sessions WHERE agent_session_id = ?", (kid,)))
            out[kid] = [dict(zip(("row_id", "name", "kernel", "parent_row", "source", "created_at"), r))
                        for r in rows]
        c.close()
        return out
    except Exception as e:  # noqa: BLE001
        return {"__err__": str(e)[:120]}


async def new_session(page):
    """滚动态复位 → 坐标 trusted 点击「添加会话」→ DB+UI 双源确认新会话并激活。

    F18-B-2（侧栏滚动态残留致按钮不可点）/ F19-B-4（并行探针切会话竞争）→
    新会话真值以 agents.db 新行为准；活动不符则点击新行条目激活。"""
    from pw_e2lib import SESSION_ITEMS_JS
    t_click = time.time()
    act0 = await ev(page, GET_ACTIVE_JS)
    info = await ev(page, FIND_ADD_BTN_JS)
    if not info.get("found") or not info.get("hitOk"):
        return None, {"find": info}
    await page.mouse.click(info["x"], info["y"])
    await asyncio.sleep(2.0)
    sid = None
    # 优先：点击后应用自动激活新会话（epoch > t_click 即本次点击产物，排除并行探针会话）
    for _ in range(6):
        act = await ev(page, GET_ACTIVE_JS)
        s = act.get("sessionId") or ""
        if (s and s != (act0.get("sessionId") or "")
                and s.startswith("session_") and int(s.split("_")[1]) > (t_click - 2) * 1000):
            sid = s
            break
        await asyncio.sleep(1.0)
    if not sid:
        for _ in range(8):
            fresh = db_fresh_rows((t_click - 2) * 1000)
            user_rows = [r for r in fresh if r[3] == "user" and not r[2]]
            items = await ev(page, SESSION_ITEMS_JS)
            cand = [r[0] for r in user_rows if any(i["id"] == r[0] for i in items)]
            if not cand:
                cand = [r[0] for r in user_rows]
            if cand:
                sid = cand[0]
                break
            await asyncio.sleep(1.5)
    if not sid:
        return None, {"find": info, "fresh_n": len(db_fresh_rows((t_click - 2) * 1000))}
    # 激活：若当前活动 ≠ 新会话（可能被并行探针切走），真实点击列表条目
    act = await ev(page, GET_ACTIVE_JS)
    act_via = "already"
    if act.get("sessionId") != sid:
        try:
            loc = page.locator(f'[data-rfd-drag-handle-draggable-id="{sid}"]').first
            await loc.scroll_into_view_if_needed(timeout=5000)
            await loc.click(timeout=8000)
            act_via = "click"
        except Exception:  # noqa: BLE001
            await ev(page, "window.scrollBy(0,0)")
            items = await ev(page, SESSION_ITEMS_JS)
            it = next((i for i in items if i["id"] == sid), None)
            if it and it["rect"]["y"] > 0:
                await page.mouse.click(it["rect"]["x"] + it["rect"]["w"] / 2,
                                       it["rect"]["y"] + it["rect"]["h"] / 2)
                act_via = "coord-click"
        await asyncio.sleep(2.0)
        act2 = await ev(page, GET_ACTIVE_JS)
        if act2.get("sessionId") != sid:
            return None, {"find": info, "activate_failed": act2, "sid": sid}
    return sid, {"find": {k: info.get(k) for k in ("scrolled", "hitOk")}, "act_via": act_via}


async def run_attempt(page, tag, sc, doc):
    sub = {"tag": tag, "prompt": PROMPTS[tag]}
    sid, nsinfo = await new_session(page)
    sub["new_session"] = {"sid": sid, **(nsinfo or {})}
    if not sid:
        sub["fail_form"] = "F0 新建会话失败"
        return sub
    sc[f"S5_session_{tag}"] = True
    topic = f"agent-session:{sid}"
    sub["sid_main"] = sid

    tm = len(await get_trust_events(page))
    ty = await type_into_textarea_robust(page, PROMPTS[tag])
    sub["typed"] = {k: ty.get(k) for k in ("found", "via")}
    if not ty.get("found"):
        sub["fail_form"] = "F1 textarea 不在场"
        return sub
    await press_enter(page)
    sub["t_send"] = time.time()
    sub["kernel_pids"] = {"at_send": (safe_port_owners().get("4096") or [])}  # c13
    needle = f"E8NEST-{tag}"

    st = {"parent": None, "L1": None, "L2": None, "L2_needle": False,
          "L2_term": False, "L1_term": False, "parent_term": False}
    dom_tl, block_tl = [], []
    block_first_seen, row_seen, child_first_seen = {}, {}, {}
    t_deadline = sub["t_send"] + DEADLINE_S
    r2k = {}
    while time.time() < t_deadline:
        ss = kernel_sessions()
        now = time.time()
        if not st["parent"]:
            for s in reversed(ss):
                if s.get("parentID"):
                    continue
                if ((s.get("time") or {}).get("created", 0) > (sub["t_send"] - 15) * 1000
                        and needle_in(s["id"], needle)):
                    st["parent"] = smeta(s)
                    sub["t_parent_seen"] = now
                    break
        if st["parent"] and not st["L1"]:
            for s in ss:
                if (s.get("parentID") == st["parent"]["id"]
                        and (s.get("time") or {}).get("created", 0) > (sub["t_send"] - 15) * 1000):
                    st["L1"] = smeta(s)
                    sub["t_L1_seen"] = now
                    break
        if st["L1"] and not st["L2"]:
            for s in ss:
                if (s.get("parentID") == st["L1"]["id"]
                        and (s.get("time") or {}).get("created", 0) > (sub["t_send"] - 15) * 1000):
                    st["L2"] = smeta(s)
                    sub["t_L2_seen"] = now
                    break
        if st["L2"] and not st["L2_needle"]:
            if needle_in(st["L2"]["id"], NEEDLE_L2):
                st["L2_needle"] = True
                sub["t_L2_needle"] = now
                l2msgs = kernel_msgs(st["L2"]["id"]) or []
                sub["L2_msg_n"] = len(l2msgs)
        if st["L2"] and st["L2_needle"] and not st["L2_term"]:
            if kernel_terminal(st["L2"]["id"]):
                st["L2_term"] = True
                sub["t_L2_term"] = now
        if st["L1"] and not st["L1_term"]:
            if kernel_terminal(st["L1"]["id"]):
                st["L1_term"] = True
                sub["t_L1_term"] = now
        if st["parent"] and not st["parent_term"]:
            if kernel_terminal(st["parent"]["id"]):
                st["parent_term"] = True
                sub["t_parent_term"] = now
        # 渲染层块/状态条时间线（轻量 DOM 轮询）
        try:
            dq = await ev(page, DOM_QUICK_JS)
            dq["t"] = round(now - sub["t_send"], 1)
            if not dom_tl or dom_tl[-1][1:] != [dq.get(k) for k in ("runBar", "runCount", "group", "blocks", "delegatedEntries")]:
                dom_tl.append([dq["t"], dq.get("runBar"), dq.get("runCount"),
                               dq.get("group"), dq.get("blocks"), dq.get("delegatedEntries")])
        except Exception:  # noqa: BLE001
            pass
        try:
            # c10（run 1 器械修复）：全量 subagent 块扫描 + childSessionId 首见表——
            # store 读模型 metadata.topicId 恒 null，按 topic 过滤会假空（run 1 实证）。
            bb = await ev(page, STORE_ALL_SUB_BLOCKS_JS, timeout_ms=8000)
            for b in bb.get("blocks", []):
                key = (b["id"], b["status"])
                if not block_tl or block_tl[-1] != key:
                    block_tl.append(key)
                _cid = b.get("childSessionId")
                if _cid and _cid not in child_first_seen:
                    child_first_seen[_cid] = {"t": now, "block_id": b["id"], "status0": b.get("status"),
                                              "topicId": b.get("topicId")}
                if b["id"] not in block_first_seen:
                    block_first_seen[b["id"]] = {"t": now, "childSessionId": _cid,
                                                 "status0": b.get("status"), "createdAt": b.get("createdAt")}
        except Exception:  # noqa: BLE001
            pass
        # F19 R4c 时延：DB 登记行首见（核 created → cherry 行落库）
        try:
            for _lbl in ("L1", "L2"):
                _s = st.get(_lbl)
                if _s and _s["id"] not in row_seen:
                    _rr = db_rows_by_kernel([_s["id"]]) or {}
                    if _rr.get(_s["id"]):
                        row_seen[_s["id"]] = now
        except Exception:  # noqa: BLE001
            pass
        # 收口判定
        if (st["parent"] and st["L1"] and st["L2"] and st["L2_needle"]
                and st["L2_term"] and st["L1_term"] and st["parent_term"]):
            break
        # c5 结构收口：结构+needle 齐而终态未齐 ⇒ 排空窗后收口（不空等 deadline）
        if (st["parent"] and st["L1"] and st["L2"] and st["L2_needle"]
                and (now - sub.get("t_L2_needle", now) > STRUCTURE_TAIL_S)):
            sub["structure_tail_break"] = True
            break
        # 早停：主回合已收口但链没起来（模型未委派/展平）
        if st["parent"] and st["parent_term"] and (time.time() - sub.get("t_parent_term", 0) > 25):
            await asyncio.sleep(8)  # 迟到子会话观察窗
            ss2 = kernel_sessions()
            if not st["L1"]:
                for s in ss2:
                    if (s.get("parentID") == st["parent"]["id"]
                            and (s.get("time") or {}).get("created", 0) > (sub["t_send"] - 15) * 1000):
                        st["L1"] = smeta(s)
            if st["L1"] and not st["L2"]:
                for s in ss2:
                    if (s.get("parentID") == st["L1"]["id"]
                            and (s.get("time") or {}).get("created", 0) > (sub["t_send"] - 15) * 1000):
                        st["L2"] = smeta(s)
            if not (st["L1"] and st["L2"]):
                sub["fail_form"] = ("F2 主回合收口但无L1（主未委派）" if not st["L1"]
                                    else "F3 主收口后仍无L2（L1展平/单层）")
                break
        await asyncio.sleep(1.0)  # c3：节拍 3s→1s（首见分辨率）

    evs = (await get_trust_events(page))[tm:]
    tr = trust_summary(evs)
    sub["trusted_input"] = {"keydown": (tr.get("by_type", {}).get("keydown", {}).get("trusted") or 0),
                            "input": (tr.get("by_type", {}).get("input", {}).get("trusted") or 0)}
    sc[f"S7_trusted_{tag}"] = (sub["trusted_input"]["input"] or 0) > 0
    sc[f"S_inject_{tag}"] = bool(st["parent"])
    sub["state"] = st
    sub["dom_timeline"] = dom_tl
    sub["block_status_tl"] = [[k[0], k[1]] for k in block_tl]
    # ---- F19 R4c 时延实测（登记行/建块；秒）----
    lat = {}
    for _lbl in ("L1", "L2"):
        _s = st.get(_lbl)
        if _s and isinstance(_s.get("created"), (int, float)) and _s["id"] in row_seen:
            lat[f"reg_{_lbl}_s"] = round(row_seen[_s["id"]] - _s["created"] / 1000.0, 2)
    _l1 = st.get("L1")
    if _l1 and isinstance(_l1.get("created"), (int, float)):
        for _bid, _info in block_first_seen.items():
            if _info.get("childSessionId") and _info["childSessionId"] in (_l1.get("cherryRowId") or ""):
                lat["block_L1_s"] = round(_info["t"] - _l1["created"] / 1000.0, 2)
        # 行落库后补 L1 cherry 行 id 以匹配块 childSessionId
    lat["row_seen_kernels"] = sorted(row_seen.keys())
    lat["block_first_seen_n"] = len(block_first_seen)
    sub["latency"] = lat

    # 失败形态细分补采
    if st["parent"] and not st["L2"]:
        if not st["L1"]:
            sub.setdefault("fail_form", "F5 超时：L1 未出现")
        else:
            sub.setdefault("fail_form", "F5 超时：L2 未出现")
            if needle_in(st["L1"]["id"], NEEDLE_L2):
                sub["L1_flattened_needle"] = True  # L1 自答了叶子
    if st["L2"] and not st["L2_needle"]:
        sub.setdefault("fail_form", "F4 L2 空回/无 needle")
        sub["L2_msg_n"] = len(kernel_msgs(st["L2"]["id"]) or [])
    if not st["parent"]:
        sub.setdefault("fail_form", "F1 needle 未达核（发送失败/被锁）")
        # F19-B-4 输入竞争判污：needle 是否落入他方（非新建）会话
        try:
            recent = [s for s in kernel_sessions()
                      if max((s.get("time") or {}).get("updated") or 0,
                             (s.get("time") or {}).get("created") or 0) > (sub["t_send"] - 300) * 1000]
            hits = []
            for s in recent[:12]:
                if needle_in(s["id"], needle):
                    hits.append(smeta(s))
            if hits:
                sub["contamination_hits"] = hits
                sub["fail_form"] = "F1-C needle 落入他方会话（并行输入竞争）"
        except Exception:  # noqa: BLE001
            pass

    sub["chain_ok"] = bool(st["parent"] and st["L1"] and st["L2"] and st["L2_needle"]
                           and st["L2_term"] and st["L1_term"] and st["parent_term"])

    # 主视图块终采 + DB 行映射（chain_ok 时）
    try:
        bb = await ev(page, STORE_BLOCKS_JS.replace("__TOPIC__", json.dumps(topic)), timeout_ms=8000)
        sub["main_topic_blocks_final"] = bb.get("blocks")
    except Exception as e:  # noqa: BLE001
        sub["main_topic_blocks_final"] = {"__err__": str(e)[:100]}
    kids = [k for k in (st["L1"], st["L2"]) if k]
    if st["parent"]:
        kids.append(st["parent"])
    sub["db_rows"] = db_rows_by_kernel([k["id"] for k in kids])

    # F19 R4c（c4）：登记时延以 DB 行 created_at 为准（免轮询粒度；row_seen 保留为探针首见上界）
    try:
        _lat2 = sub.setdefault("latency", {})
        for _lbl in ("L1", "L2"):
            _s = st.get(_lbl)
            _rows = (sub.get("db_rows") or {}).get((_s or {}).get("id")) or []
            if _s and _rows and isinstance(_s.get("created"), (int, float)):
                _ts = _parse_iso_ms(_rows[0].get("created_at"))
                if _ts:
                    _lat2[f"reg_row_{_lbl}_s"] = round(_ts / 1000.0 - _s["created"] / 1000.0, 2)
    except Exception:  # noqa: BLE001
        pass
    sub["structure_ok"] = bool(st["parent"] and st["L1"] and st["L2"])

    # F19 R4c：块首见时延（c10：childSessionId 首见表——不依赖 store topicId）
    sub["block_first_by_child"] = child_first_seen
    try:
        _l1_rows = (sub.get("db_rows") or {}).get((st.get("L1") or {}).get("id")) or []
        if _l1_rows and st.get("L1") and isinstance(st["L1"].get("created"), (int, float)):
            _rid = _l1_rows[0].get("row_id")
            _lat = sub.setdefault("latency", {})
            _c1 = child_first_seen.get(_rid) if _rid else None
            if _c1:
                _lat["block_L1_s"] = round(_c1["t"] - st["L1"]["created"] / 1000.0, 2)
                _lat["block_L1_status0"] = _c1.get("status0")
                _lat["block_L1_id"] = _c1.get("block_id")
            _l2_rows = (sub.get("db_rows") or {}).get((st.get("L2") or {}).get("id")) or []
            _r2 = _l2_rows[0].get("row_id") if _l2_rows else None
            _c2 = child_first_seen.get(_r2) if _r2 else None
            if _c2:
                _lat["block_L2_s"] = round(_c2["t"] - st["L2"]["created"] / 1000.0, 2)
                _lat["block_L2_status0"] = _c2.get("status0")
    except Exception:  # noqa: BLE001
        pass

    # 回合 UI 收口观察（不阻断）
    try:
        await wait_for(page, LOADING_STATE_JS + ".loadingTrue.length === 0", timeout=45,
                       desc="turn settle")
        sub["ui_settled"] = True
    except TimeoutError:
        sub["ui_settled"] = False
    return sub



DELEGATED_ENTRIES_JS = r"""(() => {
  const items = Array.from(document.querySelectorAll('[data-delegation-role]')).map(e => ({
    role: e.getAttribute('data-delegation-role'),
    depth: e.getAttribute('data-delegation-depth'),
    key: e.getAttribute('data-delegation-key'),
    title: e.getAttribute('title'),
    text: (e.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 40),
  }));
  const expands = Array.from(document.querySelectorAll('[data-delegation-expand]')).map(e => ({
    key: e.getAttribute('data-delegation-expand'),
    expanded: e.getAttribute('data-delegation-expanded'),
  }));
  return { n: items.length, items, expands };
})()"""

SUBVIEW_DIGEST_JS = r"""(() => {
  const scope = document.querySelector('.messages-container') || document.querySelector('#root');
  const leaves = [];
  for (const e of (scope ? scope.querySelectorAll('*') : [])) {
    if (e.children.length === 0) {
      const t = (e.textContent || '').replace(/\s+/g, ' ').trim();
      if (t) leaves.push(t.slice(0, 80));
    }
  }
  return { leaf_n: leaves.length, leaves: leaves.slice(0, 90) };
})()"""

SUBVIEW_DOM_JS = r"""(() => {
  const qa = (s) => Array.from(document.querySelectorAll(s));
  return {
    delegated_blocks: document.querySelectorAll('[data-gov-block="delegated-block"]').length,
    delegation_groups: document.querySelectorAll('[data-gov-block="delegation-group"]').length,
    third_state_anchor: qa('[data-delegation-third-state="restored-unknown"]').length,
    third_state_text: qa('*').filter(e => e.children.length === 0 && ((e.textContent || '').trim().startsWith('历史重放'))).length,
    failed_text: qa('*').filter(e => e.children.length === 0 && /委派异常/.test((e.textContent || '').trim())).length,
    delegated_entries: document.querySelectorAll('[data-delegation-role]').length,
  };
})()"""


async def post_faces(page, doc, sub):
    """链后三面：委派区树（R4b live）/ L1 子视图 L2 块（R4a；主进程陈旧⇒登记不可判定）/ 主视图直接子。"""
    from pw_e2lib import SUBVIEW_STATE_JS, FIND_SUBVIEW_BACK_JS, click_rect_of
    faces = {}
    st = sub.get("state") or {}
    l1k = (st.get("L1") or {}).get("id")
    l2k = (st.get("L2") or {}).get("id")
    rows = db_rows_by_kernel([k for k in (l1k, l2k) if k]) or {}
    l1_row = (rows.get(l1k) or [{}])[0] if l1k else {}
    l2_row = (rows.get(l2k) or [{}])[0] if l2k else {}
    l1rid = l1_row.get("row_id")
    l2rid = l2_row.get("row_id")
    faces["db"] = {"L1": l1_row, "L2": l2_row}

    # ---- FACE C：主视图委派区树（默认折叠 + 展开见孙辈）----
    await asyncio.sleep(2)
    d0 = await ev(page, DELEGATED_ENTRIES_JS)
    keys0 = [i["key"] for i in d0.get("items", [])]
    faces["panel_default"] = d0
    faces["panel_default_assert"] = {
        "L1_visible": bool(l1rid) and l1rid in keys0,
        "L2_absent": bool(l2rid) and l2rid not in keys0,
        "depths": sorted({i.get("depth") for i in d0.get("items", [])}),
        "expand_L1": next((e for e in d0.get("expands", []) if e.get("key") == l1rid), None),
    }
    try:
        await page.screenshot(path=os.path.join(HERE, f"e9_nest2_live_closure2_{STAMP}_panel_default.png"), full_page=False)
    except Exception:  # noqa: BLE001
        pass
    if l1rid:
        try:
            loc = page.locator(f'[data-delegation-expand="{l1rid}"]').first
            await loc.scroll_into_view_if_needed(timeout=5000)
            await loc.click(timeout=10000)
            await asyncio.sleep(1.5)
        except Exception as e:  # noqa: BLE001
            faces["expand_click_err"] = f"{type(e).__name__}: {e}"[:160]
    d1 = await ev(page, DELEGATED_ENTRIES_JS)
    keys1 = [i["key"] for i in d1.get("items", [])]
    l2_item = next((i for i in d1.get("items", []) if i.get("key") == l2rid), None)
    faces["panel_expanded"] = d1
    faces["panel_expanded_assert"] = {
        "L2_visible": bool(l2rid) and l2rid in keys1,
        "L2_depth": (l2_item or {}).get("depth"),
        "expand_L1_state": next((e.get("expanded") for e in d1.get("expands", []) if e.get("key") == l1rid), None),
    }
    try:
        await page.screenshot(path=os.path.join(HERE, f"e9_nest2_live_closure2_{STAMP}_panel_expanded.png"), full_page=False)
    except Exception:  # noqa: BLE001
        pass

    # ---- FACE A：主视图块（仅直接子；L2 块缺席预期——主进程陈旧）----
    try:
        allb = await ev(page, STORE_ALL_SUB_BLOCKS_JS, timeout_ms=20000)
        sb = (allb or {}).get("blocks", [])
        faces["main_topic_blocks_by_child"] = {c: [b for b in sb if b.get("childSessionId") == c] for c in (l1rid, l2rid) if c}
    except Exception as e:  # noqa: BLE001
        faces["main_topic_blocks_by_child"] = {"err": str(e)[:120]}

    # ---- FACE B：L1 子视图（R4a：预期主进程陈旧 ⇒ L2 块缺席 → 不可判定登记）----
    if l1rid:
        try:
            loc = page.locator(f'[data-delegation-key="{l1rid}"]').first
            await loc.scroll_into_view_if_needed(timeout=5000)
            await loc.click(timeout=10000)
            await wait_for(page, SUBVIEW_STATE_JS + ".readonlyBadge > 0", timeout=20, desc="enter L1 subview")
            faces["subview_entered"] = True
            await asyncio.sleep(3)
            faces["subview_digest"] = await ev(page, SUBVIEW_DIGEST_JS)
            # c9：L2 块首见 + 状态轨迹轮询（UNKNOWN→终态；命中后另留 ≥8s 过渡观察窗）
            l2_transitions, hits = [], []
            t_first_hit = None
            for _i in range(40):  # c11：0.5s×40，命中后 +16 拍（8s）过渡窗
                try:
                    allb2 = await ev(page, STORE_ALL_SUB_BLOCKS_JS, timeout_ms=20000)
                    sb2 = (allb2 or {}).get("blocks", [])
                    hits = [b for b in sb2 if b.get("childSessionId") == l2rid] if l2rid else []
                except Exception as e:  # noqa: BLE001
                    faces["l1_view_store_err"] = str(e)[:120]
                    hits = []
                cur = [[b.get("id"), b.get("status"), b.get("topicId")] for b in hits]
                if not l2_transitions or l2_transitions[-1] != cur:
                    l2_transitions.append(cur)
                if hits:
                    if t_first_hit is None:
                        t_first_hit = _i
                    if _i >= t_first_hit + 16:
                        break
                await asyncio.sleep(0.5)  # c11：细粒度采样
            faces["l1_view_blocks_by_child"] = {l2rid: hits} if l2rid else {}
            faces["l2_status_transitions"] = l2_transitions
            faces["l2_blocks_final"] = hits
            try:
                faces["subview_dom"] = await ev(page, SUBVIEW_DOM_JS, timeout_ms=15000)
            except Exception as e:  # noqa: BLE001
                faces["subview_dom"] = {"err": str(e)[:120]}
            try:
                dx = await ev(page, DEXIE_SUB_BLOCKS_JS, timeout_ms=20000)
                faces["l1_dexie"] = {k: v for k, v in (dx or {}).items() if k in ("ok", "byTopic", "total")}
            except Exception as e:  # noqa: BLE001
                faces["l1_dexie"] = {"err": str(e)[:120]}
            try:
                await page.screenshot(path=os.path.join(HERE, f"e9_nest2_live_closure2_{STAMP}_faceB_l1sub.png"), full_page=False)
            except Exception:  # noqa: BLE001
                pass
            try:
                await click_rect_of(page, FIND_SUBVIEW_BACK_JS)
                await wait_for(page, SUBVIEW_STATE_JS + ".readonlyBadge === 0", timeout=20, desc="back")
                faces["subview_back"] = True
            except Exception:  # noqa: BLE001
                faces["subview_back"] = False
        except Exception as e:  # noqa: BLE001
            faces["subview_entered"] = False
            faces["subview_err"] = f"{type(e).__name__}: {e}"[:160]
    return faces


STORE_ALL_SUB_BLOCKS_JS = r"""(() => {
  const st = window.store.getState();
  const out = [];
  for (const b of Object.values(st.messageBlocks.entities || {})) {
    if (b && b.type === 'subagent') {
      out.push({ id: b.id, status: b.status, childSessionId: b.childSessionId || null,
                 topicId: (b.metadata && b.metadata.topicId) || null,
                 decision: (b.decision || '').slice(0, 50), createdAt: b.createdAt });
    }
  }
  return { ok: true, n: out.length, blocks: out };
})()"""

DEXIE_SUB_BLOCKS_JS = r"""(async () => {
  const open = (name) => new Promise((res, rej) => {
    const rq = indexedDB.open(name);
    rq.onsuccess = () => res(rq.result); rq.onerror = () => rej(rq.error);
  });
  const dbx = await open('CherryStudio');
  const all = await new Promise((res, rej) => {
    const rq = dbx.transaction('message_blocks', 'readonly').objectStore('message_blocks').getAll();
    rq.onsuccess = () => res(rq.result); rq.onerror = () => rej(rq.error);
  });
  const subs = (all || []).filter(b => b && b.type === 'subagent');
  const byTopic = {};
  for (const b of subs) {
    const t = (b.metadata && b.metadata.topicId) || '(none)';
    byTopic[t] = (byTopic[t] || 0) + 1;
  }
  return { ok: true, total: subs.length, byTopic };
})()"""


def _parse_iso_ms(s):
    """DB ISO 时间（UTC 'Z'）→ epoch 毫秒；失败 None。"""
    try:
        return datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp() * 1000
    except Exception:  # noqa: BLE001
        return None


def _sha16(path):
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()[:16]
    except Exception:  # noqa: BLE001
        return None


def _ps(cmd):
    import subprocess as _sp
    try:
        r = _sp.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True,
                    encoding="gbk", errors="replace", timeout=60)
        return (r.stdout or "").strip()
    except Exception as e:  # noqa: BLE001
        return f"err {e}"[:80]


def safe_port_owners():
    """c7：netstat 直解双栈 owner（去全量去重）——修基线 port_owners 的 PowerShell
    Hashtable ConvertTo-Json 序列化 bug（旧跑 parse_err ⇒ S9 从未真正被测）。"""
    import subprocess
    ports = {5173, 9333, 23334, 4096, 8770}
    acc = {p: set() for p in ports}
    try:
        r = subprocess.run(["netstat", "-ano", "-p", "tcp"], capture_output=True,
                           encoding="gbk", errors="replace", timeout=60)
        for ln in (r.stdout or "").splitlines():
            parts = ln.split()
            if len(parts) >= 5 and parts[0] == "TCP" and parts[3] == "LISTENING":
                local = parts[1]
                port_s = local.rsplit(":", 1)[-1]
                try:
                    port = int(port_s)
                except ValueError:
                    continue
                if port in ports:
                    acc[port].add(parts[4])
        return {str(p): sorted(acc[p]) for p in sorted(ports)}
    except Exception as e:  # noqa: BLE001
        return {"__err__": str(e)[:120]}


def _lookup_r4_log_evidence(not_before_ms=None):
    """c8：运行期 R4 执行痕迹——扫最新 app 日志，取 `delegation hot watch started` 与
    `F19 R4a: view delegation restore emitted` 末次出现时间（可选 not_before 过滤）。
    返回 {'hot_watch_started': [...ts], 'restore_emitted': [...ts], 'log_file': ...}；读失败如实记 err。"""
    out = {"log_file": None, "hot_watch_started": [], "restore_emitted": [], "err": None}
    try:
        logdir = os.path.expandvars(r"%APPDATA%\CherryStudioDev\logs")
        cands = [os.path.join(logdir, n) for n in os.listdir(logdir) if n.startswith("app.") and n.endswith(".log")]
        if not cands:
            out["err"] = "no app log"
            return out
        newest = max(cands, key=os.path.getmtime)
        out["log_file"] = newest
        with open(newest, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                if '"delegation hot watch started"' in line:
                    ts = line.split('"timestamp":"', 1)[-1].split('"', 1)[0] if '"timestamp":"' in line else "?"
                    out["hot_watch_started"].append(ts)
                elif '"F19 R4a: view delegation restore emitted"' in line:
                    ts = line.split('"timestamp":"', 1)[-1].split('"', 1)[0] if '"timestamp":"' in line else "?"
                    out["restore_emitted"].append(ts)
        out["hot_watch_started"] = out["hot_watch_started"][-5:]
        out["restore_emitted"] = out["restore_emitted"][-5:]
    except Exception as e:  # noqa: BLE001
        out["err"] = f"{type(e).__name__}: {e}"[:160]
    return out


async def main():
    doc = {"case": "e9_nest2_live_closure", "ts_start": time.strftime("%Y-%m-%d %H:%M:%S"),
           "attempts": [], "chain": None, "evidence": []}
    doc["instrument_meta"] = {
        "script": os.path.basename(__file__),
        "script_sha256_16": _sha16(os.path.abspath(__file__)),
        "presnap_sha256_16": _sha16(os.path.join(HERE, "e9_nest2_live.presnap.py")),
        "changes": ["c1 NEEDLE_L2 E9→E8 常量修复", "c2 closure 时间戳命名", "c3 节拍 1s",
                    "c4 reg_row_*_s（created_at 基准）", "c5 STRUCTURE_TAIL_S 收口",
                    "c6 结构兜底取证", "c7 netstat owner 直解", "c8 code_freshness 运行期证据",
                    "c9 post_faces L2 状态轨迹/Dexie/DOM 锚",
                    "c10 全量块×childSessionId 首见表（修 topicId 恒 null 假空）",
                    "c11 L2 块 0.5s 细采样", "c12 A2 先行", "c13 逐 attempt 核 owner 快照"],
    }
    doc["env_window"] = ensure_dev_window_visible()
    sc = {}
    async with cdp_lock("f19-e9-nest2-closure2", expected_seconds=2400):
        doc["pid_baseline"] = safe_port_owners()  # c13：baseline 移至锁内（测量窗口起点）
        async with pw_connect() as w:
            page = w.page
            sc["S1_connect"] = True
            st = await prepare(page, require_target_session=False)
            if not st.get("ok"):
                doc["verdict"] = f"当前不可判定（前置失败：{st.get('reason')}）"
                doc["instrument_selfcheck"] = sc
                json.dump(doc, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
                return doc
            sc["S4_kernel"] = isinstance(kernel_get("/session"), list)
            try:
                c = sqlite3.connect(f"file:{AGENTS_DB}?mode=ro", uri=True)
                sc["S4_agents_db"] = bool(list(c.execute("SELECT 1 FROM sessions LIMIT 1")))
                c.close()
            except Exception:  # noqa: BLE001
                sc["S4_agents_db"] = False
            sc["S2_store"] = bool(await ev(page, "(() => !!window.store)()"))
            await install_trust_probe(page)
            doc["active0"] = await ev(page, GET_ACTIVE_JS)

            for tag in ("A2", "A1", "A3"):  # c12：A2 先行（run 1 实证）
                try:
                    sub = await run_attempt(page, tag, sc, doc)
                except Exception as e:  # noqa: BLE001
                    sub = {"tag": tag, "fail_form": f"脚本异常: {type(e).__name__}: {e}"[:200]}
                sub.setdefault("kernel_pids", {})["at_end"] = (safe_port_owners().get("4096") or [])  # c13
                sc[f"S9_kernel_stable_{tag}"] = (
                    sub["kernel_pids"].get("at_send") == sub["kernel_pids"].get("at_end")
                    and bool(sub["kernel_pids"].get("at_send")))
                doc["attempts"].append(sub)
                json.dump(doc, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
                if sub.get("chain_ok"):
                    doc["chain"] = {k: sub.get(k) for k in
                                    ("tag", "sid_main", "t_send", "state", "db_rows",
                                     "main_topic_blocks_final", "block_status_tl", "ui_settled", "latency")}
                    try:
                        doc["faces"] = await post_faces(page, doc, sub)
                    except Exception as e:  # noqa: BLE001
                        doc["faces"] = {"err": f"{type(e).__name__}: {e}"[:200]}
                    json.dump(doc, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
                    break

            # c6：无 chain_ok 但结构在 ⇒ 结构兜底取证（faces 仍采；判据标注结构级）
            if "faces" not in doc:
                _struct = [a for a in doc["attempts"] if a.get("structure_ok")]
                if _struct:
                    doc["structure_fallback_tag"] = _struct[-1].get("tag")
                    try:
                        doc["faces"] = await post_faces(page, doc, _struct[-1])
                    except Exception as e:  # noqa: BLE001
                        doc["faces"] = {"err": f"{type(e).__name__}: {e}"[:200]}
                    json.dump(doc, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)

    # c8：运行期代码新鲜度（R4 是否在跑 = 日志执行痕迹，非 mtime 推断）
    _owners = safe_port_owners()
    _epid = ",".join(_owners.get("9333") or [])
    _kpid = ",".join(_owners.get("4096") or [])
    doc["code_freshness"] = {
        "electron_pid": _epid,
        "electron_start": _ps(f"$p=Get-Process -Id {_epid} -ErrorAction SilentlyContinue;"
                              f" if ($p) {{ $p.StartTime.ToString('yyyy-MM-dd HH:mm:ss') }} else {{ 'gone' }}"),
        "kernel_pid": _kpid,
        "out_main_index_mtime": (lambda p: __import__('time').strftime('%Y-%m-%d %H:%M:%S', __import__('time').localtime(__import__('os').path.getmtime(p)))
                                 if __import__('os').path.exists(p) else 'missing')(r"d:\eureka_agent\cherry-studio-v1.9\out\main\index.js"),
        "r4_runtime_evidence": _lookup_r4_log_evidence(),
    }
    _r4ev = doc["code_freshness"]["r4_runtime_evidence"]
    doc["code_freshness"]["verdict"] = (
        "R4 已入运行例（运行期实证：hot watch started / restore emitted 见 r4_runtime_evidence）"
        if (_r4ev.get("hot_watch_started") or _r4ev.get("restore_emitted"))
        else "当前不可判定（运行日志未见 R4 执行痕迹）")

    # ---- verdicts：机判（数字来源逐项标注） ----
    _fa = (doc.get("faces") or {})
    _primary = next((a for a in doc["attempts"] if a.get("chain_ok")), None) or (doc["attempts"][-1] if doc.get("attempts") else None)
    _lat = (_primary or {}).get("latency") or {}
    _dom_tl = (_primary or {}).get("dom_timeline") or []
    _running_sampled = any(
        (isinstance(t[1], int) and t[1] > 0) or (t[2] not in (None, "0")) or
        (isinstance(t[3], dict) and t[3].get("running") not in (None, "0"))
        for t in _dom_tl if isinstance(t, list) and len(t) >= 4)
    _reg_l1 = _lat.get("reg_row_L1_s", _lat.get("reg_L1_s"))
    _reg_l2 = _lat.get("reg_row_L2_s", _lat.get("reg_L2_s"))
    _blk_l1 = _lat.get("block_L1_createdAt_s", _lat.get("block_L1_s"))
    _pd = _fa.get("panel_default_assert") or {}
    _pe = _fa.get("panel_expanded_assert") or {}
    _l2rid = ((_fa.get("db") or {}).get("L2") or {}).get("row_id")
    _l1rid = ((_fa.get("db") or {}).get("L1") or {}).get("row_id")
    _l1view = ((_fa.get("l1_view_blocks_by_child") or {}).get(_l2rid) or []) if _l2rid else []
    _dexie_topic = ((_fa.get("l1_dexie") or {}).get("byTopic") or {}).get(f"agent-session:{_l1rid}") if _l1rid else None
    _subdom = _fa.get("subview_dom") or {}
    _l2_status = [b.get("status") for b in _l1view]
    doc["verdicts"] = {
        "R4b_live": ("PASS" if (_pd.get("L1_visible") and _pd.get("L2_absent")
                               and (_pd.get("expand_L1") or {}).get("expanded") == "false"
                               and _pe.get("L2_visible") and _pe.get("L2_depth") == "2"
                               and _pe.get("expand_L1_state") == "true") else "FAIL/检查"),
        "R4c_live": {
            "verdict": ("PASS" if (isinstance(_reg_l1, (int, float)) and _reg_l1 < 2
                                   and isinstance(_reg_l2, (int, float)) and _reg_l2 < 2
                                   and isinstance(_blk_l1, (int, float)) and _blk_l1 < 2
                                   and _running_sampled) else "FAIL/未达成（或数据不足，详见数字）"),
            "primary_tag": (_primary or {}).get("tag"),
            "kernel_stable_in_window": sc.get(f"S9_kernel_stable_{(_primary or {}).get('tag')}"),
            "reg_row_L1_s": _reg_l1, "reg_row_L2_s": _reg_l2,
            "block_L1_s": _blk_l1, "block_L1_status0": _lat.get("block_L1_status0"),
            "block_L1_id": _lat.get("block_L1_id"),
            "running_sampled": _running_sampled,
            "old_path_compare": {"old_reg_L1_s": 15.83, "old_reg_L2_s": 26.98},
        },
        "R4a_live": {
            "verdict": ("PASS（三面齐产）" if (_l1view and _dexie_topic and
                                              ((_subdom.get("delegated_blocks") or 0) > 0
                                               or (_subdom.get("third_state_anchor") or 0) > 0))
                        else ("块在场（部分面缺，详见 faces）" if _l1view else "未达成/未判定（详见 faces）")),
            "l2_store_blocks_n": len(_l1view),
            "l2_status_final": _l2_status,
            "l2_status_transitions": _fa.get("l2_status_transitions"),
            "dexie_l1_topic_n": _dexie_topic,
            "subview_dom": _subdom,
            "note": "第三态语义 = MessageBlockStatus.UNKNOWN（逐字保持）；C4 核态对账后应转终态 DONE",
        },
    }
    doc["pid_final"] = safe_port_owners()
    sc["S9_no_kernel_restart"] = (doc["pid_baseline"].get("4096") == doc["pid_final"].get("4096")
                                  and bool(doc["pid_baseline"].get("4096")))
    doc["instrument_selfcheck"] = sc
    ok_tags = [a["tag"] for a in doc["attempts"] if a.get("chain_ok")]
    doc["mechanism_usable"] = bool(ok_tags)
    doc["ts_end"] = time.strftime("%Y-%m-%d %H:%M:%S")
    json.dump(doc, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    log(f"written {OUT}")
    return doc


if __name__ == "__main__":
    d = asyncio.run(main())
    print(json.dumps({k: d.get(k) for k in ("mechanism_usable", "instrument_selfcheck", "verdict")},
                     ensure_ascii=False, indent=1))
    for a in d.get("attempts", []):
        print(a["tag"], "chain_ok=", a.get("chain_ok"), "fail=", a.get("fail_form"))
        stt = a.get("state") or {}
        print("  parent=", (stt.get("parent") or {}).get("id"), "L1=", (stt.get("L1") or {}).get("id"),
              "L2=", (stt.get("L2") or {}).get("id"), "L2_needle=", stt.get("L2_needle"),
              "terms=", stt.get("L2_term"), stt.get("L1_term"), stt.get("parent_term"))
        print("  blocks_tl=", a.get("block_status_tl"))
