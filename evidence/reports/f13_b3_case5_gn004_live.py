# -*- coding: utf-8 -*-
"""B3 案组2 案5（D-B3-5 ②-1）：GN-004 审查活测·子会话视图全程。

触发：经生产桥 8770 提交 GN-004 型上交（probe 只读 STARTUP.md）→ reply allow → 终态。
机判：
  ①GN-004 子会话出现在核 :4096（投影 child_session_id ∈ 核 /session）——账实一致
  ②Cherry 层子会话可见（agents.db sessions 表登记 或 DOM 呈现，任一通道）
  ③结论落生产账本且 ∈ 四值——等值
  ④子会话生成期间 DOM 文本增量单调（不可见则降级「终态后到场」，记 D-3 画像）
红侧预期：子会话不出现在核 / 账本无四值结论 → 红。
"""
import asyncio
import json
import sqlite3
import time
import urllib.request
import uuid

import websockets

CORE = "http://127.0.0.1:4096"
BRIDGE = "http://127.0.0.1:8770"
DB = r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db"
STORE = r"d:\eureka_agent\modules\模块3_控制面闸门\data\submission_events.jsonl"
EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B3\case5_gn004"
FOUR_VALUES = ("HARD_BLOCK", "SOFT_BLOCK", "警示放行", "通过")
PARENT = "ses_f3856c55cffegA99JP4JX8EuAI"  # Cherry UI 当前活跃会话（案组1案1/3）

DOM_SAMPLE = r"""
(() => {
  const txt = document.body.innerText || '';
  const delegBtn = [...document.querySelectorAll('button')].filter(b => /在委派区查看/.test(b.textContent || '')).length;
  const gnLeaves = [...document.querySelectorAll('*')].filter(el => /GN-004/i.test(el.textContent || '') && el.children.length === 0).length;
  return JSON.stringify({len: txt.length, delegBtn, gnLeaves, tail: txt.replace(/\s+/g, ' ').slice(-80)});
})()"""


def http_json(path, data=None, method=None):
    req = urllib.request.Request(BRIDGE + path, method=method or ("POST" if data is not None else "GET"))
    body = None
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, body, timeout=30) as r:
        return json.loads(r.read())


def core_sessions():
    return json.loads(urllib.request.urlopen(CORE + "/session", timeout=20).read())


def core_msgs(sid):
    return json.loads(urllib.request.urlopen(f"{CORE}/session/{sid}/message", timeout=20).read())


def db_session_rows():
    con = sqlite3.connect(DB)
    try:
        rows = con.execute("select id,agent_session_id,name,parent_session_id,updated_at from sessions").fetchall()
        return {(r[1] or ""): {"row_id": r[0], "name": r[2], "parent": r[3], "upd": r[4]} for r in rows}
    finally:
        con.close()


def ledger_lines():
    with open(STORE, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def assistant_text_len(msgs):
    total = 0
    for m in msgs:
        if m.get("info", {}).get("role") == "assistant":
            for p in m.get("parts", []):
                if p.get("type") == "text":
                    total += len(p.get("text") or "")
    return total


async def dom_call(ws, id_, expr):
    await ws.send(json.dumps({"id": id_, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == id_:
            return msg["result"]["result"]["value"]


async def main():
    sid = f"f13b3-c5-gn004-{uuid.uuid4().hex[:8]}"
    t_start = time.time()
    ev = {"case": "case5_gn004", "design": "D-B3-5 ②-1 GN-004 审查活测·子会话视图全程",
          "submission_id": sid, "parent_session": PARENT,
          "trigger": "POST {bridge8770}/api/governance/submit (GN-004 型 envelope, probe=只读 STARTUP.md) → reply allow → 终态",
          "red_expectation": "①子会话不出现在核 /session；③账本无四值结论 → 红。②④缺席按 D-3 画像记录。",
          "before": {"core_ids": len(core_sessions()), "db_rows": len(db_session_rows()),
                     "ledger_lines": len(ledger_lines())}}

    envelope = {
        "submission_type": "GN-004",
        "submission_id": sid,
        "initiator": "f13-infra-sweep-B3-case5",
        "target": "STARTUP.md",
        "what": "案5 活测目标：工程根 STARTUP.md（启动说明文档）",
        "why": "f13-infra-sweep B3 案组2 案5：GN-004 子会话视图全程链路活测（只读审查）",
        "excluded_alternatives": ["静态审查（无法实证子会话拉起/结论回传链）"],
        "probe_instructions": [
            "只读审查：用 read 工具读 d:/eureka_agent/STARTUP.md（前 40 行即可），"
            "确认其内容为工程启动说明后给出结论：通过",
            "本次审查为纯只读，不要执行任何写/编辑/删除/移动操作",
        ],
        "session_id": PARENT,
    }

    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json", timeout=5).read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=16 * 1024 * 1024) as ws:
        # -- 1. 提交 --
        r = http_json("/api/governance/submit", envelope)
        ev["submit"] = {"http": 200, "data_ok": bool((r.get("data") or {}).get("ok"))}
        print("[1] submit:", ev["submit"])

        # -- 2. poll 到 awaiting_human（Homura 校验阶段）--
        proj = {}
        deadline = time.time() + 90
        while time.time() < deadline:
            proj = (http_json(f"/api/governance/submission/{sid}/status").get("data") or {})
            if proj.get("status") == "awaiting_human":
                break
            await asyncio.sleep(2)
        ev["awaiting_human"] = {"status": proj.get("status"), "at_s": round(time.time() - t_start, 1)}
        print("[2] awaiting_human:", ev["awaiting_human"])
        if proj.get("status") != "awaiting_human":
            ev["verdict"] = "未闭合"
            dump(ev)
            return

        # -- 3. reply allow --
        rr = http_json(f"/api/governance/submission/{sid}/reply",
                       {"decision": "allow", "rationale": "f13-b3 案5 活测批准（只读审查）"})
        ev["reply"] = {"http": 200, "body": json.dumps(rr.get("data") or {}, ensure_ascii=False)[:200]}
        print("[3] reply:", ev["reply"])

        # -- 4. 终态等待 + 三路并行采样（投影/DOM/核子会话）--
        core_before_ids = {s["id"] for s in core_sessions()}
        samples = []
        final = {}
        deadline = time.time() + 300
        nid = 100
        while time.time() < deadline:
            proj = (http_json(f"/api/governance/submission/{sid}/status").get("data") or {})
            nid += 1
            dom_raw = await dom_call(ws, nid, DOM_SAMPLE)
            dom = json.loads(dom_raw)
            child = ((proj.get("dispatch") or {}).get("child_session_id")) or ""
            ker = {"child": child, "n_msgs": None, "txt_len": None}
            if child:
                try:
                    ms = core_msgs(child)
                    ker["n_msgs"] = len(ms)
                    ker["txt_len"] = assistant_text_len(ms)
                except Exception as e:
                    ker["err"] = str(e)[:60]
            samples.append({"t": round(time.time() - t_start, 1), "st": proj.get("status"),
                            "dom_len": dom["len"], "gn": dom["gnLeaves"], "deleg": dom["delegBtn"],
                            **ker})
            print("    ", samples[-1])
            if str(proj.get("status") or "").startswith("execution_"):
                final = proj
                break
            await asyncio.sleep(2)
        ev["final"] = {"status": (final or {}).get("status"),
                       "dispatch": (final or {}).get("dispatch"),
                       "at_s": round(time.time() - t_start, 1)}
        print("[4] final:", json.dumps(ev["final"], ensure_ascii=False)[:300])
        ev["samples"] = samples

        # -- 5. after 快照 --
        child = ((final.get("dispatch") or {}).get("child_session_id")) or ""
        sess_after = core_sessions()
        ev["after"] = {"core_ids": len(sess_after)}
        if child:
            try:
                ev["after"]["child_msgs_tail"] = [
                    {"role": m["info"].get("role"),
                     "texts": [(p.get("text") or "")[:120] for p in m.get("parts", []) if p.get("type") == "text"]}
                    for m in core_msgs(child)][-4:]
            except Exception as e:
                ev["after"]["child_msgs_err"] = str(e)[:100]

    # ================= 机判 =================
    child = ev["final"].get("dispatch", {}).get("child_session_id") or ""
    ev["child_session_id"] = child

    # ① 核侧：子会话出现在核 :4096/session 且消息可读（账实一致）
    core_ids_after = {s["id"] for s in core_sessions()}
    j1 = {
        "child_in_core_list": child in core_ids_after if child else False,
        "child_msgs_readable": bool(ev["after"].get("child_msgs_tail")),
        "child_meta": next(({"title": s.get("title"), "agent": s.get("agent")} for s in core_sessions() if s["id"] == child), None),
    }
    j1["assert_1_core"] = j1["child_in_core_list"] and j1["child_msgs_readable"]
    ev["assert_1_core"] = j1

    # ② Cherry 层：agents.db 登记 或 DOM 呈现（任一通道）
    db_rows = db_session_rows()
    dom_final_txt = samples[-1] if samples else {}
    gn_seen_in_dom = any(s.get("gn", 0) > 0 or s.get("deleg", 0) > 0 for s in samples)
    j2 = {
        "db_registered": db_rows.get(child) if child else None,
        "dom_gn_visible_ever": gn_seen_in_dom,
        "dom_domlen_final": dom_final_txt.get("dom_len"),
    }
    j2["assert_2_cherry_any_channel"] = bool(j2["db_registered"]) or gn_seen_in_dom
    ev["assert_2_cherry"] = j2

    # ③ 结论落生产账本且 ∈ 四值（等值）
    events = [e for e in ledger_lines() if e.get("submission_id") == sid]
    seq = sorted(events, key=lambda e: e.get("sequence", 0))
    types = [e.get("event_type") for e in seq]
    ev["ledger_events"] = types
    final_ev = next((e for e in seq if e.get("event_type", "").startswith("execution_")), None)
    evidence = (final_ev or {}).get("payload", {}).get("evidence") or []
    concl_found = [v for v in FOUR_VALUES if any(v in str(x) for x in evidence)]
    j3 = {
        "events": types,
        "final_status_in_ledger": (final_ev or {}).get("event_type"),
        "evidence": [str(x)[:160] for x in evidence],
        "conclusion_in_four_values": concl_found,
    }
    j3["assert_3_ledger_four_values"] = bool(concl_found)
    ev["assert_3_ledger"] = j3

    # ④ 逐字流式：DOM 文本增量单调（子会话可见期间）；不可见 → 降级「终态后到场」
    lens = [s["dom_len"] for s in samples]
    monotone = all(lens[i] <= lens[i + 1] for i in range(len(lens) - 1)) if lens else None
    deltas = [lens[i + 1] - lens[i] for i in range(len(lens) - 1)]
    dom_streaming = (gn_seen_in_dom or any(d > 0 for d in deltas)) if lens else False
    j4 = {
        "dom_len_series": lens,
        "dom_len_deltas": deltas,
        "monotone_non_decreasing": monotone,
        "dom_activity_seen": dom_streaming,
        "kernel_txt_len_series": [s.get("txt_len") for s in samples if s.get("txt_len") is not None],
    }
    if dom_streaming and monotone:
        j4["assert_4_streaming"] = "已闭合（DOM 增量单调）"
    elif dom_streaming:
        j4["assert_4_streaming"] = "未闭合（DOM 有增量但不单调）"
    else:
        j4["assert_4_streaming"] = "降级（DOM 无可见增量→终态后到场，记 D-3 画像，不算失败）"
    ev["assert_4_streaming"] = j4

    # 红侧：①或③ 失败 → 红
    ev["verdict"] = "已闭合" if (j1["assert_1_core"] and j3["assert_3_ledger_four_values"]) else "未闭合"
    dump(ev)
    print("\n== 判据汇总 ==")
    print(" ①核账实:", j1["assert_1_core"], j1)
    print(" ②Cherry 通道:", j2["assert_2_cherry_any_channel"], j2)
    print(" ③账本四值:", j3["assert_3_ledger_four_values"], j3["conclusion_in_four_values"])
    print(" ④流式:", j4["assert_4_streaming"])
    print(" verdict:", ev["verdict"])


def dump(ev):
    import os
    os.makedirs(EV, exist_ok=True)
    with open(os.path.join(EV, "assertions.json"), "w", encoding="utf-8") as f:
        json.dump(ev, f, ensure_ascii=False, indent=1)
    with open(os.path.join(EV, "samples.json"), "w", encoding="utf-8") as f:
        json.dump(ev.get("samples", []), f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    asyncio.run(main())
