#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""交付3：P0 回归观测（当前共享栈 23336）。只读。
每 scenario 端到端，四项检查三值判定：
  ① 终止：session.terminal reason == run_completed（从 truth DB 读，live 流可能不投递 terminal）
  ② token：message.assistant usage 存在且数值合理（total>0）
  ③ 工具卡：tool.call + tool.result 均存在且 tool.call 含 input(arguments)、tool.result 含输出(content)
  ④ 流式：出现 part.text.started/delta 或 part.reasoning.started/delta，且首可见 ≪ total
场景：tool 回合 / delegation 回合 / 长答（强化流式）。
"""
import json, os, sqlite3, threading, time
import requests

BASE = "http://127.0.0.1:23336"
DB = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
MODEL = "deepseek-flash"; PROVIDER = "Cherry-deepseek"


def ems():
    return time.time() * 1000.0


def db_events(sid):
    c = sqlite3.connect("file:" + DB + "?mode=ro", uri=True)
    try:
        return [[r[0], r[1], r[2], r[3]] for r in c.execute(
            "SELECT type, seq, appended_at_ms, data FROM event WHERE aggregate_id=? ORDER BY seq", (sid,))]
    finally:
        c.close()


def db_find_child(parent_sid):
    c = sqlite3.connect("file:" + DB + "?mode=ro", uri=True)
    try:
        for r in c.execute("SELECT aggregate_id, data FROM event WHERE type='session.created' ORDER BY seq DESC LIMIT 500"):
            try:
                d = json.loads(r[1] or "{}")
            except Exception:  # noqa: BLE001
                d = {}
            if str(d.get("parentID") or "") == parent_sid and r[0] != parent_sid:
                return r[0]
    finally:
        c.close()
    return None


def sid_of(p):
    if not isinstance(p, dict):
        return None
    for k in ("session_id", "id"):
        if isinstance(p.get(k), str):
            return p[k]
    d = p.get("data") or {}
    for k in ("session_id", "id"):
        if isinstance(d.get(k), str):
            return d[k]
    return None


class Reader(threading.Thread):
    def __init__(self, sid, deadline):
        super().__init__(daemon=True)
        self.sid = sid; self.deadline = deadline
        self.frames = []; self.lock = threading.Lock(); self.done = threading.Event()

    def run(self):
        url = "%s/api/event?session_id=%s&after_seq=-1" % (BASE, self.sid)
        cur = {}
        try:
            r = requests.get(url, stream=True, timeout=(8, 30))
            for raw in r.iter_lines(decode_unicode=False):
                if time.monotonic() > self.deadline:
                    break
                if raw is None:
                    continue
                line = raw.decode("utf-8", "replace").rstrip("\r")
                if line == "":
                    if cur:
                        try:
                            row = json.loads(cur.get("data") or "{}")
                        except Exception:  # noqa: BLE001
                            row = {}
                        with self.lock:
                            self.frames.append({"type": cur.get("type"), "row": row})
                        if cur.get("type") == "session.terminal":
                            self.done.set(); break
                    cur = {}
                    continue
                if line.startswith("event:"):
                    cur["type"] = line[6:].strip()
                elif line.startswith("data:"):
                    cur["data"] = cur.get("data", "") + line[5:].strip()
            r.close()
        except Exception:  # noqa: BLE001
            pass
        finally:
            self.done.set()


def run_scenario(tag, prompt, deadline, want_tool=False):
    rec = {"tag": tag}
    cr = requests.post(BASE + "/session", json={"agent": "eureka",
                       "model": {"provider": PROVIDER, "model_id": MODEL}, "title": "leafT_p0_" + tag},
                       timeout=(8, 20))
    sid = sid_of(cr.json()); rec["sid"] = sid
    if not sid:
        rec["verdict"] = "BLOCKED"; rec["reason"] = "no_sid"; return rec
    reader = Reader(sid, deadline); reader.start(); time.sleep(0.15)
    t_send = ems(); rec["t_send"] = round(t_send, 1)
    pr = requests.post(BASE + "/session/%s/prompt" % sid, json={"text": prompt}, timeout=(8, 30))
    rec["prompt_status"] = pr.status_code
    if pr.status_code >= 400:
        rec["verdict"] = "BLOCKED"; rec["reason"] = "prompt_%d" % pr.status_code
        reader.done.wait(timeout=5); return rec
    dl = min(deadline, time.monotonic() + 108)
    while time.monotonic() < dl:
        if reader.done.is_set():
            break
        try:
            if requests.get(BASE + "/session/" + sid, timeout=(5, 8)).json().get("state") == "terminal":
                time.sleep(0.4); break
        except Exception:  # noqa: BLE001
            pass
        time.sleep(0.1)
    reader.done.wait(timeout=2)
    evs = db_events(sid)
    rec["n_db_events"] = len(evs)
    types = [e[0] for e in evs]
    rec["db_types_sample"] = types[:60]

    # ① terminal
    terms = [e for e in evs if e[0] == "session.terminal"]
    rec["terminal_reason"] = None
    if terms:
        d = json.loads(terms[-1][3] or "{}")
        rec["terminal_reason"] = d.get("reason")
        rec["terminal_error_code"] = d.get("error_code")
    rec["terminal_ms"] = round(terms[-1][2] - t_send, 1) if terms else None

    # ② token usage（取 message.assistant 的 usage；DB data JSON）
    usages = []
    for e in evs:
        if e[0] == "message.assistant":
            try:
                d = json.loads(e[3] or "{}")
            except Exception:  # noqa: BLE001
                d = {}
            u = d.get("usage")
            if u:
                usages.append(u)
    rec["usages"] = usages
    tok_ok = any(isinstance(u, dict) and (u.get("total") or u.get("total_tokens") or
                (u.get("input") or 0) + (u.get("output") or 0)) for u in usages)

    # ③ 工具卡
    calls = [e for e in evs if e[0] == "tool.call"]
    results = [e for e in evs if e[0] == "tool.result"]
    rec["n_tool_call"] = len(calls); rec["n_tool_result"] = len(results)
    tool_ok = True
    tool_detail = []
    for e in calls:
        try:
            d = json.loads(e[3] or "{}")
        except Exception:  # noqa: BLE001
            d = {}
        has_input = d.get("arguments") is not None
        tool_detail.append({"dir": "call", "name": d.get("name"), "has_input": has_input})
        tool_ok = tool_ok and has_input
    for e in results:
        try:
            d = json.loads(e[3] or "{}")
        except Exception:  # noqa: BLE001
            d = {}
        has_out = ("content" in d) and (d.get("content") is not None)
        tool_detail.append({"dir": "result", "name": d.get("name"), "ok": d.get("ok"), "has_output": has_out})
        tool_ok = tool_ok and has_out
    rec["tool_detail"] = tool_detail
    if want_tool:
        tool_ok = tool_ok and len(calls) >= 1 and len(results) >= 1

    # ④ 流式
    stream_parts = [e for e in evs if e[0] in ("part.text.started", "part.text.delta",
                                               "part.reasoning.started", "part.reasoning.delta")]
    rec["n_stream_parts"] = len(stream_parts)
    first_vis = min([e[2] for e in stream_parts], default=None)
    last_vis = max([e[2] for e in (stream_parts + [e for e in evs if e[0] in ("part.text", "part.reasoning")])], default=None)
    rec["first_visible_ms"] = round(first_vis - t_send, 1) if first_vis else None
    rec["total_ms"] = rec["terminal_ms"]
    stream_ok = bool(stream_parts) and first_vis and terms and (first_vis - t_send) < (terms[-1][2] - t_send)

    rec["checks"] = {"terminal_run_completed": rec.get("terminal_reason") in ("completed", "run_completed"),
                     "token_usage_ok": bool(tok_ok),
                     "tool_card_ok": bool(tool_ok),
                     "streaming_ok": bool(stream_ok)}
    # 口径注：核原生终结 reason ∈ {interrupted,completed,failed}（event_port TERMINAL_REASONS）；
    # "run_completed" 是桥/opencode-compat 映射名。本探针直连 23336 读核真相，故实际多为 "completed"。
    rec["terminal_reason_note"] = "kernel-native reason=%r; spec 期望 run_completed 属桥侧映射" % rec.get("terminal_reason")
    rec["stream_ratio"] = (round((first_vis - t_send) / max(1.0, (terms[-1][2] - t_send)), 3)
                           if (first_vis and terms) else None)
    rec["child_sid"] = db_find_child(sid)
    # 综合三值
    if not terms:
        rec["verdict"] = "UNDECIDABLE"; rec["reason"] = "no session.terminal in DB"
    else:
        ok = all(rec["checks"].values())
        rec["verdict"] = "PASS" if ok else "FAIL"
        if not ok:
            rec["reason"] = {k: v for k, v in rec["checks"].items() if not v}
    return rec


def main():
    t0 = time.monotonic()
    deadline = t0 + 295
    scenarios = [
        ("tool", "请使用 bash 工具执行命令 `echo hi`，拿到工具返回结果后，只回复 ok。", True),
        ("delegation", "请使用 task 工具（subagent_type=general）让一个子代理计算 1+1 等于几，等它返回结果后，你只回复它给出的数字。", False),
        ("long", "请用大约200个字，简明介绍光合作用的原理与两个阶段。", False),
    ]
    results = []
    for tag, prompt, want_tool in scenarios:
        if time.monotonic() > deadline:
            results.append({"tag": tag, "verdict": "BLOCKED", "reason": "deadline"}); continue
        try:
            results.append(run_scenario(tag, prompt, deadline, want_tool))
        except Exception as e:  # noqa: BLE001
            results.append({"tag": tag, "verdict": "UNDECIDABLE", "reason": repr(e)})
        print("[p0 %s] verdict=%s checks=%s first_vis=%s total=%s" %
              (tag, results[-1].get("verdict"), results[-1].get("checks"),
               results[-1].get("first_visible_ms"), results[-1].get("total_ms")), flush=True)
    out = {"base": BASE, "results": results}
    os.makedirs("run_p0", exist_ok=True)
    with open("run_p0/p0.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("WROTE run_p0/p0.json elapsed", round(time.monotonic() - t0, 1))
    print(json.dumps([{ "tag": r.get("tag"), "verdict": r.get("verdict"),
                        "checks": r.get("checks"), "reason": r.get("reason")} for r in results],
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
