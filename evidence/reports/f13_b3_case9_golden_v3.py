# -*- coding: utf-8 -*-
"""B3 案9 v3 复验（D-B3-8 长程复合黄金路径·表层链，D-3a' 归因改判后重放）。

v3 范式：reload 生效自校验（timeOrigin）+ reload 后重连 CDP（母本 f13_b3_d3a_reverify.py）。

原红成分（case9_golden/assertions.json + resample.json）重放改判依据（归因档 §5.6）：
  R3 user prompt「依次执行」永久缺席 + echo 输出缺席——采自 guard 吞 reload 的页面存活
  世界线（陈旧快照 REPLACE 冲掉 live）。guard 已修 → v3 真 reload 后重放：
  - R3 user prompt（会话倒数第2条，必在首屏）到场 = D-3a 成分已修（翻绿判别子）；
  - echo 工具输出卡缺席 = D-3c 已登记成分（归 B5，不算新缺陷）；
  - R1（最老轮）若缺席首屏 = AGENT_PAGE_SIZE=5 分页设计（归因，不判红；滚扫保障）。

断言面收窄：
  - echo 参数与 todo 文案带随机后缀 RNDD（防旧会话同串误判；语义原文不变）；
  - 旧消息混入（核会话复用设计）不计入 truth（new_msgs(t0) 差分）。

三值判定：
  场景失效（reload_effective=false / 未定位 / 某轮未 done）→ 重跑不计数；
  核 join 四能力面 + R3 user prompt 到场 → 已闭合（原 UI 缺席成分改判）；
  R3 user prompt 缺席（真 reload 世界线，非分页——倒数第2条必在首屏）→ 未闭合（新信号）。
用法：python test_reports/f13_b3_case9_golden_v3.py run1|run2
"""
import asyncio
import json
import random
import re
import sqlite3
import string
import sys

sys.path.insert(0, r"d:\eureka_agent\test_reports")
import f13_b3_lib as L  # noqa: E402

import websockets  # noqa: E402

RUN = sys.argv[1] if len(sys.argv) > 1 else "run1"
RNDD = "".join(random.choice(string.ascii_lowercase + string.digits) for _ in range(4))
ECHO = "f13-b3-c9-echo-v3-" + RNDD
DB = r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db"
TODO1 = "复核案9" + RNDD
TODO2 = "归档证据" + RNDD

P1 = "请用一句话回答：1+1 等于几？只回答这一句话。"
P2 = ("请用 todowrite 工具创建两条待办：第一条-%s、第二条-%s，第一条标记 in_progress" % (TODO1, TODO2))
P3 = ("依次执行：1) 用 read 工具读 d:/eureka_agent/STARTUP.md 前 10 行；"
      "2) 用 bash 运行 echo " + ECHO + "。逐项报告结果。")

READ_DOM = r"""
(() => {
  const nodes = [...document.querySelectorAll('[class*="message" i]')];
  const texts = nodes.map(n => (n.innerText || '').trim()).filter(t => t.length > 0);
  return JSON.stringify({n: nodes.length, body: document.body.innerText || '', texts});
})()"""

SCROLL_GEOM = r"""(() => {
  const els = [...document.querySelectorAll('*')].filter(el => {
    const s = getComputedStyle(el);
    return (s.overflowY === 'auto' || s.overflowY === 'scroll') && el.scrollHeight > el.clientHeight + 50;
  });
  if (!els.length) return JSON.stringify({found: 0});
  return JSON.stringify({found: els.length, sh: els[0].scrollHeight, ch: els[0].clientHeight});
})()"""

SET_SCROLL = """(() => {
  const els = [...document.querySelectorAll('*')].filter(el => {
    const s = getComputedStyle(el);
    return (s.overflowY === 'auto' || s.overflowY === 'scroll') && el.scrollHeight > el.clientHeight + 50;
  });
  if (els.length) els[0].scrollTop = %d;
  return els.length;
})()"""

KEEP = re.compile(r"[\u4e00-\u9fa5A-Za-z0-9-]")


def norm(s, n=10 ** 9):
    return "".join(KEEP.findall(s or ""))[:n]


async def sweep(ws, nid_ref, agg_body, agg_texts, node_track):
    """步进滚扫：每步读 innerText 聚合（视口外文本在 innerText 中缺席——逐步采样消除盲区）。"""
    geom = json.loads(await L.call(ws, nid_ref[0], SCROLL_GEOM)); nid_ref[0] += 1
    sh = geom.get("sh") or 0
    if not sh:
        return agg_body, agg_texts, geom
    y = 0
    while y <= sh:
        await L.call(ws, nid_ref[0], SET_SCROLL % y); nid_ref[0] += 1
        await asyncio.sleep(0.4)
        dstep = json.loads(await L.call(ws, nid_ref[0], READ_DOM)); nid_ref[0] += 1
        agg_body += "\n" + dstep["body"]; agg_texts += dstep["texts"]
        y += 300
    await asyncio.sleep(1.5)
    d = json.loads(await L.call(ws, nid_ref[0], READ_DOM)); nid_ref[0] += 1
    agg_body += "\n" + d["body"]; agg_texts += d["texts"]; node_track.append(d["n"])
    geom2 = json.loads(await L.call(ws, nid_ref[0], SCROLL_GEOM)); nid_ref[0] += 1
    await L.call(ws, nid_ref[0], SET_SCROLL % 0); nid_ref[0] += 1
    return agg_body, agg_texts, geom2


def tokenize(raw):
    """词元化：CJK 连续段（≥3字）+ ASCII 词（≥4字符），用于渲染形态差异下的在场判定。"""
    toks = re.findall(r"[\u4e00-\u9fa5]{3,}|[A-Za-z0-9][A-Za-z0-9_-]{3,}", raw or "")
    return [t for t in toks if len(t) >= 3][:12]


async def main():
    ev = {"case": "case9_golden_v3", "run": RUN, "rnd": RNDD, "echo": ECHO,
          "design": "三连注入（qa/todo/read+bash marker 化）→ 真 reload(v3 自校验) → 四能力面 join + UI 成分对账",
          "red_baseline": "原 R3 user prompt 永久缺席 + echo 缺席（guard 吞 reload 世界线）"}
    page = L.cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=32 * 1024 * 1024) as ws:
        await L.call(ws, 1, "location.hash = '#/agents'")
        await asyncio.sleep(2)

        t0 = L.now_ms()
        ev["t0"] = t0
        sid = None
        nid = 10
        mk = "F13C9" + RNDD
        for label, p in (("R1_qa", P1), ("R2_todo", P2), ("R3_tools", P3)):
            t_inj = L.now_ms()
            fill, fire = await L.inject(ws, nid, "【%s-%s】%s" % (mk, label, p))
            nid += 2
            assert fill == "FILLED" and fire == "ENTER_SENT", "%s 注入失败" % label
            if sid is None:
                sid = await asyncio.to_thread(L.locate_target_session, t0, 90)
                assert sid, "未定位到目标会话"
                ev["sid"] = sid
            msgs, done, _ = await asyncio.to_thread(L.wait_done, sid, t_inj, 240)
            ev.setdefault("rounds", []).append({"label": label, "done": done})
            if not done:
                break
            await asyncio.sleep(1)
        if not sid or not all(r["done"] for r in ev["rounds"]):
            ev["verdict"] = "场景失效（某轮未完成/会话未定位，重跑不计数）"
            L.save("case9_golden/v3_%s.json" % RUN, ev); print(ev["verdict"]); return

        # reload（v3 自校验）
        href_b = await L.call(ws, nid, "location.href"); nid += 1
        to_b = await L.call(ws, nid, "performance.timeOrigin"); nid += 1
        await ws.send(json.dumps({"id": nid, "method": "Runtime.evaluate",
                                  "params": {"expression": "location.reload()"}}))
    await asyncio.sleep(15)

    page = L.cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=32 * 1024 * 1024) as ws2:
        nid_ref = [100]
        href_a = await L.call(ws2, nid_ref[0], "location.href"); nid_ref[0] += 1
        to_a = await L.call(ws2, nid_ref[0], "performance.timeOrigin"); nid_ref[0] += 1
        ev["reload"] = {"href_before": href_b, "href_after": href_a,
                        "timeorigin_before": to_b, "timeorigin_after": to_a,
                        "reload_effective": to_a != to_b}
        if not ev["reload"]["reload_effective"]:
            ev["verdict"] = "场景失效（reload 未生效，重跑）"
            L.save("case9_golden/v3_%s.json" % RUN, ev); print(ev["verdict"]); return
        await asyncio.sleep(10)
        d1 = json.loads(await L.call(ws2, nid_ref[0], READ_DOM)); nid_ref[0] += 1
        agg_body, agg_texts, node_track = d1["body"], list(d1["texts"]), [d1["n"]]
        agg_body, agg_texts, _g2 = await sweep(ws2, nid_ref, agg_body, agg_texts, node_track)
        agg_body, agg_texts, _g3 = await sweep(ws2, nid_ref, agg_body, agg_texts, node_track)
        await asyncio.sleep(2)
        d2 = json.loads(await L.call(ws2, nid_ref[0], READ_DOM)); nid_ref[0] += 1
        agg_body += "\n" + d2["body"]; agg_texts += d2["texts"]; node_track.append(d2["n"])

    # ---- 核四能力面 join（本轮差分） ----
    msgs = L.messages(sid)
    m0 = L.new_msgs(msgs, t0)
    off = len(msgs) - len(m0)
    tools = L.tool_parts(m0)
    tool_names = sorted({t for t, s, p in tools})
    ker = {"same_session": True, "sid": sid, "tool_names": tool_names}
    ker["has_text_part"] = any(p.get("type") == "text" and (p.get("text") or "").strip()
                               for m in m0 for p in m.get("parts", []))
    todo_blob = json.dumps([s for t, s, p in tools if t == "todowrite"], ensure_ascii=False)
    ker["todo_contents_hit"] = (TODO1 in todo_blob) and (TODO2 in todo_blob)
    ker["read_completed"] = any(t == "read" and (s.get("status") == "completed") for t, s, p in tools)
    bash_outs = [L.tool_output_text(s) for t, s, p in tools if t == "bash"]
    ker["bash_echo_hit"] = any(ECHO in (o or "") for o in bash_outs)
    ker["join_four_faces"] = (ker["has_text_part"] and ker["todo_contents_hit"]
                              and ker["read_completed"] and ker["bash_echo_hit"])

    con = sqlite3.connect(DB)
    row = con.execute("select agent_session_id, name, updated_at from sessions where agent_session_id=?",
                      (sid,)).fetchone()
    con.close()

    # ---- UI 成分对账（首屏/滚扫两层） ----
    fp_norm = norm(d1["body"]) + norm("\n".join(d1["texts"]))
    sw_norm = norm(agg_body) + norm("\n".join(agg_texts))
    truth = []
    for i, m in enumerate(m0):
        for p in m.get("parts", []):
            if p.get("type") == "text" and (p.get("text") or "").strip():
                full = p.get("text") or ""
                truth.append({"gidx": off + i, "role": m["info"].get("role"),
                              "key": norm(full, 24)[:24], "raw": full[:26],
                              "raw_full": full[:400]})
    first_page = set(range(max(0, len(msgs) - 5), len(msgs)))
    fp_truth = [t for t in truth if t["gidx"] in first_page]
    # 等值双口径：连续串（严格）+ 词元集（渲染形态差异降级——markdown 表格渲染打乱字符
    # 连续性时，连续串假阴性；词元全在场=结构性在场，v3_run1 器械修正依据：
    # v3_run1_dom.txt grep 实证「已创建两条待办/逐项结果」在场而连续串 miss）
    def tok_hit(t, blob):
        toks = tokenize(t.get("raw_full") or t["raw"])
        return bool(toks) and all(norm(tk) in blob for tk in toks)

    fp_miss = [t for t in fp_truth if t["key"] not in fp_norm and not tok_hit(t, fp_norm)]
    sw_miss = [t for t in truth if t["key"] not in sw_norm and not tok_hit(t, sw_norm)]
    form_diff = [t["gidx"] for t in truth if t["key"] not in sw_norm and t not in sw_miss]
    # R3 user prompt 判别子（原红）：P3 注入文本 = 消息列表中倒数第 2~3 条 → 首屏内
    r3_user = [t for t in truth if t["role"] == "user" and "依次执行" in t["raw"]]
    r3_user_hit_fp = any("依次执行" in t["raw"] and t["key"] in fp_norm for t in r3_user)
    r3_user_hit_sw = any("依次执行" in t["raw"] and t["key"] in sw_norm for t in r3_user)
    ev["kernel"] = ker
    ev["registry"] = {"registered": bool(row), "row": str(row)[:120] if row else None}
    ev["ui"] = {
        "msg_nodes_first": d1["n"], "sweep_node_track": node_track,
        "r3_user_prompt_in_first_page": r3_user_hit_fp,
        "r3_user_prompt_in_sweep": r3_user_hit_sw,
        "echo_tool_output_in_dom": norm(ECHO) in sw_norm,
        "todo_contents_in_dom": (norm(TODO1) in sw_norm) and (norm(TODO2) in sw_norm),
        "first_page_truth_n": len(fp_truth), "first_page_miss_n": len(fp_miss),
        "first_page_misses": [{k: v for k, v in t.items() if k != "raw_full"} for t in fp_miss],
        "sweep_truth_n": len(truth), "sweep_miss_n": len(sw_miss),
        "sweep_misses": [{k: v for k, v in t.items() if k != "raw_full"} for t in sw_miss],
        "render_form_diff_gidx": form_diff,
    }

    if not ker["join_four_faces"]:
        ev["verdict"] = "未闭合（核 join 四能力面缺：见 kernel 字段）"
    elif not r3_user_hit_sw:
        ev["verdict"] = ("未闭合（R3 user prompt 在真 reload 后仍缺席（首屏内条目，非分页）——"
                         "新信号：D-3 第三态之外的成分）")
    else:
        fp_note = "首屏%d/%d" % (len(fp_truth) - len(fp_miss), len(fp_truth))
        sw_note = "滚扫%d/%d" % (len(truth) - len(sw_miss), len(truth))
        echo_note = "echo=%s（D-3c 已登记成分，归 B5）" % ev["ui"]["echo_tool_output_in_dom"]
        fd_note = "；渲染形态差异%d条（连续串miss而词元全在场，markdown表格重排）" % len(form_diff) if form_diff else ""
        ev["verdict"] = ("已闭合（核 join 四面绿 + R3 user prompt 到场（%s；%s）%s；%s）"
                         % (fp_note, sw_note, echo_note, fd_note))

    L.save("case9_golden/v3_%s.json" % RUN, ev)
    with open(r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B3\case9_golden"
              r"\v3_%s_dom.txt" % RUN, "w", encoding="utf-8") as f:
        f.write(agg_body[:150000])
    print("sid:", sid, "| kernel:", json.dumps(ker, ensure_ascii=False))
    print("db_registered:", bool(row))
    print("ui:", json.dumps({k: v for k, v in ev["ui"].items() if not k.endswith("misses")}, ensure_ascii=False))
    print("verdict:", ev["verdict"])


if __name__ == "__main__":
    asyncio.run(main())
