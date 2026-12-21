# -*- coding: utf-8 -*-
"""L-DLR analysis helper (logs + captures + result.json) for REPRO/RESULT evidence."""
import json
import os
import re
import sys
import collections

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = r"D:\eureka_agent\test_reports\instances\dev-341\userData\logs\app.2026-12-05.log"


def load_result(run_id):
    p = os.path.join(HERE, "run_" + run_id, "result.json")
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def capture_counts(run_id, which):
    p = os.path.join(HERE, "run_" + run_id, "captures", which)
    c = collections.Counter()
    order = []
    if not os.path.isfile(p):
        return c, order
    for line in open(p, encoding="utf-8"):
        try:
            r = json.loads(line)
        except Exception:
            continue
        c[r["type"]] += 1
        order.append(r["type"])
    return c, order


def log_events_between(start_ts, end_ts):
    if not os.path.isfile(LOG):
        return None
    c = collections.Counter()
    finished = 0
    for line in open(LOG, encoding="utf-8", errors="replace"):
        m = re.search(r'"timestamp":"2026-12-05 (\d\d:\d\d:\d\d)', line)
        if not m:
            continue
        t = m.group(1)
        if not (start_ts <= t <= end_ts):
            continue
        if "Eureka stream finished" in line:
            finished += 1
        mt = re.search(r'"type":"([^"]+)"', line)
        if "Eureka kernel event" in line and mt:
            c[mt.group(1)] += 1
    return {"types": dict(c), "stream_finished": finished,
            "has_text": any(k.startswith("session.next.text") for k in c)}


def summarize(run_id):
    r = load_result(run_id)
    out = {
        "run_id": run_id,
        "status": r.get("status"),
        "turns_posted": r.get("turns_posted"),
        "turn_ack_miss": r.get("turn_ack_miss"),
        "conv_errors": r.get("conv_errors"),
        "acked_live_ratio": r.get("acked_live_ratio"),
        "elapsed_s": r.get("elapsed_s"),
        "db": r.get("extra", {}).get("db_counts"),
    }
    bc, bord = capture_counts(run_id, "bridge_api_event.jsonl")
    out["bridge_counts"] = dict(bc)
    out["bridge_has_text_delta"] = bc.get("session.next.text.delta", 0)
    out["bridge_has_step_ended"] = bc.get("session.next.step.ended", 0)
    # order check: first turn step.ended vs first text.started
    try:
        i_step = bord.index("session.next.step.ended")
        i_text = bord.index("session.next.text.started")
        out["first_step_before_text"] = i_step < i_text
    except ValueError:
        out["first_step_before_text"] = None
    return out


if __name__ == "__main__":
    for rid in sys.argv[1:]:
        print(json.dumps(summarize(rid), ensure_ascii=False, indent=2))
