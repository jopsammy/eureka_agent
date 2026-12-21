# -*- coding: utf-8 -*-
"""F19 Task6 补跑批（e6b）· B5 窗口融合采集（v2 修订）。

修订点（vs v1）：
  - 父 kernel 会话发现 = needle 核侧反查（提示词含唯一 needle F19E6B-R{n}，扫根会话消息面）——
    兼作 S3 注入类自检（注入内容核侧可检索）；移除臆造 IPC。
  - 子块匹配 = metadata.childKernelSessionId 直配 OR agents.db（实例 Data）childSessionId→kernel 活映射兜底。
  - 新建会话失败 ⇒ 中止（不污染 F17 并发会话）；按钮发现放宽（多候选依次试）。
判据同 v1（V2.1/V2.4/V5.1/V5.4/V1.1-live + case2 时延标定）。零进程操作、零重启。
"""
import asyncio
import json
import os
import sqlite3
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
F16 = os.path.abspath(os.path.join(HERE, "..", "f16_live"))
sys.path.insert(0, F16)
sys.path.insert(0, os.path.join(F16, "pw_probe"))

from e1_tracing_frames import extract_frames, pick_presented_frames  # noqa: E402
from e1_cdp_lib import ANIM_START_JS, ANIM_STOP_JS  # noqa: E402
from e5_case_lib import _assert, expect_assert, record, ensure_dev_window_visible  # noqa: E402
from pw_lib import pw_connect, ev, log  # noqa: E402
from pw_e2lib import (  # noqa: E402
    GET_ACTIVE_JS, prepare, type_into_textarea, press_enter, wait_for,
    install_trust_probe, get_trust_events, trust_summary,
)
from e2_human_input import cdp_lock  # noqa: E402

CORE = "http://127.0.0.1:4096"
OUT = os.path.join(HERE, "e6b_b5_live_rounds.json")
TRACE_PATH = os.path.join(HERE, "e6b_b5_trace.json")
E3_CATEGORIES = "devtools.timeline,cc,viz,gpu,disabled-by-default-cc.debug,blink.user_timing"
ROUNDS = 5
PROMPT_TPL = ("【F19E6B-R{n}】请立即用 task 工具委派一个 subagent_type=general 的子代理，"
              "任务原文=『只回答大写 PONG-R{n}，不要读文件不要执行命令，直接返回』。"
              "拿到子代理结果后，你的最终回复只写：DONE-R{n} = <子代理的原文回答>。除此之外什么都不要做。")
AGENTS_DB = r"D:\eureka_agent\test_reports\f17_userdata\Data\agents.db"

GET_HISTORY_JS = r"""(async () => {
  if (!window.electron || !window.electron.ipcRenderer) return { ok: false, reason: 'ipc-absent' };
  const raw = await window.electron.ipcRenderer.invoke('agent-message:get-history', { sessionId: __SID__ });
  if (Array.isArray(raw)) return { ok: true, status: 'legacy-array', messages: raw };
  if (raw && typeof raw === 'object' && typeof raw.status === 'string') {
    return { ok: true, status: raw.status, reason: raw.reason || null,
             messages: Array.isArray(raw.messages) ? raw.messages : [] };
  }
  return { ok: false, reason: 'malformed-envelope' };
})()"""

MY_BLOCKS_JS = r"""(() => {
  const st = window.store.getState();
  const out = [];
  for (const b of Object.values(st.messageBlocks.entities || {})) {
    if (b && b.type === 'subagent') {
      out.push({ id: b.id, status: b.status, decision: (b.decision || null),
                 childSessionId: b.childSessionId || null,
                 childKernelSessionId: (b.metadata && b.metadata.childKernelSessionId) || null,
                 createdAt: b.createdAt, updatedAt: b.updatedAt || null,
                 topicId: (b.metadata && b.metadata.topicId) || null });
    }
  }
  return { ok: true, now: Date.now(), blocks: out };
})()"""

DOM_BUCKETS_JS = r"""(() => {
  const qa = (s) => Array.from(document.querySelectorAll(s));
  const leaf = (t) => qa('*').filter(e => e.children.length === 0 && (e.textContent || '').trim() === t).length;
  return {
    third_state_anchor: qa('[data-delegation-third-state="restored-unknown"]').length,
    third_state_text: qa('*').filter(e => e.children.length === 0 && ((e.textContent || '').trim().startsWith('历史重放'))).length,
    failed_text: leaf('委派异常'),
    delegating_text: qa('*').filter(e => e.children.length === 0 && /正在被委派/.test((e.textContent || '').trim())).length,
    delegation_groups: qa('[data-gov-block="delegation-group"]').length,
    delegated_blocks: qa('[data-gov-block="delegated-block"]').length,
    delegated_entries: qa('[data-delegation-role]').length,
  };
})()"""

NEW_SESSION_CAND_JS = r"""(() => {
  const bs = Array.from(document.querySelectorAll('button'));
  const cand = [];
  bs.forEach((b, i) => {
    const t = (b.textContent || '').trim();
    const ti = (b.getAttribute('title') || '').trim();
    const aria = (b.getAttribute('aria-label') || '').trim();
    if (/^(新建会话|新建|添加会话|New (Chat|Session))$/i.test(t) || /^(新建会话|添加会话|New Session)$/i.test(ti)
        || /new.*(session|chat)/i.test(aria) || /^(新建会话|添加会话|New Session)$/.test(aria)) {
      cand.push({ idx: i, text: t.slice(0, 20), title: ti, aria });
    }
  });
  return { n: cand.length, cand: cand.slice(0, 5) };
})()"""


def kernel_get(path, timeout=6):
    import urllib.request
    try:
        with urllib.request.urlopen(f"{CORE}{path}", timeout=timeout) as r:
            return json.loads(r.read())
    except Exception as e:  # noqa: BLE001
        return {"__err__": str(e)[:120]}


def row2kernel_live():
    try:
        c = sqlite3.connect(AGENTS_DB)
        rows = list(c.execute("SELECT id, agent_session_id FROM sessions WHERE agent_session_id IS NOT NULL"))
        c.close()
        return {r[0]: r[1] for r in rows}
    except Exception:  # noqa: BLE001
        return {}


def find_parent_by_needle(needle, t_after_s):
    """扫核根会话（created > t_after-10s）消息面找 needle ⇒ 父 kernel id。"""
    ss = kernel_get("/session")
    if not isinstance(ss, list):
        return None, "kernel-unreachable"
    cands = [s for s in ss if not s.get("parentID")
             and (s.get("time") or {}).get("created", 0) > (t_after_s - 10) * 1000]
    for s in reversed(cands):
        d = kernel_get(f"/session/{s['id']}/message")
        if isinstance(d, list) and any(needle in json.dumps(m, ensure_ascii=False) for m in d):
            return s["id"], len(d)
    return None, f"needle-not-found(cands={len(cands)})"


def kernel_children_of(parent_kernel_id, t_after_ms=None):
    ss = kernel_get("/session")
    if not isinstance(ss, list):
        return None
    kids = [s for s in ss if s.get("parentID") == parent_kernel_id]
    if t_after_ms is not None:
        kids = [s for s in kids if (s.get("time") or {}).get("created", 0) > t_after_ms]
    return kids


def kernel_terminal_proxy(kernel_id):
    d = kernel_get(f"/session/{kernel_id}/message")
    if isinstance(d, dict) and d.get("__err__"):
        return None
    msgs = d if isinstance(d, list) else (d.get("messages") or [])
    for m in reversed(msgs):
        role = (m.get("info") or m).get("role") or (m.get("info") or m).get("type")
        if role == "assistant":
            return len(json.dumps(m, ensure_ascii=False)) > 40
    return None


def count_assistant(messages):
    total = empty = 0
    for row in messages:
        m = row.get("message") if isinstance(row, dict) and "message" in row else row
        if not isinstance(m, dict) or m.get("role") != "assistant":
            continue
        total += 1
        blocks = row.get("blocks") if isinstance(row, dict) and "blocks" in row else None
        if not blocks:
            empty += 1
            continue
        visible = False
        for b in blocks:
            if isinstance(b, dict):
                if b.get("type") == "main_text":
                    c = b.get("content")
                    if isinstance(c, str) and c.strip():
                        visible = True
                else:
                    visible = True
        if not visible:
            empty += 1
    return {"assistant_total": total, "assistant_empty": empty}


def flush(doc):
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1, default=str)


async def history_snapshot(page, sid):
    return await ev(page, GET_HISTORY_JS.replace("__SID__", json.dumps(sid)), timeout_ms=20000)


def bridge_health():
    import urllib.request
    try:
        with urllib.request.urlopen("http://127.0.0.1:8770/healthz", timeout=5) as r:
            return json.loads(r.read())
    except Exception as e:  # noqa: BLE001
        return {"err": str(e)[:120]}


async def main():
    doc = {"case": "e6b_b5_live_rounds", "ts_start": time.strftime("%Y-%m-%d %H:%M:%S"),
           "evidence": [], "rounds": [], "overall": None, "verdicts": {}}
    doc["env_window"] = ensure_dev_window_visible()
    sc = {}
    evd = doc["evidence"]
    async with cdp_lock("f19-task6-e6b-b5", expected_seconds=600):
        async with pw_connect() as w:
            page, browser = w.page, w.browser
            sc["S1_connect"] = True
            st = await prepare(page, require_target_session=False)
            doc["prepare"] = {"ok": st.get("ok"), "reason": st.get("reason")}
            if not st.get("ok"):
                doc["instrument_selfcheck"] = sc
                doc["verdicts"]["fatal"] = f"前置失败：{st.get('reason')}"
                flush(doc)
                return doc
            sc["S4_kernel"] = isinstance(kernel_get("/session"), list)
            sc["S4_bridge"] = "data" in bridge_health()

            # ---- 新会话创建（真实点击；失败即中止防污染）----
            active0 = await ev(page, GET_ACTIVE_JS)
            cand = await ev(page, NEW_SESSION_CAND_JS)
            created = None
            for c in (cand.get("cand") or []):
                try:
                    await page.locator("button").nth(c["idx"]).click(timeout=8000)
                    await asyncio.sleep(2.5)
                    active1 = await ev(page, GET_ACTIVE_JS)
                    if active1.get("sessionId") and active1["sessionId"] != active0.get("sessionId"):
                        created = active1["sessionId"]
                        doc["session_create"] = {"btn": c, "from": active0.get("sessionId"), "to": created}
                        break
                except Exception as e:  # noqa: BLE001
                    continue
            if not created:
                doc["session_create"] = {"cand": cand, "active0": active0, "created": False}
                doc["instrument_selfcheck"] = sc
                doc["verdicts"]["fatal"] = "新建会话失败（候选按钮均未生效）⇒ 中止防污染他支线会话"
                flush(doc)
                return doc
            sid = created
            sc["S5_session_active"] = True

            await install_trust_probe(page)

            # ---- E5/case4 BEFORE ----
            before = await history_snapshot(page, sid)
            cb = count_assistant(before.get("messages") or []) if before.get("ok") else None
            doc["case4_before"] = {"status": before.get("status"), "envelope_ok": before.get("ok"),
                                   "n": len(before.get("messages") or []), "count": cb}
            flush(doc)

            pk = None
            t_rounds0 = time.time()
            for n in range(1, ROUNDS + 1):
                r = {"n": n, "t_send": None, "child_kernel": None, "t_child_seen": None,
                     "t_kernel_terminal": None, "t_block_terminal": None,
                     "status_seq": [], "needle_check": None}
                # 会话仍激活（防 F17 切走；被切 ⇒ 真实点回）
                act = await ev(page, GET_ACTIVE_JS)
                if act.get("sessionId") != sid:
                    try:
                        await page.locator(
                            f'[data-rfd-drag-handle-draggable-id="{sid}"]').first.click(timeout=8000)
                        await asyncio.sleep(1.5)
                    except Exception:  # noqa: BLE001
                        r["err"] = "re-activate failed"
                tm = len(await get_trust_events(page))
                ty = await type_into_textarea(page, PROMPT_TPL.format(n=n))
                if not ty.get("found"):
                    r["err"] = "textarea absent"
                    doc["rounds"].append(r)
                    flush(doc)
                    continue
                await press_enter(page)
                r["t_send"] = time.time()
                evs = (await get_trust_events(page))[tm:]
                tr = trust_summary(evs)
                r["trusted_input"] = {"keydown_trusted": (tr.get("by_type", {}).get("keydown", {}).get("trusted") or 0),
                                      "input_trusted": (tr.get("by_type", {}).get("input", {}).get("trusted") or 0)}
                # 父 kernel 发现（round1）/ needle 复核（后续轮）
                needle = f"F19E6B-R{n}"
                if pk is None:
                    t0 = time.time()
                    while time.time() - t0 < 90:
                        pk2, info = find_parent_by_needle(needle, r["t_send"])
                        if pk2:
                            pk = pk2
                            r["needle_check"] = {"found": True, "msgs": info}
                            break
                        await asyncio.sleep(4)
                    if pk:
                        doc["parent_kernel"] = pk
                else:
                    d = kernel_get(f"/session/{pk}/message")
                    r["needle_check"] = {"found": isinstance(d, list) and any(
                        needle in json.dumps(m, ensure_ascii=False) for m in d)} if isinstance(d, list) else None
                flush(doc)
                # 等子会话出现
                if pk:
                    t0 = time.time()
                    while time.time() - t0 < 150:
                        await asyncio.sleep(3)
                        kids = kernel_children_of(pk, t_after_ms=(r["t_send"] - 5) * 1000)
                        if kids is None:
                            r["err"] = "kernel unreachable"
                            break
                        if kids:
                            k = kids[-1]
                            r["child_kernel"] = k["id"]
                            r["child_title"] = (k.get("title") or "")[:44]
                            r["t_child_seen"] = time.time()
                            break
                elif not r.get("err"):
                    r["err"] = "parent-kernel-not-found"
                # 等核终态
                if r.get("child_kernel"):
                    t0 = time.time()
                    while time.time() - t0 < 240:
                        if kernel_terminal_proxy(r["child_kernel"]) is True:
                            r["t_kernel_terminal"] = time.time()
                            break
                        await asyncio.sleep(3)
                    # 等块收敛（store 面；childKernel 直配 OR agents.db 活映射）
                    if r.get("t_kernel_terminal"):
                        t0 = time.time()
                        while time.time() - t0 < 240:
                            res = await ev(page, MY_BLOCKS_JS)
                            r2k = row2kernel_live()
                            mine = [b for b in (res.get("blocks") or [])
                                    if b.get("childKernelSessionId") == r["child_kernel"]
                                    or (b.get("childSessionId") and r2k.get(b["childSessionId"]) == r["child_kernel"])]
                            if mine:
                                st_now = mine[-1].get("status")
                                if st_now and (not r["status_seq"] or r["status_seq"][-1][1] != st_now):
                                    r["status_seq"].append([round(time.time() - r["t_send"], 2), st_now])
                                if st_now in ("done", "failed"):
                                    r["t_block_terminal"] = time.time()
                                    r["block_status"] = st_now
                                    break
                        await asyncio.sleep(2)
                if r.get("t_block_terminal"):
                    r["dom_after_converge"] = await ev(page, DOM_BUCKETS_JS)
                doc["rounds"].append(r)
                flush(doc)
                await asyncio.sleep(1.0)
            doc["t_rounds_total_s"] = round(time.time() - t_rounds0, 1)
            doc["parent_kernel_final"] = pk
            flush(doc)

            # ---- 帧轴 ----
            frames_stat = {"presented": None}
            try:
                await ev(page, ANIM_START_JS)
                await asyncio.sleep(0.4)
                await browser.start_tracing(page=page, path=TRACE_PATH,
                                            categories=E3_CATEGORIES.split(","))
                await asyncio.sleep(4.0)
                await browser.stop_tracing()
                anim_stat = await ev(page, ANIM_STOP_JS)
                with open(TRACE_PATH, encoding="utf-8") as f:
                    trace = json.load(f)
                buckets, _ = extract_frames(trace.get("traceEvents", []))
                pseudo = {"frames_by_type": {k: v for k, v in buckets.items() if v}}
                presented = pick_presented_frames(pseudo)
                seq = presented.get("sequence_ts_ms") or []
                frames_stat = {"presented": len(seq), "anim_rafCount": (anim_stat or {}).get("rafCount")}
            except Exception as e:  # noqa: BLE001
                frames_stat = {"err": str(e)[:200]}
            doc["frames"] = frames_stat
            sc["S8_frames_positive"] = bool(frames_stat.get("presented"))
            sc["S7_trusted_input"] = any((r.get("trusted_input") or {}).get("input_trusted", 0) > 0
                                         for r in doc["rounds"])
            sc["S6_delegation_happened"] = any(r.get("child_kernel") for r in doc["rounds"])
            sc["S3_needle_kernel_reachable"] = any((r.get("needle_check") or {}).get("found")
                                                   for r in doc["rounds"])
            sc["S2_store_reachable"] = True
            doc["instrument_selfcheck"] = sc
            flush(doc)

            # ---- E5/case4 AFTER + Δ ----
            after = await history_snapshot(page, sid)
            ca = count_assistant(after.get("messages") or []) if after.get("ok") else None
            delta = ({"assistant_total": ca["assistant_total"] - cb["assistant_total"],
                      "assistant_empty": ca["assistant_empty"] - cb["assistant_empty"]}
                     if (cb and ca) else None)
            doc["case4_after"] = {"status": after.get("status"), "n": len(after.get("messages") or []),
                                  "count": ca, "delta": delta}
            doc["dom_final"] = await ev(page, DOM_BUCKETS_JS)
            flush(doc)

            ok_sc = all([sc.get(k) for k in ("S1_connect", "S2_store_reachable", "S4_kernel",
                                             "S4_bridge", "S5_session_active")]) and sc.get("S6_delegation_happened")
            if not ok_sc:
                doc["verdicts"]["instrument"] = "当前不可判定（器械自检未过）"
                flush(doc)
                return doc

            conv = [round(r["t_block_terminal"] - r["t_kernel_terminal"], 2)
                    for r in doc["rounds"]
                    if r.get("t_kernel_terminal") and r.get("t_block_terminal")]
            doc["finish_latencies_s"] = conv
            n = len(conv)
            if n >= 2:
                import math
                srt = sorted(conv)
                p99 = srt[max(0, math.ceil(0.99 * n) - 1)]
                doc["stuck_window_calibration"] = {
                    "n": n, "p99_s": p99, "propose_stuck_window_s": round(p99 * 3, 1),
                    "rule": "p99×3；n>=5 才写常量入 f19_case2，否则登记建议值",
                    "n_ge_5": n >= 5}
            else:
                doc["stuck_window_calibration"] = {"n": n, "note": "样本<2 ⇒ 维持 None"}

            converged_all = all(r.get("t_block_terminal") for r in doc["rounds"] if r.get("child_kernel"))
            df = doc.get("dom_final") or {}
            v21 = record(evd, "①GREEN(V2.1 核终态后块收敛无滞留)",
                         [("全部委派轮块收敛done/failed", converged_all),
                          ("收敛后DOM无『正在被委派』",
                           all((r.get("dom_after_converge") or {}).get("delegating_text", 1) == 0
                               for r in doc["rounds"] if r.get("dom_after_converge")))],
                         key_numbers={"converged": sum(1 for r in doc["rounds"] if r.get("t_block_terminal")),
                                      "latencies": conv})
            delegating_seen = any(len(r.get("status_seq") or []) > 0 for r in doc["rounds"])
            v24 = record(evd, "①GREEN(V2.4 四桶词表·live 区分)",
                         [("过程态观测在场(status轨迹)", delegating_seen),
                          ("终态无『委派异常』(本会话)", df.get("failed_text") == 0),
                          ("delegation_group锚点>0", (df.get("delegation_groups") or 0) > 0)],
                         key_numbers={"dom_final": df})
            v51 = record(evd, "①GREEN(V5.1 父topic空assistant落库Δ==0)",
                         [("Δ.assistant_empty == 0", bool(delta) and delta["assistant_empty"] == 0)],
                         key_numbers={"delta": delta, "H4_channel": "trusted输入+IPCΔ+DOM 三通道"})
            succ_done = [r for r in doc["rounds"] if r.get("block_status") == "done"]
            v11 = record(evd, "①GREEN(V1.1-live 核succeeded⇒非FAILED)",
                         [("存在done收敛轮", len(succ_done) >= 1),
                          ("无failed块(若全succeeded)", all(r.get("block_status") != "failed"
                                                        for r in doc["rounds"] if r.get("block_status"))),
                          ("终态DOM无委派异常", df.get("failed_text") == 0)],
                         key_numbers={"succeeded_rounds": len(succ_done),
                                      "scope_note": "live-finish 路径；restored 路径本窗结构性不可构造"})

            r2a = expect_assert(
                lambda: _assert(all(r.get("block_status") != "done" for r in doc["rounds"]),
                                "counterfactual held"), "②RED反事实(断言无done收敛轮)", evd)
            r2b = expect_assert(
                lambda: _assert(bool(delta) and delta["assistant_empty"] > 0, "counterfactual held"),
                "②RED反事实(断言空assistantΔ>0)", evd)
            r2c = expect_assert(
                lambda: _assert(not converged_all, "counterfactual held"),
                "②RED反事实(断言存在未收敛轮)", evd)

            doc["i8_steps"] = {"1_green": bool(v21 and v24 and v51 and v11),
                               "2_red_counterfactual": bool(r2a and r2b and r2c)}
            doc["overall"] = bool(doc["i8_steps"]["1_green"] and doc["i8_steps"]["2_red_counterfactual"])
            doc["verdicts"]["summary"] = (
                f"rounds={len(doc['rounds'])} converged={sum(1 for r in doc['rounds'] if r.get('t_block_terminal'))} "
                f"latencies={conv} delta={delta}")
    flush(doc)
    return doc


if __name__ == "__main__":
    d = asyncio.run(main())
    print(json.dumps({k: d.get(k) for k in ("overall", "verdicts", "instrument_selfcheck",
                                            "finish_latencies_s", "stuck_window_calibration",
                                            "case4_after", "dom_final", "i8_steps")},
                     ensure_ascii=False, indent=1, default=str)[:2600])
