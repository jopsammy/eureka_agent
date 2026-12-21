# -*- coding: utf-8 -*-
"""Independent recompute of L-DLR ordering evidence (verify3). Read-only."""

import json
import os

B = r"D:\eureka_agent\test_reports\longrun_soak\wave3\L-DLR"
OUT = r"D:\eureka_agent\test_reports\instances\incident_eureka_death\verify3\dlr_recompute.json"

TEXT_TYPES = {
    "session.next.text.started", "session.next.text.delta", "session.next.text.ended",
    "part.text", "part.text.started", "part.text.delta", "part.text.ended",
}


def analyze_capture(path):
    if not os.path.exists(path):
        return {"exists": False}
    events = []
    for line in open(path, encoding="utf-8", errors="replace"):
        line = line.strip()
        if not line:
            continue
        try:
            events.append(json.loads(line))
        except ValueError:
            continue
    per_sid = {}
    step_first = 0
    text_first = 0
    transitions = []
    for e in events:
        sid = e.get("sid") or ""
        typ = e.get("type") or ""
        st = per_sid.setdefault(sid, {"seen_text": False})
        if typ in TEXT_TYPES:
            st["seen_text"] = True
        elif typ == "session.next.step.ended":
            if st["seen_text"]:
                text_first += 1
                kind = "text_first"
            else:
                step_first += 1
                kind = "step_first"
            transitions.append({"sid": sid, "kind": kind, "ts": e.get("ts")})
            st["seen_text"] = False
    return {
        "exists": True, "events": len(events),
        "step_ended_before_text_count": step_first,
        "text_before_step_ended_count": text_first,
        "first_transition": transitions[0] if transitions else None,
        "text_events": sum(1 for e in events if (e.get("type") or "") in TEXT_TYPES),
        "step_ended_events": sum(1 for e in events if (e.get("type") or "") == "session.next.step.ended"),
    }


def run_info(run):
    d = os.path.join(B, run)
    rp = os.path.join(d, "result.json")
    r = json.load(open(rp, encoding="utf-8")) if os.path.exists(rp) else {}
    tp = os.path.join(d, "turns.jsonl")
    turns = []
    if os.path.exists(tp):
        turns = [json.loads(l) for l in open(tp, encoding="utf-8") if l.strip()]
    post = sum(1 for t in turns if t.get("posted"))
    ack = sum(1 for t in turns if t.get("acked"))
    return {
        "result": {k: r.get(k) for k in (
            "status", "turns_posted", "turns_done", "turn_ack_miss",
            "acked_live_ratio", "conv_errors")},
        "turns_rows": len(turns), "posted": post, "acked": ack,
        "capture": analyze_capture(os.path.join(d, "captures", "bridge_api_event.jsonl")),
    }


def main():
    out = {}
    for run in ("run_RED_20", "run_GREEN_UNIQ_20", "run_LAG_INJ_10"):
        out[run] = run_info(run)
    rp = os.path.join(B, "run_INJECT", "result.json")
    out["run_INJECT"] = json.load(open(rp, encoding="utf-8")) if os.path.exists(rp) else {}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(OUT)


if __name__ == "__main__":
    main()
