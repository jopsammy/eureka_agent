#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json, os

P = os.path.join(r"D:\eureka_agent", "test_reports", "thinking-chain-anomaly", "live_probe.json")
d = json.load(open(P, "r", encoding="utf-8"))

def analyze(rec, label):
    types = rec.get("db_frame_types") or rec.get("frame_types") or []
    sse = rec.get("frame_types") or []
    # first text start index
    ft = None
    for i, t in enumerate(types):
        if t == "part.text.started":
            ft = i
            break
    # fallback for non-delta 'part.text'
    if ft is None:
        for i, t in enumerate(types):
            if t == "part.text":
                ft = i
                break
    reason_idx = [i for i, t in enumerate(types) if isinstance(t, str) and t.startswith("part.reasoning")]
    has_reason = len(reason_idx) > 0
    reason_after_text = 0
    if ft is not None:
        reason_after_text = sum(1 for i in reason_idx if i > ft)
    ended_idx = next((i for i, t in enumerate(types) if t == "part.reasoning.ended"), None)
    ended_before_text = (ended_idx is not None and ft is not None and ended_idx < ft)
    # not lost: any positive reasoning length signal
    lens = [x for x in (rec.get("reason_lens") or []) if isinstance(x, int)]
    rlen_sse = max(lens) if lens else None
    rlen_db = rec.get("db_reason_total_len")
    rlen_asst = rec.get("assistant_reasoning_len")
    rlen_db_asst = rec.get("db_assistant_reasoning_len")
    reason_not_lost = any(isinstance(x, int) and x > 0 for x in (rlen_sse, rlen_db, rlen_asst, rlen_db_asst))
    r = {
        "label": label,
        "session_id": rec.get("session_id"),
        "n_frames": len(types),
        "types_db": types,
        "types_sse_same_order": types == sse,
        "first_text_index": ft,
        "reasoning_indices": reason_idx,
        "reason_after_text": reason_after_text,
        "reason_ended_index": ended_idx,
        "reason_ended_before_text": ended_before_text,
        "reason_lens_sse": lens,
        "reason_len_db": rlen_db,
        "assistant_reasoning_len": rlen_asst,
        "reason_not_lost": reason_not_lost,
        "has_reasoning": has_reason,
    }
    r["PASS_round"] = bool(has_reason and ft is not None and reason_after_text == 0
                           and ended_before_text and reason_not_lost)
    return r

out = {"rows_long": [analyze(rec, f"long{i+1}") for i, rec in enumerate(d.get("rows_long") or [])],
       "rows_short": [analyze(rec, f"short{i+1}") for i, rec in enumerate(d.get("rows_short") or [])]}
json.dump(out, open(os.path.join(os.path.dirname(P), "live_probe_analysis.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)

for r in out["rows_long"] + out["rows_short"]:
    print("=" * 70)
    print(f"[{r['label']}] sid={r['session_id']} frames={r['n_frames']} has_reason={r['has_reasoning']}")
    print(f"  first_text_idx={r['first_text_index']} reason_idx={r['reasoning_indices']} ended_idx={r['reason_ended_index']}")
    print(f"  reason_after_text={r['reason_after_text']} ended_before_text={r['reason_ended_before_text']} not_lost={r['reason_not_lost']} (lens sse={r['reason_lens_sse']} db={r['reason_len_db']} asst={r['assistant_reasoning_len']})")
    print(f"  sse_order_equals_db={r['types_sse_same_order']}  PASS_round={r['PASS_round']}")
    print("  order:", " -> ".join(t.replace("part.","") for t in r["types_db"]))

longs = [r for r in out["rows_long"] if r["has_reasoning"]]
n_pass = sum(1 for r in longs if r["PASS_round"])
print("=" * 70)
print(f"OVERALL (long rounds with reasoning): {n_pass}/{len(longs)} PASS; need 2/2 -> {'PASS' if (len(longs)>=2 and n_pass==len(longs)) else 'FAIL'}")
