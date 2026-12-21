# -*- coding: utf-8 -*-
"""D-3a 修复活测复验（干净场景，2026-09-23 接续入口 = 变更档 §五）。

前两轮失效归因：① vite transform 判定失真（不判代码文本，改判行为）；
② 重启 dev 后 active 会话丢失（本探针不重启 dev，注入即新建会话 = reload 后
active 会话恢复目标本身，规避历史会话定位干扰）。

场景设计（红侧判别子 = user prompt 选择性缺席，case9 实证旧代码下 user prompt
永久缺席而 assistant 在场）：
  点击「添加会话」新建会话（v2：修复首跑注入落旧会话的场景污染）→
  R1 完整轮（等 done）→ R2 注入后流中 reload（本地缓存确定性截断，reload 后
  核服务端继续完成）→ 等 R2 done → reload 后 15s 回填 → 三 pass DOM 采样
  （直读 / 滚顶 / 全滚扫）→ 断言 核真值 keys ⊆ DOM（含 R1/R2 两条 user prompt）。

v2 前置判别（已完成的归因证据，2026-09-23）：
  vite 代码供应已证实为真——正确模块 URL
  http://localhost:5173/src/pages/agents/components/AgentSessionMessages.tsx
  返回真 transform 产物（95KB 含 HMR 头），含 didInitialSyncRef 与修复行。
  旧判定法（fetch /src/renderer/src/... 返回 index.html fallback 73KB）测错对象，
  结论作废。首跑红不能归因代码未供应 → 主因 = 注入落旧会话的场景污染。

三值判定：
  - 场景失效（msg_nodes<3 且全 marker 缺席）→ 器械干扰，非实现信号（重跑一次）
  - user prompt 缺席而 assistant 在场 → 修复未生效（红）
  - 全部到场 → 已闭合（绿，行为级证明修复 live）
"""
import asyncio
import json
import random
import re
import string
import sys
import urllib.request

sys.path.insert(0, r"d:\eureka_agent\test_reports")
import f13_b3_lib as L  # noqa: E402

import websockets  # noqa: E402

EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B3\d3a_reverify"
KEEP = re.compile(r"[\u4e00-\u9fa5A-Za-z0-9]")


def norm(s, n=20):
    return "".join(KEEP.findall(s or ""))[:n]


def rnd(k=4):
    return "".join(random.choice(string.ascii_uppercase + string.digits) for _ in range(k))


READ_DOM = r"""
(() => {
  const nodes = [...document.querySelectorAll('[class*="message" i]')];
  const texts = nodes.map(n => (n.innerText || '').trim()).filter(t => t.length > 0);
  return JSON.stringify({n: nodes.length, body: document.body.innerText || '', texts});
})()"""

SCROLL_TOP = r"""(() => {
  const els = [...document.querySelectorAll('*')].filter(el => {
    const s = getComputedStyle(el);
    return (s.overflowY === 'auto' || s.overflowY === 'scroll') && el.scrollHeight > el.clientHeight + 50;
  });
  if (els.length) { els[0].scrollTop = 0; }
  window.scrollTo(0, 0);
  return els.length;
})()"""

SWEEP = r"""
(() => {
  const els = [...document.querySelectorAll('*')].filter(el => {
    const s = getComputedStyle(el);
    return (s.overflowY === 'auto' || s.overflowY === 'scroll') && el.scrollHeight > el.clientHeight + 50;
  });
  let agg = '';
  if (els.length) { const el = els[0]; for (let y = 0; y <= el.scrollHeight; y += 300) { el.scrollTop = y; agg += (el.innerText || ''); } }
  window.scrollTo(0, 0);
  return agg;
})()"""


async def main():
    m1, m2 = "F13D3AR1" + rnd(), "F13D3AR2" + rnd()
    ev = {"case": "d3a_reverify", "markers": [m1, m2],
          "design": "干净场景：R1 完整轮 + R2 流中 reload 截断本地缓存 → 核真值 ⊆ DOM",
          "red_baseline": "case9：旧代码 user prompt 永久缺席而 assistant 在场"}

    page = L.cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=32 * 1024 * 1024) as ws:
        nid = 1
        await L.call(ws, nid, "location.hash = '#/agents'"); nid += 1
        await asyncio.sleep(2)

        # v2：点击「添加会话」→ 注入确定落新建会话（消除旧会话污染）
        new_btn = await L.call(ws, nid, r"""(() => {
          const btn = [...document.querySelectorAll('button')]
            .find(b => (b.innerText || '').trim() === '添加会话');
          if (!btn) return 'NO_BTN';
          btn.click(); return 'CLICKED';
        })()"""); nid += 1
        ev["new_session_click"] = new_btn
        await asyncio.sleep(4)  # 新会话建立 + 视图切换

        # R1
        t0 = L.now_ms()
        fill, fire = await L.inject(ws, nid, f"【{m1}】f13复验轮1：请只回复一行：收到{m1}。不要使用任何工具。"); nid += 2
        ev["r1_inject"] = {"fill": fill, "fire": fire, "t0": t0}
        sid = L.locate_target_session(t0)
        ev["sid"] = sid
        if not sid:
            ev["verdict"] = "场景失效（未定位到新会话）"
            L.save("d3a_reverify/assertions.json", ev)
            print(ev["verdict"]); return
        msgs1, done1, _ = L.wait_done(sid, t0, timeout=240)
        ev["r1_done"] = done1

        # R2：注入后等到 assistant 开流即 reload（截断本地缓存）
        t1 = L.now_ms()
        await L.inject(ws, nid, f"【{m2}】f13复验轮2：请只回复一行：收到{m2}。不要使用任何工具。"); nid += 2
        ev["t1"] = t1
        r2_started = False
        for _ in range(60):
            ms = L.messages(sid)
            new = L.new_msgs(ms, t1)
            if any(m["info"].get("role") == "assistant" for m in new):
                r2_started = True
                break
            await asyncio.sleep(2)
        ev["r2_stream_started_before_reload"] = r2_started
        await asyncio.sleep(2)  # 放数帧进本地缓存但不等完

        # reload（流中）——记录 reload 前 href 与 timeOrigin，供 reload 后视图对准与生效校验
        href_before = await L.call(ws, nid, "location.href"); nid += 1
        t_orig_before = await L.call(ws, nid, "performance.timeOrigin"); nid += 1
        ev["href_before_reload"] = href_before
        ev["timeorigin_before_reload"] = t_orig_before
        await ws.send(json.dumps({"id": nid, "method": "Runtime.evaluate",
                                  "params": {"expression": "location.reload()"}})); nid += 1

    # v3：reload 销毁页面执行上下文——重连 CDP（target 不变，重建 ws 会话），
    # 并以 timeOrigin 前后对比做 reload 生效自校验（f13 D-3a 归因：vite dev 页面
    # URL 为 127.0.0.1:5173，旧 will-navigate guard 只放行 localhost:517 → reload
    # 被 preventDefault 静默吞掉，v2 红实为「场景未成立」）。校验不过 = 器械干扰，
    # 非实现信号，禁止进入绿判定。
    await asyncio.sleep(15)
    page = L.cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=32 * 1024 * 1024) as ws:
        nid = 1000
        href_after = await L.call(ws, nid, "location.href"); nid += 1
        probe_txt = await L.call(ws, nid, "document.body.innerText || ''"); nid += 1
        t_orig_after = await L.call(ws, nid, "performance.timeOrigin"); nid += 1
        ev["href_after_reload"] = href_after
        ev["timeorigin_after_reload"] = t_orig_after
        ev["reload_effective"] = (t_orig_after != t_orig_before)
        ev["r1_marker_in_dom_after_reload"] = m1 in (probe_txt or "")
        if not ev["reload_effective"]:
            ev["verdict"] = ("场景失效（reload 未生效：timeOrigin 未变 = 页面未重载，"
                             "器械干扰非实现信号，检查 will-navigate guard 后重跑）")
            L.save("d3a_reverify/assertions.json", ev)
            print(ev["verdict"]); return

        # 核侧等 R2 完成（服务端继续，页面已重载无关）
        msgs2, done2, _ = L.wait_done(sid, t1, timeout=240)
        ev["r2_done_after_reload"] = done2
        await asyncio.sleep(6)  # 回填/relay 再订阅收敛

        # 三 pass DOM 采样
        d1 = json.loads(await L.call(ws, nid, READ_DOM)); nid += 1
        await asyncio.sleep(2)
        await L.call(ws, nid, SCROLL_TOP); nid += 1
        await asyncio.sleep(4)
        d2 = json.loads(await L.call(ws, nid, READ_DOM)); nid += 1
        agg = await L.call(ws, nid, SWEEP); nid += 1
        await asyncio.sleep(3)
        d3 = json.loads(await L.call(ws, nid, READ_DOM)); nid += 1

    dom_all = "\n".join([d1["body"], d2["body"], d3["body"], agg or ""] +
                        d1["texts"] + d2["texts"] + d3["texts"])
    dom_norm = norm(dom_all, 10 ** 9)

    # 核真值集（v3：仅本轮注入的消息——new_msgs(t0) 覆盖 R1+R2 四条）。
    # 断言面收窄依据：核会话可被 createKernelSession(lastAgentSessionId) 复用（有意
    # 设计），旧轮遗留消息会混入同核会话；而 UI 的 AGENT_PAGE_SIZE=5 首屏分页
    # （AgentSessionMessages.tsx:46，有意设计）只保证最新一页在场——历史消息缺席
    # 属分页行为非回填缺陷。D-3a 断言 = 本轮注入消息 reload 后全部到场。
    this_run = L.new_msgs(msgs2 or [], t0)
    truth = []
    for i, m in enumerate(this_run):
        role = m.get("info", {}).get("role")
        for p in m.get("parts", []):
            if p.get("type") == "text" and (p.get("text") or "").strip():
                truth.append({"idx": i, "role": role,
                              "raw_head": (p.get("text") or "")[:40],
                              "key": norm(p.get("text"), 20)})

    hits, misses = [], []
    for t in truth:
        (hits if (t["key"] and t["key"] in dom_norm) else misses).append(t)

    in_view = (m1 in dom_all) or (m2 in dom_all) or (d1["n"] + d2["n"] + d3["n"] >= 3)
    user_prompt_hits = {m: (norm(m, 10**9) in dom_norm) for m in (m1, m2)}

    ev.update({
        "kernel_truth": {"n_msgs": len(this_run), "n_msgs_total": len(msgs2 or []),
                         "n_text_parts": len(truth), "parts": truth},
        "dom": {"nodes": [d1["n"], d2["n"], d3["n"]],
                "body_len": [len(d1["body"]), len(d2["body"]), len(d3["body"])],
                "sweep_len": len(agg or "")},
        "asserts": {"n_truth": len(truth), "n_hit": len(hits), "n_miss": len(misses),
                    "misses": misses, "user_prompt_hits": user_prompt_hits,
                    "assert_kernel_subset_dom": not misses,
                    "scenario_valid": bool(in_view)},
        "msg_nodes": [d1["n"], d2["n"], d3["n"]],
    })

    if not (m1 in dom_all or m2 in dom_all):
        ev["verdict"] = ("场景失效（DOM 不含任一 marker：reload 后视图未对准目标会话，"
                         "器械干扰非实现信号，重跑一次）")
    elif user_prompt_hits.get(m1) is False and user_prompt_hits.get(m2) is False:
        ev["verdict"] = "未闭合（user prompt 选择性缺席复现 = 修复未生效）"
    elif misses:
        ev["verdict"] = "未闭合（%d/%d 缺席）" % (len(misses), len(truth))
    else:
        ev["verdict"] = "已闭合（核真值 %d/%d 全到场，含两条 user prompt）" % (len(hits), len(truth))

    L.save("d3a_reverify/assertions.json", ev)
    with open(EV + r"\dom_body.txt", "w", encoding="utf-8") as f:
        f.write(dom_all[:200000])
    print("sid:", sid, "| r1_done:", done1, "| r2_done:", done2, "| r2_started:", r2_started)
    print("truth=%d hit=%d miss=%d user_prompts=%s nodes=%s" %
          (len(truth), len(hits), len(misses), user_prompt_hits, ev["msg_nodes"]))
    for mm in misses:
        print("  MISS idx=%s role=%s raw=%r" % (mm["idx"], mm["role"], mm["raw_head"][:30]))
    print("verdict:", ev["verdict"])


if __name__ == "__main__":
    import os
    os.makedirs(EV, exist_ok=True)
    asyncio.run(main())
