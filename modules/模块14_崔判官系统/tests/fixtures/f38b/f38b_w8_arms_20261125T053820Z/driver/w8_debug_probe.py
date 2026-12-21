# -*- coding: utf-8 -*-
"""W8-A diagnostic: replay a REAL W7 session (truth-DB events) through the REAL
CheckpointProducer(arm=S2,k=1) with read-only instrumentation to pinpoint why
S2 never publishes (after_mismatch / runtime / before image). No product change.
"""
import json
import os
import shutil
import sqlite3
import sys
import traceback

REPO = r"D:\eureka_agent"
MODULES = os.path.join(REPO, "modules")
if MODULES not in sys.path:
    sys.path.insert(0, MODULES)
W7 = r"D:\eureka_agent\test_reports\f38\f38b_w7_arms_20261124T163559Z"
SID = "ses_zgtfm4desdchr6zpcsmjqplc"
WD = r"sandbox/undo_turn_e2e/rd_trace_w7"
RD = sys.argv[1]
OUT = os.path.join(RD, "diag")


def load_frames():
    db = os.path.join(W7, "kernel", "truth_eureka.db")
    c = sqlite3.connect(db)
    rows = list(c.execute(
        "select event_id,seq,type,data,durable from event where aggregate_id=? order by seq", (SID,)))
    c.close()
    frames = []
    for eid, seq, typ, data, durable in rows:
        d = {}
        try:
            d = json.loads(data) if data else {}
        except Exception:
            d = {}
        raw = {"id": eid, "aggregate_id": SID, "type": typ, "data": d}
        if isinstance(seq, int):
            raw["seq"] = int(seq)
        frames.append((typ, raw))
    return frames


def main():
    os.makedirs(OUT, exist_ok=True)
    log = []
    frames = load_frames()
    log.append("frames=%d types=%s" % (len(frames), sorted({t for t, _ in frames})))
    from 模块14_崔判官系统.cui.producer import CheckpointProducer  # noqa

    wdir = os.path.join(REPO, WD.replace("/", os.sep))
    files = [os.path.join(wdir, n) for n in os.listdir(wdir)] if os.path.isdir(wdir) else []
    stash = os.path.join(OUT, "stash"); os.makedirs(stash, exist_ok=True)
    moved = []
    for p in files:
        dst = os.path.join(stash, os.path.basename(p))
        try:
            shutil.move(p, dst); moved.append((p, dst))
        except Exception as e:
            log.append("move_err %s %s" % (p, e))
    data_dir = os.path.join(OUT, "data")
    prod = CheckpointProducer(REPO, data_dir, bridge_url="http://127.0.0.1:0",
                              baseline_prefixes=[WD], strategy_enabled=True, arm="S2", k=1, seed=7)

    o_obs = prod._observe_tool
    o_reg = prod._register_completed
    o_pub = prod._publish
    o_rt = prod._new_runtime

    def obs(buf, event):
        r = o_obs(buf, event)
        log.append("OBS tool=%s status=%s pre=%s kind_ret=%s tcount=%d changes=%d degr=%s" % (
            event.get("tool"), event.get("status"), event.get("pre_exec"),
            "emit" if r else None, buf.tool_events_since_cp, len(buf.changes), sorted(buf.degraded)))
        return r

    def reg(buf, call, path, tool, imap):
        r = o_reg(buf, call, path, tool, imap)
        log.append("REG tool=%s path=%s before_known=%s return=%s degr=%s" % (
            tool, path, call.before_known, r, sorted(buf.degraded)))
        return r

    def pub(**kw):
        log.append("PUBLISH call trigger=%s payload_n=%d" % (kw.get("trigger"), len(kw.get("payload") or [])))
        r = o_pub(**kw)
        log.append("PUBLISH ret=%s" % (bool(r)))
        return r

    def rt():
        r = o_rt()
        log.append("RUNTIME=%s" % (type(r).__name__ if r is not None else None))
        return r

    prod._observe_tool = obs; prod._register_completed = reg; prod._publish = pub; prod._new_runtime = rt

    try:
        # 1) feed tool.call frames first (files absent -> before = None create)
        for typ, raw in frames:
            if typ == "tool.call":
                prod.feed(raw)
        # 2) restore after files
        for src, dst in moved:
            shutil.move(dst, src)
        # 3) feed the rest (tool.result / message / status / terminal)
        for typ, raw in frames:
            if typ != "tool.call":
                prod.feed(raw)
    except Exception:
        log.append("EXC\n" + traceback.format_exc())
    snap = prod.snapshot()
    summary = {"frames": len(frames), "arm": snap.get("arm"),
               "published": len(snap.get("published") or []),
               "dropped": snap.get("dropped"),
               "history": snap.get("history"),
               "pub_arm": [p.get("arm_id") for p in (snap.get("published") or [])],
               "pub_rule": [p.get("decision_rule") for p in (snap.get("published") or [])],
               "pub_prop": [p.get("propensity") for p in (snap.get("published") or [])]}
    with open(os.path.join(OUT, "diag_log.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(log))
    with open(os.path.join(OUT, "diag_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False)[:1200])
    print("---- last log lines ----")
    print("\n".join(log[-12:]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
