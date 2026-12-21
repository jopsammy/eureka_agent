#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Leaf independent Task-4 regression probe (read-only data plane).
Direct kernel API 23336 (NOT GUI/CDP). Validates that the renderer-only change did
not disturb the kernel/bridge data plane:
  ① tool turn: bash echo -> tool.call + tool.result present, terminal ok
  ② token: message.assistant usage / step.ended tokens present & sane
  ③ termination: completed or cancelled
  ④ multi-turn: same session, two consecutive turns each with content bearing parts
Deadline bounded; no secrets printed.
"""
import json, os, sqlite3, threading, time
import requests

BASE = "http://127.0.0.1:23336"
MODULES = os.path.join("D:\\", "eureka_agent", "modules")
DB = None
for name in os.listdir(MODULES):
    if "EurekaProkaryon" in name:
        cand = os.path.join(MODULES, name, "data", "truth_eureka.db")
        if os.path.exists(cand):
            DB = cand
            break
MODEL = "deepseek-flash"; PROVIDER = "Cherry-deepseek"
HERE = os.path.dirname(os.path.abspath(__file__))
HARD_DEADLINE = time.monotonic() + 280  # overall


def ems():
    return time.time() * 1000.0


def db_events(sid):
    c = sqlite3.connect("file:" + DB.replace("\\", "/") + "?mode=ro", uri=True)
    try:
        return [[r[0], r[1], r[2], r[3]] for r in c.execute(
            "SELECT type, seq, appended_at_ms, data FROM event WHERE aggregate_id=? ORDER BY seq", (sid,))]
    finally:
        c.close()


def jload(s):
    try:
        return json.loads(s or "{}")
    except Exception:
        return {}


def db_max_seq(sid):
    c = sqlite3.connect("file:" + DB.replace("\\", "/") + "?mode=ro", uri=True)
    try:
        r = c.execute("SELECT MAX(seq) FROM event WHERE aggregate_id=?", (sid,)).fetchone()
        return r[0] if r and r[0] is not None else -1
    finally:
        c.close()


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
        self.step_types = set()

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
                        except Exception:
                            row = {}
                        with self.lock:
                            self.frames.append({"type": cur.get("type"), "row": row})
                            if "step" in str(cur.get("type")):
                                self.step_types.add(cur.get("type"))
                        if cur.get("type") == "session.terminal":
                            self.done.set(); break
                    cur = {}
                    continue
                if line.startswith("event:"):
                    cur["type"] = line[6:].strip()
                elif line.startswith("data:"):
                    cur["data"] = cur.get("data", "") + line[5:].strip()
            r.close()
        except Exception:
            pass
        finally:
            self.done.set()


def wait_run_new_terminal(sid, reader, dl_sec_mono, baseline_seq):
    """wait until a NEW session.terminal (seq > baseline_seq) appears in DB, or deadline.
    Does NOT rely on GET /session state (stale terminal from a prior turn)."""
    while time.monotonic() < dl_sec_mono:
        try:
            c = sqlite3.connect("file:" + DB.replace("\\", "/") + "?mode=ro", uri=True)
            try:
                r = c.execute("SELECT MAX(seq) FROM event WHERE aggregate_id=? AND type='session.terminal' AND seq>?",
                              (sid, baseline_seq)).fetchone()
            finally:
                c.close()
            if r and r[0] is not None:
                time.sleep(0.2); break
        except Exception:
            pass
        # NOTE: do NOT break on reader.done -- SSE replays historical session.terminal
        # (after_seq=-1) so done can be set by a PRIOR turn's terminal.
        time.sleep(0.12)
    reader.done.wait(timeout=2)


def run_turn(sid, prompt, tag):
    rec = {"tag": tag, "sid": sid}
    deadline = min(HARD_DEADLINE, time.monotonic() + 115)
    baseline_seq = db_max_seq(sid)
    rec["baseline_seq"] = baseline_seq
    reader = Reader(sid, deadline); reader.start(); time.sleep(0.15)
    t_send = ems(); rec["t_send"] = round(t_send, 1)
    try:
        pr = requests.post(BASE + "/session/%s/prompt" % sid, json={"text": prompt}, timeout=(8, 30))
    except Exception as e:
        rec["verdict"] = "BLOCKED"; rec["reason"] = "prompt_exc:" + repr(e); return rec
    rec["prompt_status"] = pr.status_code
    if pr.status_code >= 400:
        rec["verdict"] = "BLOCKED"; rec["reason"] = "prompt_%d" % pr.status_code
        rec["prompt_body"] = (pr.text or "")[:200]
        reader.done.wait(timeout=5); return rec
    wait_run_new_terminal(sid, reader, min(deadline, time.monotonic() + 108), baseline_seq)

    # Use DB truth for terminal/token/tool; only events belonging to THIS turn (seq > baseline)
    evs = [e for e in db_events(sid) if e[1] > baseline_seq]
    run_evs = evs
    types = [e[0] for e in run_evs]
    rec["n_db_events_run"] = len(run_evs)
    rec["db_types"] = types

    # ③ terminal (completed/cancelled)
    terms = [e for e in run_evs if e[0] == "session.terminal"]
    term_reason = None; term_error = None
    if terms:
        d = jload(terms[-1][3])
        term_reason = d.get("reason") or d.get("cause")
        term_error = d.get("error_code")
    rec["terminal_reason"] = term_reason
    rec["terminal_error_code"] = term_error
    rec["terminal_ms"] = round(terms[-1][2] - t_send, 1) if terms else None
    term_ok = term_reason in ("completed", "cancelled", "run_completed", "interrupted")

    # ② token from message.assistant usage
    usages = []
    for e in run_evs:
        if e[0] == "message.assistant":
            d = jload(e[3])
            u = d.get("usage")
            if u:
                usages.append(u)
    rec["usages"] = usages
    tok_ok = False
    for u in usages:
        if isinstance(u, dict):
            tot = u.get("total") or u.get("total_tokens") or (u.get("input", 0) + u.get("output", 0))
            if isinstance(tot, (int, float)) and tot > 0:
                tok_ok = True
    rec["step_ended_seen_in_sse"] = sorted(reader.step_types)

    # ① tool frames (tool turn)
    calls = [e for e in run_evs if e[0] == "tool.call"]
    results = [e for e in run_evs if e[0] == "tool.result"]
    rec["n_tool_call"] = len(calls); rec["n_tool_result"] = len(results)
    tool_detail = []
    for e in calls:
        d = jload(e[3]); tool_detail.append({"dir": "call", "name": d.get("name"), "has_input": d.get("arguments") is not None})
    for e in results:
        d = jload(e[3]); tool_detail.append({"dir": "result", "name": d.get("name"), "ok": d.get("ok"), "has_content": d.get("content") is not None})
    rec["tool_detail"] = tool_detail

    # ④ content-bearing parts (per turn)
    content_parts = [e for e in run_evs if e[0] in ("part.text", "part.reasoning", "part.text.started", "part.reasoning.started", "part.text.delta", "part.reasoning.delta")]
    text_or_reasoning = [e for e in run_evs if e[0] in ("part.text", "part.reasoning")]
    has_content = len(text_or_reasoning) > 0 or any(e[0] in ("part.text.delta", "part.reasoning.delta") for e in run_evs)
    rec["n_content_parts"] = len(content_parts)
    rec["has_content"] = bool(has_content)
    # token presence text sample
    sample = None
    for e in run_evs:
        if e[0] in ("part.text", "part.reasoning"):
            d = jload(e[3]); t = d.get("text")
            if isinstance(t, str) and t.strip():
                sample = t.strip()[:60]; break
    rec["content_sample"] = sample

    rec["checks"] = {"terminal_ok": bool(term_ok), "token_ok": bool(tok_ok),
                     "content_ok": bool(has_content), "tool_ok": None}
    if tag == "turn1_tool":
        tool_ok = len(calls) >= 1 and len(results) >= 1 and all(td.get("has_input") for td in tool_detail if td["dir"] == "call")
        rec["checks"]["tool_ok"] = bool(tool_ok)
    # verdict
    req = [v for k, v in rec["checks"].items() if v is not None]
    if not terms:
        rec["verdict"] = "UNDECIDABLE"; rec["reason"] = "no session.terminal in DB for run"
    else:
        rec["verdict"] = "PASS" if all(req) else "FAIL"
        if not all(req):
            rec["reason"] = {k: v for k, v in rec["checks"].items() if v is not None and not v}
    return rec


def main():
    t0 = time.monotonic()
    out = {"base": BASE, "db": DB, "turns": [], "note": None}
    # preflight: kernel reachable
    try:
        h = requests.get(BASE + "/session", timeout=(5, 8))
        out["preflight_session_status"] = h.status_code
    except Exception as e:
        out["preflight_error"] = repr(e)
        out["verdict"] = "BLOCKED"
        out["reason"] = "kernel 23336 unreachable"
        _write(out); return
    # create one session for both turns
    try:
        cr = requests.post(BASE + "/session", json={"agent": "eureka",
                           "model": {"provider": PROVIDER, "model_id": MODEL}, "title": "wave5_leaf_verify_reg"},
                           timeout=(8, 20))
        sid = sid_of(cr.json())
    except Exception as e:
        out["verdict"] = "BLOCKED"; out["reason"] = "create_exc:" + repr(e); _write(out); return
    out["sid"] = sid
    if not sid:
        out["verdict"] = "BLOCKED"; out["reason"] = "no_sid"; out["create_body"] = cr.text[:300]; _write(out); return

    # Turn 1: tool (bash echo hi)
    if time.monotonic() < HARD_DEADLINE:
        r1 = run_turn(sid, "请使用 bash 工具执行命令 `echo hi`，拿到工具返回结果后，只回复 ok。", "turn1_tool")
        out["turns"].append(r1)
        print("[turn1_tool] verdict=%s checks=%s term=%s tools=%s/%s" % (
            r1.get("verdict"), r1.get("checks"), r1.get("terminal_reason"),
            r1.get("n_tool_call"), r1.get("n_tool_result")), flush=True)
    # Turn 2: same session, simple content
    if time.monotonic() < HARD_DEADLINE:
        r2 = run_turn(sid, "用一句话说明为什么 1+1=2。", "turn2_same_session")
        out["turns"].append(r2)
        print("[turn2_same_session] verdict=%s checks=%s term=%s content=%s" % (
            r2.get("verdict"), r2.get("checks"), r2.get("terminal_reason"), r2.get("content_sample")), flush=True)

    # overall verdict: PASS if both turns PASS; if turn2 BLOCKED due to session-final, downgrade note
    verdicts = [t.get("verdict") for t in out["turns"]]
    if all(v == "PASS" for v in verdicts) and len(verdicts) == 2:
        out["verdict"] = "PASS"
    elif any(v == "FAIL" for v in verdicts):
        out["verdict"] = "FAIL"
    elif any(v == "BLOCKED" for v in verdicts):
        out["verdict"] = "BLOCKED"
    else:
        out["verdict"] = "UNDECIDABLE"
    out["elapsed_s"] = round(time.monotonic() - t0, 1)
    _write(out)


def _write(out):
    os.makedirs(HERE, exist_ok=True)
    dest = os.path.join(HERE, "t4_kernel_regression.json")
    with open(dest, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("WROTE", dest)
    print(json.dumps({"verdict": out.get("verdict"), "turns": [
        {"tag": t.get("tag"), "verdict": t.get("verdict"), "checks": t.get("checks"),
         "reason": t.get("reason"), "terminal": t.get("terminal_reason")} for t in out.get("turns", [])]},
        ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
