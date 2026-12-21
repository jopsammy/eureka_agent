# -*- coding: utf-8 -*-
"""e8nest · F19 支线「嵌套委派呈现实证」· Phase2 呈现三面取证（A 主视图 / B L1子会话视图 / C 委派区）。

输入 = e8nest_construct.json（A1 链：sid_main / parent / L1 / L2 kernel id）。
每面带器械自检（C-2-1）：DOM 锚点命中数 / 注入类核侧可检索 / reload·进入类状态翻转。
对账面：agents.db sessions 表 L1/L2 行（parent 链+登记时间）+ Dexie message_blocks 按会话分桶
+ blackbox 会话环（通道②，可选）。零进程操作、零 dev 重启。
"""
import asyncio
import json
import os
import sqlite3
import subprocess
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
F16 = os.path.abspath(os.path.join(HERE, "..", "f16_live"))
sys.path.insert(0, F16)
sys.path.insert(0, os.path.join(F16, "pw_probe"))

from e5_case_lib import _assert, ensure_dev_window_visible, expect_assert, record  # noqa: E402
from pw_lib import pw_connect, ev, log  # noqa: E402
from pw_e2lib import (  # noqa: E402
    GET_ACTIVE_JS, prepare, install_trust_probe, wait_for, click_selector,
    SUBVIEW_STATE_JS, GROUP_STATE_JS, BLOCK_STATE_JS, LOADING_STATE_JS,
)
from e2_human_input import cdp_lock  # noqa: E402

CORE = "http://127.0.0.1:4096"
AGENTS_DB = os.path.expandvars(r"%APPDATA%\CherryStudioDev\Data\agents.db")
CONS = os.path.join(HERE, "e8nest_construct.json")
OUT = os.path.join(HERE, "e8nest_faces.json")

STORE_ALL_SUB_BLOCKS_JS = r"""(() => {
  const st = window.store.getState();
  const out = [];
  for (const b of Object.values(st.messageBlocks.entities || {})) {
    if (b && b.type === 'subagent') {
      out.push({ id: b.id, status: b.status, childSessionId: b.childSessionId || null,
                 childKernelSessionId: (b.metadata && b.metadata.childKernelSessionId) || null,
                 topicId: (b.metadata && b.metadata.topicId) || null,
                 parentSessionId: b.parentSessionId || null,
                 decision: (b.decision || '').slice(0, 50),
                 name: (b.subagent && b.subagent.name) || null,
                 createdAt: b.createdAt });
    }
  }
  return { ok: true, n: out.length, blocks: out };
})()"""

TOPIC_MSG_COUNT_JS = r"""(() => {
  const st = window.store.getState();
  const byTopic = st.messages.messageIdsByTopic || {};
  const pick = {};
  for (const t of Object.keys(byTopic)) {
    if (__MATCH__) pick[t] = (byTopic[t] || []).length;
  }
  return { pick, all_topics_n: Object.keys(byTopic).length };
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
  const detail = subs.slice(-12).map(b => ({ id: b.id, status: b.status,
    childSessionId: b.childSessionId || null, topicId: (b.metadata && b.metadata.topicId) || null,
    name: (b.subagent && b.subagent.name) || null }));
  return { ok: true, total: subs.length, byTopic, detail };
})()"""

DELEGATED_ENTRIES_JS = r"""(() => {
  const qs = Array.from(document.querySelectorAll('[data-delegation-role]'));
  const items = qs.map(e => ({
    role: e.getAttribute('data-delegation-role'),
    depth: e.getAttribute('data-delegation-depth'),
    key: e.getAttribute('data-delegation-key'),
    title: e.getAttribute('title'),
    text: (e.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 40),
    rect: (r => ({ x: r.x, y: r.y, w: r.width, h: r.height }))(e.getBoundingClientRect()),
  }));
  return { n: items.length, items,
    sections: Array.from(document.querySelectorAll('[data-delegation-section]'))
      .map(e => e.getAttribute('data-delegation-section')),
    delegatedEmpty: document.querySelectorAll('[data-testid="delegated-empty"]').length,
    foldToggles: document.querySelectorAll('[data-testid="delegated-fold-toggle"]').length };
})()"""

RUNBAR_JS = r"""(() => {
  const bar = document.querySelector('[data-gov-block="delegated-running"]');
  if (!bar) return { n: 0 };
  return { n: 1, count: bar.getAttribute('data-delegated-running-count'),
           items: Array.from(bar.querySelectorAll('[data-delegated-running-item]'))
             .map(e => e.getAttribute('data-delegated-running-item')) };
})()"""

def needle_dom_js(needle):
    return ("(() => { const body = document.body.textContent || ''; const idx = body.indexOf(%s);"
            " return { present: idx >= 0, n: body.split(%s).length - 1 }; })()"
            % (json.dumps(needle), json.dumps(needle)))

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


def kernel_get(path, timeout=6):
    try:
        with urllib.request.urlopen(f"{CORE}{path}", timeout=timeout) as r:
            return json.loads(r.read())
    except Exception as e:  # noqa: BLE001
        return {"__err__": str(e)[:120]}


def needle_in(kernel_id, needle):
    d = kernel_get(f"/session/{kernel_id}/message")
    if isinstance(d, dict) and d.get("__err__"):
        return False
    msgs = d if isinstance(d, list) else (d.get("messages") or [])
    return any(needle in json.dumps(m, ensure_ascii=False) for m in msgs)


def db_all_rows():
    try:
        c = sqlite3.connect(f"file:{AGENTS_DB}?mode=ro", uri=True)
        rows = list(c.execute(
            "SELECT id, agent_type, name, agent_session_id, parent_session_id, source, created_at "
            "FROM sessions ORDER BY created_at DESC LIMIT 120"))
        c.close()
        return [dict(zip(("row_id", "agent_type", "name", "kernel", "parent_row", "source", "created_at"), r))
                for r in rows]
    except Exception as e:  # noqa: BLE001
        return [{"__err__": str(e)[:120]}]


def pid4096():
    r = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "(Get-NetTCPConnection -State Listen -LocalPort 4096 -ErrorAction SilentlyContinue"
         " | Select-Object -ExpandProperty OwningProcess -Unique) -join ','"],
        capture_output=True, encoding="gbk", errors="replace", timeout=90)
    return (r.stdout or "").strip()


async def activate(page, sid, doc, key):
    cur = await ev(page, GET_ACTIVE_JS)
    if cur.get("sessionId") == sid:
        return {"ok": True, "via": "already"}
    try:
        loc = page.locator(f'[data-rfd-drag-handle-draggable-id="{sid}"]').first
        await loc.scroll_into_view_if_needed(timeout=5000)
        await loc.click(timeout=10000)
        await wait_for(page,
                       f"(() => {{ const c = window.store.getState().runtime.chat;"
                       f" return c.activeSessionIdMap[c.activeAgentId] === {json.dumps(sid)}; }})()",
                       timeout=15, desc=f"active={sid}")
        return {"ok": True, "via": "click"}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "err": f"{type(e).__name__}: {e}"[:200]}


async def main():
    cons = json.load(open(CONS, encoding="utf-8"))
    ch = cons.get("chain") or {}
    st_c = ch.get("state") or {}
    sid_main = ch.get("sid_main")
    kparent, kL1, kL2 = (st_c.get("parent") or {}).get("id"), (st_c.get("L1") or {}).get("id"), (st_c.get("L2") or {}).get("id")
    needle_main = f"E8NEST-{ch.get('tag')}" if ch.get("tag") else "E8NEST-A1"
    doc = {"case": "e8nest_faces", "ts_start": time.strftime("%Y-%m-%d %H:%M:%S"),
           "ids": {"sid_main": sid_main, "kernel_parent": kparent, "kernel_L1": kL1, "kernel_L2": kL2},
           "A": {}, "B": {}, "C": {}, "recon": {}, "evidence": []}
    evd = doc["evidence"]
    doc["env_window"] = ensure_dev_window_visible()
    doc["pid4096_start"] = pid4096()
    sc = {}

    # ---- DB 前置对账（UI 操作前）----
    rows = db_all_rows()
    by_kernel = {}
    for r in rows:
        if isinstance(r, dict) and r.get("kernel"):
            by_kernel.setdefault(r["kernel"], []).append(r)
    doc["recon"]["db_rows_for_chain"] = {k: by_kernel.get(k) for k in (kparent, kL1, kL2)}
    sc["S4_db_readable"] = isinstance(rows[0], dict) and "__err__" not in rows[0]

    async with cdp_lock("f19-e8nest-faces", expected_seconds=900):
        async with pw_connect() as w:
            page = w.page
            sc["S1_connect"] = True
            st = await prepare(page, require_target_session=False)
            if not st.get("ok"):
                doc["verdict"] = f"当前不可判定（前置失败：{st.get('reason')}）"
                doc["instrument_selfcheck"] = sc
                json.dump(doc, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
                return doc
            await install_trust_probe(page)
            # 注入类自检：needle 核侧可检索
            sc["S_inject_parent_needle"] = needle_in(kparent, needle_main) if kparent else False
            sc["S_inject_L2_needle"] = needle_in(kL2, "NEEDLE-E8NEST-L2") if kL2 else False

            # ================= FACE A：主对话视图 =================
            act = await activate(page, sid_main, doc, "A")
            doc["A"]["activate"] = act
            await asyncio.sleep(4)  # 消息回灌窗
            sc["S_A_active"] = act.get("ok")
            A = doc["A"]
            A["runbar"] = await ev(page, RUNBAR_JS)
            A["group"] = await ev(page, GROUP_STATE_JS)
            # 虚拟化兜底：消息流内搜委派组（㉑）
            if not (A["group"] or {}).get("group"):
                from pw_e2lib import scroll_search_gov_group
                A["scroll_search"] = await scroll_search_gov_group(page)
                A["group"] = await ev(page, GROUP_STATE_JS)
            A["blocks_head"] = await ev(page, BLOCK_STATE_JS)
            A["needle_in_dom"] = await ev(page, needle_dom_js(needle_main))
            A["needleL2_in_dom"] = await ev(page, needle_dom_js("NEEDLE-E8NEST-L2"))
            A["store_all_sub_blocks"] = await ev(page, STORE_ALL_SUB_BLOCKS_JS)
            A["topic_msg_counts"] = await ev(page, TOPIC_MSG_COUNT_JS.replace(
                "__MATCH__", f"t === 'agent-session:{sid_main}' || t.includes({json.dumps(sid_main)})"))
            A["delegated_entries"] = await ev(page, DELEGATED_ENTRIES_JS)
            try:
                await page.screenshot(path=os.path.join(HERE, "e8nest_faceA_main.png"), full_page=False)
                A["screenshot"] = "e8nest_faceA_main.png"
            except Exception as e:  # noqa: BLE001
                A["screenshot"] = f"err {e}"[:80]
            # A 面器械自检：锚点命中（组/块/状态条/委派区任一>0）或 Dexie 差分定性
            A["dexie"] = await ev(page, DEXIE_SUB_BLOCKS_JS, timeout_ms=20000)
            sc["S_A_dom_anchor"] = bool((A["group"] or {}).get("group")
                                        or (A["store_all_sub_blocks"] or {}).get("n")
                                        or (A["delegated_entries"] or {}).get("n")
                                        or (A["runbar"] or {}).get("n"))

            # ================= FACE C：主会话委派区（先于 B，因 B 进出会改侧栏态）=================
            C = doc["C"]
            C["main_view_entries"] = A["delegated_entries"]
            l1_rows = (doc["recon"]["db_rows_for_chain"] or {}).get(kL1) or []
            l2_rows = (doc["recon"]["db_rows_for_chain"] or {}).get(kL2) or []
            l1_row_id = l1_rows[0]["row_id"] if l1_rows else None
            l2_row_id = l2_rows[0]["row_id"] if l2_rows else None
            C["db"] = {"L1_row": l1_rows[:1], "L2_row": l2_rows[:1]}
            ents = (A["delegated_entries"] or {}).get("items") or []
            C["entry_for_L1"] = [e for e in ents if (l1_row_id and e.get("key") == l1_row_id)
                                 or "eureka" in (e.get("title") or "").lower()
                                 or "E8NEST" in (e.get("text") or "") or "relay" in (e.get("text") or "")]
            C["entry_for_L2"] = [e for e in ents if l2_row_id and e.get("key") == l2_row_id]
            C["flat_vs_hier"] = {
                "entries_n": len(ents),
                "depths": sorted({e.get("depth") for e in ents}),
                "roles": sorted({e.get("role") for e in ents}),
                "titles": [e.get("title") for e in ents],
            }

            # ================= FACE B：L1 子会话视图 =================
            B = doc["B"]
            ent = (C["entry_for_L1"] or [None])[0]
            B["entry_used"] = ent
            if ent:
                try:
                    loc = page.locator(f'[data-delegation-key="{ent["key"]}"]').first
                    await loc.scroll_into_view_if_needed(timeout=5000)
                    await loc.click(timeout=10000)
                except Exception as e:  # noqa: BLE001
                    B["enter_click"] = {"err": f"{type(e).__name__}: {e}"[:200]}
                try:
                    await wait_for(page, SUBVIEW_STATE_JS + ".readonlyBadge > 0", timeout=20, desc="enter L1 subview")
                    B["entered"] = True
                except TimeoutError:
                    B["entered"] = False
                if B.get("entered"):
                    sc["S_B_entered"] = True
                    await asyncio.sleep(3)  # 子视图回灌
                    B["subview_state"] = await ev(page, SUBVIEW_STATE_JS)
                    B["group_in_L1"] = await ev(page, GROUP_STATE_JS)
                    if not (B["group_in_L1"] or {}).get("group"):
                        from pw_e2lib import scroll_search_gov_group
                        B["scroll_search"] = await scroll_search_gov_group(page)
                        B["group_in_L1"] = await ev(page, GROUP_STATE_JS)
                    B["blocks_head_in_L1"] = await ev(page, BLOCK_STATE_JS)
                    B["needle_in_L1_dom"] = await ev(page, needle_dom_js("NEEDLE-E8NEST-L2"))
                    B["L1_prompt_frag_in_dom"] = await ev(page, needle_dom_js("subagent_type=eureka"))
                    B["digest"] = await ev(page, SUBVIEW_DIGEST_JS)
                    B["store_all_sub_blocks_in_L1"] = await ev(page, STORE_ALL_SUB_BLOCKS_JS)
                    B["delegated_entries_in_subview"] = await ev(page, DELEGATED_ENTRIES_JS)
                    want_list = [f"agent-session:{sid_main}"] + ([f"agent-session:{l1_row_id}"] if l1_row_id else [])
                    B["topic_msg_counts_in_subview"] = await ev(page, TOPIC_MSG_COUNT_JS.replace(
                        "__MATCH__", json.dumps(want_list) + ".includes(t)"))
                    try:
                        await page.screenshot(path=os.path.join(HERE, "e8nest_faceB_l1sub.png"), full_page=False)
                        B["screenshot"] = "e8nest_faceB_l1sub.png"
                    except Exception as e:  # noqa: BLE001
                        B["screenshot"] = f"err {e}"[:80]
                    sc["S_B_dom_anchor"] = bool((B["group_in_L1"] or {}).get("group")
                                                or (B["store_all_sub_blocks_in_L1"] or {}).get("n")
                                                or (B["digest"] or {}).get("leaf_n"))
                    # 退出回主视图
                    from pw_e2lib import FIND_SUBVIEW_BACK_JS, click_rect_of
                    B["back_click"] = await click_rect_of(page, FIND_SUBVIEW_BACK_JS)
                    try:
                        await wait_for(page, SUBVIEW_STATE_JS + ".readonlyBadge === 0", timeout=20, desc="back to main")
                        B["returned"] = True
                    except TimeoutError:
                        B["returned"] = False
            else:
                B["entered"] = False
                B["note"] = "无 L1 委派区条目（DB 无行 + 无块面条目）→ 子视图无 UI 入口"

            # ---- blackbox 会话环（通道②，可选）----
            try:
                ring_js = ("(async () => { try { const s = await window.api.blackbox.getSnapshot();"
                           " const ring = s.sessionRing || {}; const ss = ring.sessions || [];"
                           f" const want = [{json.dumps(kL1)}, {json.dumps(kL2)}, {json.dumps(kparent)}];"
                           " return { totalCount: ring.totalCount,"
                           "  matched: ss.filter(x => want.includes(x.kernelId || x.id || (x.session && x.session.id)))"
                           "   .map(x => ({ id: x.kernelId || x.id || (x.session && x.session.id),"
                           "     title: String(x.title || (x.session && x.session.title) || '').slice(0, 40),"
                           "     parent: x.parentKernelId || x.parentId || (x.session && x.session.parentID) || null })) };"
                           " } catch (e) { return { err: String(e).slice(0,150) }; } })()")
                doc["recon"]["blackbox_ring"] = await ev(page, ring_js, timeout_ms=20000)
            except Exception as e:  # noqa: BLE001
                doc["recon"]["blackbox_ring"] = {"err": str(e)[:150]}

    # ---- 终局 DB 对账（延后登记检查）----
    rows2 = db_all_rows()
    by_kernel2 = {}
    for r in rows2:
        if isinstance(r, dict) and r.get("kernel"):
            by_kernel2.setdefault(r["kernel"], []).append(r)
    doc["recon"]["db_rows_for_chain_final"] = {k: by_kernel2.get(k) for k in (kparent, kL1, kL2)}
    doc["recon"]["db_rows_created_after_tsend"] = [
        r for r in rows2 if isinstance(r, dict) and r.get("created_at", "") > "2026-10-06T08:41:00"]
    doc["pid4096_end"] = pid4096()
    sc["S9_no_kernel_restart"] = bool(doc["pid4096_start"]) and doc["pid4096_start"] == doc["pid4096_end"]
    doc["instrument_selfcheck"] = sc

    # ---- 红先证（反事实，期望 AssertionError）----
    r1 = expect_assert(lambda: _assert(not sc.get("S_inject_parent_needle"), "counterfactual: needle 未达核"),
                       "②RED(断言 needle 未达核)", evd)
    r2 = expect_assert(lambda: _assert(kL2 is None, "counterfactual: 无 L2"),
                       "②RED(断言链无 L2)", evd)
    ents_n = ((C.get("main_view_entries") or {}).get("n") or 0)
    r3 = expect_assert(lambda: _assert(ents_n == 0 and not sc.get("S_A_dom_anchor"),
                                       "counterfactual: 主视图无任何委派锚点"),
                       "②RED(断言主视图零锚点)", evd)
    doc["redgreen"] = {"red_all": bool(r1 and r2 and r3), "reds": [r1, r2, r3]}
    doc["ts_end"] = time.strftime("%Y-%m-%d %H:%M:%S")
    json.dump(doc, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    log(f"written {OUT}")
    return doc


if __name__ == "__main__":
    d = asyncio.run(main())
    ids = d.get("ids", {})
    print(json.dumps({"ids": ids, "selfcheck": d.get("instrument_selfcheck"),
                      "A_group": (d.get("A", {}).get("group")),
                      "A_blocks_store_n": ((d.get("A", {}).get("store_all_sub_blocks") or {}).get("n")),
                      "C": (d.get("C", {}).get("flat_vs_hier")),
                      "B_entered": d.get("B", {}).get("entered"),
                      "B_note": d.get("B", {}).get("note"),
                      "redgreen": d.get("redgreen")}, ensure_ascii=False, indent=1))
