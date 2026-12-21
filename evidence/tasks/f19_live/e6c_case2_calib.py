# -*- coding: utf-8 -*-
"""e6c · Task3+4 合并：case2 STUCK_WINDOW 时延标定（≥5 轮真实委派）+ S8 帧轴（raw CDP Tracing，含 delegation 活动窗）。

判据：
  - case2 标定：每轮测 t_send → t_kernel_terminal（核终态代理：last assistant completed 存在）
    → t_block_terminal（渲染层块终态 done/failed/success/error）；L_prop = 块终态 − 核终态；
    ≥5 样本 ⇒ 建议窗口 = ceil(max(L_prop) × 3)，记入证据（不改 f19_case2_stuck_delegating.py 常量，报主线程）。
  - S8：第 2 轮委派期间用 raw CDP Tracing（ReportEvents）采送显帧（DrawFrame/DrawAndSwap/SwapBuffers），
    自检 = 帧数>0 且 tracingComplete.dataLossOccurred 非真。
器械自检：S1 connect / S2 store / S4 kernel+bridge / S5 新会话 / S6 ≥5 委派子会话核侧可见 /
  S3 needle 核侧可检索（每轮）/ S7 trusted 输入（每轮）/ S8 帧>0 / S9 4096 owner PID 不变。
红先证：RED-A 断言 max(L_prop)<0.2s（期望 AssertionError）；RED-B 断言样本=0（期望 AssertionError）；
  RED-C 断言 S8 帧数==0（期望 AssertionError）。
零进程操作、零 dev 重启。AGENTS_DB = 当前默认 userData（CherryStudioDev）。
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

from e1_tracing_frames import extract_frames, pick_presented_frames, CATEGORIES, _collect  # noqa: E402
from e1_cdp_lib import connect_page  # noqa: E402
from e5_case_lib import _assert, expect_assert, record, ensure_dev_window_visible  # noqa: E402
from pw_lib import pw_connect, ev, log  # noqa: E402
from pw_e2lib import (  # noqa: E402
    GET_ACTIVE_JS, prepare, press_enter, wait_for,
    install_trust_probe, get_trust_events, trust_summary, LOADING_STATE_JS,
)
from e2_human_input import cdp_lock  # noqa: E402
from e6c_restored_construct import type_into_textarea_robust  # noqa: E402

CORE = "http://127.0.0.1:4096"
AGENTS_DB = os.path.expandvars(r"%APPDATA%\CherryStudioDev\Data\agents.db")
OUT = os.path.join(HERE, "e6c_case2_calib.json")
ROUNDS = 6
TRACE_ROUND = 2
TERMINAL_BLOCK = ("done", "failed", "success", "error")
PROMPT_TPL = ("【F19E6C-R{n}】请立即用 task 工具委派一个 subagent_type=general 的子代理，"
              "任务原文=『只回答大写 PONG-R{n}，不要读文件不要执行命令，直接返回』。"
              "拿到子代理结果后，你的最终回复只写：DONE-R{n} = <子代理的原文回答>。除此之外什么都不要做。")

GET_HISTORY_JS = ""  # 占位（本案不需要历史快照）

MY_BLOCKS_JS = r"""(() => {
  const st = window.store.getState();
  const out = [];
  for (const b of Object.values(st.messageBlocks.entities || {})) {
    if (b && b.type === 'subagent') {
      out.push({ id: b.id, status: b.status, decision: (b.decision || '').slice(0, 30),
                 childSessionId: b.childSessionId || null,
                 childKernelSessionId: (b.metadata && b.metadata.childKernelSessionId) || null,
                 createdAt: b.createdAt, updatedAt: b.updatedAt || null,
                 topicId: (b.metadata && b.metadata.topicId) || null });
    }
  }
  return { ok: true, now: Date.now(), blocks: out };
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
        c = sqlite3.connect(f"file:{AGENTS_DB}?mode=ro", uri=True)
        rows = list(c.execute("SELECT id, agent_session_id FROM sessions WHERE agent_session_id IS NOT NULL"))
        c.close()
        return {r[0]: r[1] for r in rows}
    except Exception:  # noqa: BLE001
        return {}


def find_parent_by_needle(needle, t_after_s):
    ss = kernel_get("/session")
    if not isinstance(ss, list):
        return None
    cands = [s for s in ss if not s.get("parentID")
             and (s.get("time") or {}).get("created", 0) > (t_after_s - 10) * 1000]
    for s in reversed(cands):
        d = kernel_get(f"/session/{s['id']}/message")
        if isinstance(d, list) and any(needle in json.dumps(m, ensure_ascii=False) for m in d):
            return s["id"]
    return None


def kernel_children_of(parent_kernel_id, t_after_ms):
    ss = kernel_get("/session")
    if not isinstance(ss, list):
        return None
    return [s for s in ss if s.get("parentID") == parent_kernel_id
            and (s.get("time") or {}).get("created", 0) > t_after_ms]


def kernel_terminal_ts(kernel_id):
    """核终态代理：last assistant message info.time.completed 存在即终态；返回是否终态。"""
    d = kernel_get(f"/session/{kernel_id}/message")
    if not isinstance(d, list) or not d:
        return False
    last = d[-1]
    info = last.get("info") or {}
    return bool(info.get("role") == "assistant" and (info.get("time") or {}).get("completed"))


def pid4096():
    import subprocess
    r = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "(Get-NetTCPConnection -State Listen -LocalPort 4096 -ErrorAction SilentlyContinue"
         " | Select-Object -ExpandProperty OwningProcess -Unique) -join ','"],
        capture_output=True, encoding="gbk", errors="replace", timeout=30)
    return (r.stdout or "").strip()


async def run_round(page, n, pk, tracing=False):
    """单轮委派。tracing=True 时本轮全程 raw CDP Tracing 采帧。"""
    r = {"n": n, "tracing": tracing, "t_send": None, "child_kernel": None,
         "t_kernel_terminal": None, "t_block_terminal": None, "status_seq": [],
         "needle_kernel": None, "trusted_input": None, "frames": None}
    collected, cdp_ctx = [], None

    async def _round_body():
        # 发消息
        tm = len(await get_trust_events(page))
        ty = await type_into_textarea_robust(page, PROMPT_TPL.format(n=n))
        if not ty.get("found"):
            r["err"] = "textarea absent"
            return None
        await press_enter(page)
        r["t_send"] = time.time()
        evs = (await get_trust_events(page))[tm:]
        tr = trust_summary(evs)
        r["trusted_input"] = {"keydown": (tr.get("by_type", {}).get("keydown", {}).get("trusted") or 0),
                              "input": (tr.get("by_type", {}).get("input", {}).get("trusted") or 0)}
        # needle 核侧反查 + 父 kernel
        needle = f"F19E6C-R{n}"
        pk2 = pk
        t0 = time.time()
        while time.time() - t0 < 120:
            if pk2:
                d = kernel_get(f"/session/{pk2}/message")
                if isinstance(d, list) and any(needle in json.dumps(m, ensure_ascii=False) for m in d):
                    r["needle_kernel"] = True
                    break
            else:
                pk2 = find_parent_by_needle(needle, r["t_send"])
                if pk2:
                    r["needle_kernel"] = True
                    break
            await asyncio.sleep(3)
        r.setdefault("needle_kernel", bool(r.get("needle_kernel")))
        if not pk2:
            r["err"] = "parent-kernel-not-found"
            return None
        # 子会话出现
        t0 = time.time()
        while time.time() - t0 < 150:
            kids = kernel_children_of(pk2, (r["t_send"] - 5) * 1000)
            if kids:
                r["child_kernel"] = kids[-1]["id"]
                r["t_child_seen"] = time.time()
                break
            await asyncio.sleep(3)
        if not r["child_kernel"]:
            r["err"] = "child-not-seen"
            return pk2
        # 核终态
        t0 = time.time()
        while time.time() - t0 < 240:
            if kernel_terminal_ts(r["child_kernel"]):
                r["t_kernel_terminal"] = time.time()
                break
            await asyncio.sleep(2)
        # 块终态
        if r["t_kernel_terminal"]:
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
                    if st_now in TERMINAL_BLOCK:
                        r["t_block_terminal"] = time.time()
                        r["block_status"] = st_now
                        break
                await asyncio.sleep(1.5)
        # 等父回合收口再进下一轮
        try:
            await wait_for(page, LOADING_STATE_JS + ".loadingTrue.length === 0", timeout=60,
                           desc="parent turn settle")
        except TimeoutError:
            pass
        return pk2

    if not tracing:
        return await _round_body(), r

    async with connect_page() as cdp:
        await cdp.send("Emulation.setFocusEmulationEnabled", {"enabled": True})
        q = cdp.listen("Tracing.dataCollected")
        await cdp.send("Tracing.start", {"categories": CATEGORIES,
                                         "transferMode": "ReportEvents",
                                         "options": "sampling-frequency=10000"}, timeout=15)
        collector = asyncio.ensure_future(_collect(q, collected))
        try:
            pk2 = await _round_body()
        finally:
            qc = cdp.listen("Tracing.tracingComplete")
            tracing_complete = None
            try:
                await cdp.send("Tracing.end", timeout=15)
                tracing_complete = await cdp.wait_event(qc, timeout=30,
                                                        heartbeat_msg="waiting tracingComplete")
            except Exception as e:  # noqa: BLE001
                tracing_complete = {"err": str(e)[:150]}
            finally:
                cdp.unlisten("Tracing.tracingComplete", qc)
            collector.cancel()
            try:
                await collector
            except asyncio.CancelledError:
                pass
            cdp.unlisten("Tracing.dataCollected", q)
            while not q.empty():
                collected.extend(q.get_nowait().get("value", []))
            buckets, cat_dist = extract_frames(collected)
            pseudo = {"frames_by_type": {k: v for k, v in buckets.items() if v}}
            presented = pick_presented_frames(pseudo)
            r["frames"] = {"presented": presented.get("count"),
                           "counts": {k: len(v) for k, v in buckets.items() if v},
                           "dataLoss": (tracing_complete or {}).get("dataLossOccurred"),
                           "total_events": len(collected),
                           "cat_dist_top": sorted(cat_dist.items(), key=lambda kv: -kv[1])[:6]}
    return pk2, r


async def main():
    doc = {"case": "e6c_case2_calib", "ts_start": time.strftime("%Y-%m-%d %H:%M:%S"),
           "evidence": [], "rounds": [], "overall": None}
    evd = doc["evidence"]
    doc["env_window"] = ensure_dev_window_visible()
    doc["pid4096_0"] = pid4096()
    sc = {}
    async with cdp_lock("f19-task6-e6c-calib", expected_seconds=1500):
        async with pw_connect() as w:
            page = w.page
            sc["S1_connect"] = True
            st = await prepare(page, require_target_session=False)
            if not st.get("ok"):
                doc["verdict"] = f"当前不可判定（前置失败：{st.get('reason')}）"
                json.dump(doc, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
                return doc
            sc["S4_kernel"] = isinstance(kernel_get("/session"), list)
            await install_trust_probe(page)

            # 新建会话（真实点击；失败即中止防污染）
            active0 = await ev(page, GET_ACTIVE_JS)
            cand = await ev(page, NEW_SESSION_CAND_JS)
            sid = None
            for c in (cand.get("cand") or []):
                try:
                    await page.locator("button").nth(c["idx"]).click(timeout=8000)
                    await asyncio.sleep(2.5)
                    a1 = await ev(page, GET_ACTIVE_JS)
                    if a1.get("sessionId") and a1["sessionId"] != active0.get("sessionId"):
                        sid = a1["sessionId"]
                        break
                except Exception:  # noqa: BLE001
                    continue
            doc["session_create"] = {"created": sid, "from": active0.get("sessionId"),
                                     "cand_n": cand.get("n")}
            if not sid:
                doc["instrument_selfcheck"] = sc
                doc["verdict"] = "当前不可判定（新建会话失败）"
                json.dump(doc, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
                return doc
            sc["S5_session_created"] = True

            pk = None
            for n in range(1, ROUNDS + 1):
                pk2, r = await run_round(page, n, pk, tracing=(n == TRACE_ROUND))
                if pk2:
                    pk = pk2
                doc["rounds"].append(r)
                with open(OUT, "w", encoding="utf-8") as f:
                    json.dump(doc, f, ensure_ascii=False, indent=1, default=str)
                await asyncio.sleep(1.0)

            doc["parent_kernel"] = pk
            doc["pid4096_1"] = pid4096()

            # 标定统计
            samples = []
            for r in doc["rounds"]:
                if r.get("t_kernel_terminal") and r.get("t_block_terminal"):
                    samples.append({"n": r["n"],
                                    "L_child_s": round(r["t_kernel_terminal"] - r["t_send"], 2),
                                    "L_prop_s": round(r["t_block_terminal"] - r["t_kernel_terminal"], 2),
                                    "status_seq": r["status_seq"]})
            doc["samples"] = samples
            lprops = [s["L_prop_s"] for s in samples]
            doc["calibration"] = {
                "n_samples": len(samples),
                "L_prop_max_s": max(lprops) if lprops else None,
                "L_prop_sorted": sorted(lprops),
                "window_suggested_s": (int(max(lprops) * 3 + 0.999) if lprops else None),
                "note": "建议窗口 = ceil(max(L_prop)*3)；不改 f19_case2_stuck_delegating.py 常量，报主线程",
            }

            # 器械自检
            sc["S6_delegations"] = sum(1 for r in doc["rounds"] if r.get("child_kernel"))
            sc["S3_needle_all"] = all(r.get("needle_kernel") for r in doc["rounds"])
            sc["S7_trusted_all"] = all((r.get("trusted_input") or {}).get("input", 0) > 0
                                       for r in doc["rounds"])
            fr = next((r.get("frames") for r in doc["rounds"] if r.get("tracing")), None)
            sc["S8_frames_positive"] = bool(fr and (fr.get("presented") or 0) > 0
                                            and not fr.get("dataLoss"))
            sc["S9_no_kernel_restart"] = doc["pid4096_0"] == doc["pid4096_1"] and doc["pid4096_0"] != ""
            doc["instrument_selfcheck"] = sc

            # 红先证（两跑制）
            rA = expect_assert(
                lambda: _assert(bool(lprops) and max(lprops) < 0.2,
                                "counterfactual held: max(L_prop)<0.2s"),
                "②RED反事实(断言传播时延恒<0.2s)", evd)
            rB = expect_assert(
                lambda: _assert(len(samples) == 0, "counterfactual held: 样本为0"),
                "②RED反事实(断言标定样本为0)", evd)
            rC = expect_assert(
                lambda: _assert(not sc["S8_frames_positive"], "counterfactual held: 帧数为0或dataLoss"),
                "②RED反事实(断言S8帧数==0)", evd)

            g1 = record(evd, "①GREEN(case2 标定样本≥5)",
                        [("样本≥5", len(samples) >= 5)],
                        key_numbers=doc["calibration"])
            g2 = record(evd, "①GREEN(S8 帧轴·delegation 活动窗送显帧>0)",
                        [("S8自检过", sc["S8_frames_positive"])],
                        key_numbers=fr or {})
            doc["i8_steps"] = {"1_green": bool(g1 and g2), "2_red": bool(rA and rB and rC)}
            sc_ok = all(sc.get(k) for k in ("S1_connect", "S4_kernel", "S5_session_created",
                                            "S3_needle_all", "S7_trusted_all",
                                            "S8_frames_positive", "S9_no_kernel_restart")) \
                and sc.get("S6_delegations", 0) >= 5
            if not sc_ok:
                doc["verdict"] = "当前不可判定（器械自检未过）"
            else:
                doc["overall"] = bool(doc["i8_steps"]["1_green"] and doc["i8_steps"]["2_red"])
                doc["verdict"] = "GREEN" if doc["overall"] else "见分项"
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1, default=str)
    log(f"written {OUT}")
    return doc


if __name__ == "__main__":
    d = asyncio.run(main())
    print(json.dumps({k: d.get(k) for k in ("overall", "verdict", "calibration", "instrument_selfcheck")},
                     ensure_ascii=False, indent=1))
