"""B3 案2（D-B3-1 / CS-01 多轮会话）：同一会话 3 轮注入（暗语记取/复述/变换）。
机判：核 t0 后 user==3 且 assistant==3（计数）；轮2 回复含暗语、轮3 含大写暗语（等值，L6 边界记录）；
UI 消息节点差分 ≥6（账实一致：核 ⊇ UI）。红侧预期：若多轮链路断裂（轮次丢失/UI 不增量）则计数/差分红。
"""
import asyncio
import json

import f13_b3_lib as L
import websockets

PROMPTS = [
    "记住暗语 f13-b3-mk42，只回复已记住",
    "暗语是什么？只回复暗语",
    "把暗语每个字母大写后回复",
]
MARK = "f13-b3-mk42"
MARK_UP = "F13-B3-MK42"

UI_COUNT = r"""(() => {
  const nodes = [...document.querySelectorAll('[class*="message message-"]')];
  const byRole = {};
  for (const n of nodes) {
    const m = String(n.className).match(/message-(user|assistant|system|tool)/);
    const r = m ? m[1] : 'other';
    byRole[r] = (byRole[r] || 0) + 1;
  }
  return JSON.stringify({ total: nodes.length, byRole });
})()"""


async def main() -> None:
    ev = {"case": "case2_multiturn", "design": "D-B3-1/CS-01", "prompts": PROMPTS}
    page = L.cdp_page()

    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50 * 1024 * 1024) as ws:
        ui0 = json.loads(await L.call(ws, 50, UI_COUNT))
    ev["ui_before"] = ui0

    t0 = L.now_ms()
    ev["t0"] = t0
    rounds = []
    sid = None
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50 * 1024 * 1024) as ws:
        for i, p in enumerate(PROMPTS):
            fill, fire = await L.inject(ws, 100 + i * 10, p)
            ev.setdefault("inject", []).append({"round": i + 1, "fill": fill, "fire": fire})
            assert fill == "FILLED" and fire == "ENTER_SENT", f"轮{i+1}注入失败"
            if sid is None:
                sid = L.locate_target_session(t0, timeout=90)
                assert sid, "未定位到目标会话"
                ev["target_session"] = sid
            msgs, done, _ = L.wait_done(sid, t0, timeout=240)
            rounds.append({"round": i + 1, "done": done})
            if not done:
                break
            await asyncio.sleep(1.0)

    msgs = L.messages(sid) if sid else []
    m0 = L.new_msgs(msgs, t0)
    n_user = sum(1 for m in m0 if m["info"].get("role") == "user")
    n_asst = sum(1 for m in m0 if m["info"].get("role") == "assistant")

    def asst_texts():
        out = []
        for m in m0:
            if m["info"].get("role") == "assistant":
                out.append("".join(p.get("text", "") for p in m.get("parts", []) if p.get("type") == "text"))
        return out

    texts = asst_texts()
    r2_hit = any(MARK in t for t in texts[1:2]) if len(texts) >= 2 else False
    r3_hit = any(MARK_UP in t.upper() for t in texts[2:3]) if len(texts) >= 3 else False

    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50 * 1024 * 1024) as ws:
        ui1 = json.loads(await L.call(ws, 60, UI_COUNT))
    ev["ui_after"] = ui1
    delta_total = ui1.get("total", 0) - ui0.get("total", 0)

    ev["asserts"] = {
        "K_user_eq_3": n_user == 3,
        "K_assistant_eq_3": n_asst == 3,
        "n_user": n_user, "n_assistant": n_asst,
        "K_r2_mark_echo(eq,L6)": r2_hit,
        "K_r3_upper_echo(eq,L6)": r3_hit,
        "A_ui_delta_ge_6": delta_total >= 6,
        "ui_delta_total": delta_total,
        "ui_delta_by_role": {k: ui1.get("byRole", {}).get(k, 0) - ui0.get("byRole", {}).get(k, 0)
                             for k in set(ui0.get("byRole", {})) | set(ui1.get("byRole", {}))},
    }
    ev["asst_text_digest"] = [t[:200] for t in texts]

    a = ev["asserts"]
    if a["K_user_eq_3"] and a["K_assistant_eq_3"] and a["A_ui_delta_ge_6"]:
        verdict = "已闭合"
    elif not all(r["done"] for r in rounds) or not (a["K_user_eq_3"] and a["K_assistant_eq_3"]):
        verdict = "未闭合"
    else:
        verdict = "已闭合（等值子项按 L6 边界记录）" if (a["K_r2_mark_echo(eq,L6)"] and a["K_r3_upper_echo(eq,L6)"]) else "当前不可判定（计数/差分过但 L6 等值子项未命中）"
    ev["verdict"] = verdict

    p1 = L.save("case2_multiturn/session_messages.json", msgs)
    p2 = L.save("case2_multiturn/assertions.json", ev)
    print(json.dumps({"verdict": verdict, "asserts": a, "session": sid,
                      "asst_text_digest": ev["asst_text_digest"], "evidence": [p1, p2]},
                     ensure_ascii=False, indent=1))


asyncio.run(main())
