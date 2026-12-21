# -*- coding: utf-8 -*-
"""e8nest · F19 支线「嵌套委派呈现实证」· Phase1 构造：深度 2 链 主→L1(eureka)→L2(eureka)。

目的：经 cherry dev 渲染层（CDP 9333 + playwright trusted 输入，F19-B-3 同族）向**新建主会话**
注入含 needle 的两级委派提示词（C-1-1：委派动词数=层数，2 动词 ⇒ L1+L2 两层子会话），
L2 叶子任务 = 回复含 NEEDLE-E8NEST-L2。核侧逐轮反查（/session parentID 链 + /message needle）。

判据（构造成功 = chain_ok）：
  parent needle 核侧可检索 ∧ L1(parentID=主) ∧ L2(parentID=L1) ∧ L2 消息含 NEEDLE-L2
  ∧ L1/L2/主 三层核终态（last assistant completed）。
失败形态登记：F1 发送未达核 / F2 主未委派 / F3 L1 展平（自答）/ F4 L2 空回无 needle / F5 超时。
重试 ≤2 轮（A2/A3 简化提示词）。

器械自检（C-2-1）：S1 connect / S2 store / S4 kernel+db / S5 新会话建立 / S7 trusted 输入 /
  S-inject needle 核侧可检索 / S9 全程 4096 owner PID 不变（零进程操作）。
纯观测探针：零进程操作、零 dev 重启；证据前缀 test_reports/f19_live/e8nest_*。
"""
import asyncio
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
from e6c_restored_construct import type_into_textarea_robust, port_owners  # noqa: E402

CORE = "http://127.0.0.1:4096"
AGENTS_DB = os.path.expandvars(r"%APPDATA%\CherryStudioDev\Data\agents.db")
OUT = os.path.join(HERE, "e8nest_construct.json")
NEEDLE_L2 = "NEEDLE-E8NEST-L2"
DEADLINE_S = 540  # 单尝试总窗（3 层 LLM 回合实测底噪 ~2-4min，×2 安全余量）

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
    needle = f"E8NEST-{tag}"

    st = {"parent": None, "L1": None, "L2": None, "L2_needle": False,
          "L2_term": False, "L1_term": False, "parent_term": False}
    dom_tl, block_tl = [], []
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
            bb = await ev(page, STORE_BLOCKS_JS.replace("__TOPIC__", json.dumps(topic)), timeout_ms=8000)
            for b in bb.get("blocks", []):
                key = (b["id"], b["status"])
                if not block_tl or block_tl[-1] != key:
                    block_tl.append(key)
        except Exception:  # noqa: BLE001
            pass
        # 收口判定
        if (st["parent"] and st["L1"] and st["L2"] and st["L2_needle"]
                and st["L2_term"] and st["L1_term"] and st["parent_term"]):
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
        await asyncio.sleep(3)

    evs = (await get_trust_events(page))[tm:]
    tr = trust_summary(evs)
    sub["trusted_input"] = {"keydown": (tr.get("by_type", {}).get("keydown", {}).get("trusted") or 0),
                            "input": (tr.get("by_type", {}).get("input", {}).get("trusted") or 0)}
    sc[f"S7_trusted_{tag}"] = (sub["trusted_input"]["input"] or 0) > 0
    sc[f"S_inject_{tag}"] = bool(st["parent"])
    sub["state"] = st
    sub["dom_timeline"] = dom_tl
    sub["block_status_tl"] = [[k[0], k[1]] for k in block_tl]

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

    # 回合 UI 收口观察（不阻断）
    try:
        await wait_for(page, LOADING_STATE_JS + ".loadingTrue.length === 0", timeout=45,
                       desc="turn settle")
        sub["ui_settled"] = True
    except TimeoutError:
        sub["ui_settled"] = False
    return sub


def safe_port_owners():
    """port_owners 防崩包装（PowerShell 慢时降级为单端口 PID）。"""
    try:
        return port_owners()
    except Exception as e:  # noqa: BLE001
        import subprocess
        out = {"__wrap_err__": str(e)[:120]}
        try:
            r = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "(Get-NetTCPConnection -State Listen -LocalPort 4096 -ErrorAction SilentlyContinue"
                 " | Select-Object -ExpandProperty OwningProcess -Unique) -join ','"],
                capture_output=True, encoding="gbk", errors="replace", timeout=90)
            out["4096"] = (r.stdout or "").split(",")
        except Exception as e2:  # noqa: BLE001
            out["4096"] = {"err": str(e2)[:100]}
        return out


async def main():
    doc = {"case": "e8nest_construct", "ts_start": time.strftime("%Y-%m-%d %H:%M:%S"),
           "attempts": [], "chain": None, "evidence": []}
    doc["env_window"] = ensure_dev_window_visible()
    doc["pid_baseline"] = safe_port_owners()
    sc = {}
    async with cdp_lock("f19-e8nest-construct", expected_seconds=1800):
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

            for tag in ("A1", "A2", "A3"):
                try:
                    sub = await run_attempt(page, tag, sc, doc)
                except Exception as e:  # noqa: BLE001
                    sub = {"tag": tag, "fail_form": f"脚本异常: {type(e).__name__}: {e}"[:200]}
                doc["attempts"].append(sub)
                json.dump(doc, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
                if sub.get("chain_ok"):
                    doc["chain"] = {k: sub.get(k) for k in
                                    ("tag", "sid_main", "t_send", "state", "db_rows",
                                     "main_topic_blocks_final", "block_status_tl", "ui_settled")}
                    break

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
