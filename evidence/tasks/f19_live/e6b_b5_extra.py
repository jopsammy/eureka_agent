# -*- coding: utf-8 -*-
"""e6b · 余窗补采——rounds 6-7（时延 n→5）+ V2.4 滚动锚点修正 + 帧轴重试。"""
import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
F16 = os.path.abspath(os.path.join(HERE, "..", "f16_live"))
sys.path.insert(0, F16)
sys.path.insert(0, os.path.join(F16, "pw_probe"))

from e1_tracing_frames import extract_frames, pick_presented_frames  # noqa: E402
from e1_cdp_lib import ANIM_START_JS, ANIM_STOP_JS  # noqa: E402
from e5_case_lib import log  # noqa: E402
from pw_lib import pw_connect, ev  # noqa: E402
from pw_e2lib import GET_ACTIVE_JS, type_into_textarea, press_enter  # noqa: E402
from pw_e2lib import scroll_search_gov_group, install_trust_probe, get_trust_events, trust_summary  # noqa: E402
from e2_human_input import cdp_lock  # noqa: E402

CORE = "http://127.0.0.1:4096"
BASE = json.load(open(os.path.join(HERE, "e6b_b5_live_rounds.json"), encoding="utf-8"))
SID = BASE["session_create"]["to"]
PK = BASE["parent_kernel"]
OUT = os.path.join(HERE, "e6b_b5_extra.json")
TRACE = os.path.join(HERE, "e6b_b5_trace2.json")
PROMPT_TPL = ("【F19E6B-R{n}】请立即用 task 工具委派一个 subagent_type=general 的子代理，"
              "任务原文=『只回答大写 PONG-R{n}，不要读文件不要执行命令，直接返回』。"
              "拿到子代理结果后，你的最终回复只写：DONE-R{n} = <子代理的原文回答>。除此之外什么都不要做。")

MY_BLOCKS_JS = BASE and r"""(() => {
  const st = window.store.getState();
  const out = [];
  for (const b of Object.values(st.messageBlocks.entities || {})) {
    if (b && b.type === 'subagent') {
      out.push({ id: b.id, status: b.status,
                 childKernelSessionId: (b.metadata && b.metadata.childKernelSessionId) || null });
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
    group_attrs: (() => { const g = document.querySelector('[data-gov-block="delegation-group"]');
      return g ? { total: g.getAttribute('data-delegation-total'), running: g.getAttribute('data-delegation-running'),
                   done: g.getAttribute('data-delegation-done'), failed: g.getAttribute('data-delegation-failed') } : null; })(),
  };
})()"""


def kernel_get(path, timeout=6):
    import urllib.request
    try:
        with urllib.request.urlopen(f"{CORE}{path}", timeout=timeout) as r:
            return json.loads(r.read())
    except Exception as e:  # noqa: BLE001
        return {"__err__": str(e)[:120]}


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


def flush(doc):
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1, default=str)


async def main():
    doc = {"case": "e6b_b5_extra", "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
           "sid": SID, "pk": PK, "rounds": [], "frames": None, "dom_scrolled": None}
    async with cdp_lock("f19-task6-e6b-extra", expected_seconds=480):
        async with pw_connect() as w:
            page, browser = w.page, w.browser
            await install_trust_probe(page)
            for n in (6, 7):
                r = {"n": n}
                act = await ev(page, GET_ACTIVE_JS)
                if act.get("sessionId") != SID:
                    try:
                        await page.locator(
                            f'[data-rfd-drag-handle-draggable-id="{SID}"]').first.click(timeout=8000)
                        await asyncio.sleep(1.5)
                    except Exception as e:  # noqa: BLE001
                        r["err"] = f"reactivate: {e}"
                tm = len(await get_trust_events(page))
                ty = await type_into_textarea(page, PROMPT_TPL.format(n=n))
                if not ty.get("found"):
                    r["err"] = "textarea absent"
                    doc["rounds"].append(r)
                    flush(doc)
                    continue
                await press_enter(page)
                r["t_send"] = time.time()
                tr = trust_summary((await get_trust_events(page))[tm:])
                r["trusted"] = {"input": (tr.get("by_type", {}).get("input", {}).get("trusted") or 0)}
                t0 = time.time()
                while time.time() - t0 < 150:  # 子出现
                    await asyncio.sleep(3)
                    ss = kernel_get("/session")
                    if isinstance(ss, list):
                        kids = [s for s in ss if s.get("parentID") == PK
                                and (s.get("time") or {}).get("created", 0) > (r["t_send"] - 5) * 1000]
                        if kids:
                            r["child_kernel"] = kids[-1]["id"]
                            r["child_title"] = (kids[-1].get("title") or "")[:44]
                            break
                if r.get("child_kernel"):
                    t0 = time.time()
                    while time.time() - t0 < 240:
                        if kernel_terminal_proxy(r["child_kernel"]) is True:
                            r["t_kernel_terminal"] = time.time()
                            break
                        await asyncio.sleep(3)
                    if r.get("t_kernel_terminal"):
                        t0 = time.time()
                        while time.time() - t0 < 240:
                            res = await ev(page, MY_BLOCKS_JS)
                            mine = [b for b in (res.get("blocks") or [])
                                    if b.get("childKernelSessionId") == r["child_kernel"]]
                            if mine and mine[-1].get("status") in ("done", "failed"):
                                r["t_block_terminal"] = time.time()
                                r["block_status"] = mine[-1].get("status")
                                break
                            await asyncio.sleep(2)
                doc["rounds"].append(r)
                flush(doc)
            # V2.4 滚动修正（陷阱㉑）
            try:
                act = await ev(page, GET_ACTIVE_JS)
                if act.get("sessionId") != SID:
                    await page.locator(
                        f'[data-rfd-drag-handle-draggable-id="{SID}"]').first.click(timeout=8000)
                    await asyncio.sleep(1.5)
                sc = await scroll_search_gov_group(page, max_wheels=12)
                doc["scroll_search"] = {"found": sc.get("found"), "wheels": sc.get("wheels"),
                                        "trail": (sc.get("trail") or [])[-4:]}
                doc["dom_scrolled"] = await ev(page, DOM_BUCKETS_JS)
            except Exception as e:  # noqa: BLE001
                doc["scroll_search"] = {"err": str(e)[:200]}
            flush(doc)
            # 帧轴重试（前次被 F17 tracing 占用）
            try:
                await ev(page, ANIM_START_JS)
                await asyncio.sleep(0.4)
                await browser.start_tracing(page=page, path=TRACE,
                                            categories="devtools.timeline,cc,viz,gpu".split(","))
                await asyncio.sleep(3.5)
                await browser.stop_tracing()
                anim = await ev(page, ANIM_STOP_JS)
                with open(TRACE, encoding="utf-8") as f:
                    trace = json.load(f)
                buckets, _ = extract_frames(trace.get("traceEvents", []))
                pseudo = {"frames_by_type": {k: v for k, v in buckets.items() if v}}
                seq = (pick_presented_frames(pseudo).get("sequence_ts_ms") or [])
                doc["frames"] = {"presented": len(seq), "raf": (anim or {}).get("rafCount")}
            except Exception as e:  # noqa: BLE001
                doc["frames"] = {"err": str(e)[:200]}
            flush(doc)
    return doc


if __name__ == "__main__":
    d = asyncio.run(main())
    print(json.dumps(d, ensure_ascii=False, indent=1, default=str)[:2200])
