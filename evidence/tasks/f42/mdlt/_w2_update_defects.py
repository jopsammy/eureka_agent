# -*- coding: utf-8 -*-
"""Append the W2 stream_sync fixes to defects.json (idempotent by id)."""
import json
from pathlib import Path

P = Path(r"D:\eureka_agent\test_reports/f42/mdlt/defects.json")
EV = "test_reports/f42/mdlt/runs/w2_stream_sync_adapter_20261126_221153/stream_sync"
AREA = "modules/模块16_TUI终端面/src/bridge/event_adapter.rs"

NEW = [
    {
        "id": "ss.duplicate_seq_dedup",
        "domain": "stream_sync",
        "verdict": "FAIL",
        "status": "RESOLVED",
        "verdict_after": "PASS",
        "semantic_ids": ["SS-033", "SS-032"],
        "reason": "A replayed/duplicate incremental `delta` frame (same frame id) was appended twice — no frame-level idempotency. Cumulative frames were idempotent by nature (settle replaces), so this only bit genuine incremental deltas.",
        "root_cause": "apply_event had no notion of frame identity; append_delta ran per frame. Real V2 frames carry a stable top-level `id` (e.g. part.text.delta), and replay/dup delivery of the same id doubled the text.",
        "fix_file": AREA,
        "fix_ref": "event_adapter.rs:59-73 frame-level idempotency (frame_key from id/seq/event_id, bounded 512 recent ids); event_adapter.rs:340 frame_key()",
        "red_first": "cargo test duplicate_frame_id_is_deduplicated (F42_DEDUP_RED=1 -> panics 'RED: duplicate frame must append twice'; GREEN passes)",
        "evidence_after": EV + "/ss.duplicate_seq_dedup/screen",
    },
    {
        "id": "ss.out_of_order_stale",
        "domain": "stream_sync",
        "verdict": "FAIL",
        "status": "RESOLVED",
        "verdict_after": "PASS",
        "semantic_ids": ["SS-033", "SS-034"],
        "reason": "An out-of-order / late cumulative text snapshot shorter than the already-rendered text replaced (shrunk) the part, corrupting a part that had already grown.",
        "root_cause": "The cumulative branch always called settle_part. A late shorter cumulative frame (reordered delivery) therefore shrank the part. Incremental append after a settle could also corrupt.",
        "fix_file": AREA,
        "fix_ref": "event_adapter.rs:266-289 stale-cumulative guard using Transcript::part_text (transcript.rs:269) — only settle when new text is not shorter than existing.",
        "red_first": "cargo test stale_cumulative_does_not_shrink_part (F42_STALE_RED=1 -> 'left: ABCDEF right: AB'; GREEN passes)",
        "evidence_after": EV + "/ss.out_of_order_stale/screen",
    },
    {
        "id": "ss.interrupt_stream_stop",
        "domain": "stream_sync",
        "verdict": "FAIL",
        "status": "RESOLVED",
        "verdict_after": "PASS",
        "semantic_ids": ["SS-043", "SS-044", "SS-045"],
        "reason": "After an interrupt, later frames of the cancelled stream kept appending to the assistant message (no post-interrupt suppression).",
        "root_cause": "request_interrupt only flipped busy=false and marked interrupted; apply_event kept folding subsequent content frames for the same session into the transcript.",
        "fix_file": "modules/模块16_TUI终端面/src/app.rs + event_adapter.rs",
        "fix_ref": "app.rs:458-470 set view.stream_suppressed on interrupt; app.rs:627-631 clear on a new prompt; event_adapter.rs:113-133 drop content frames while suppressed until a new user turn.",
        "red_first": "cargo test post_interrupt_suppresses_old_stream (F42_SUPPRESS_RED=1 -> 'RED: post-interrupt stream must append'; GREEN passes)",
        "evidence_after": EV + "/ss.interrupt_esc/screen",
    },
]

data = json.loads(P.read_text(encoding="utf-8"))
ids = {d.get("id") for d in data}
for n in NEW:
    if n["id"] not in ids:
        data.append(n)
P.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
print("defects.json entries:", len(data), "added:", [n["id"] for n in NEW if n["id"] not in ids])
