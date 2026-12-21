#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""delta_sink 决定性确认：用较长回答触发 delta 生命周期阈值（start_ms=180 / start_chars=48）。
若 delta_sink 关闭 -> 仍只有单条 part.text；若开启 -> 应出现 part.text.started/part.text.delta。
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure as m  # noqa: E402

LONG_PROMPT = "请用大约120个字说明天空为什么是蓝色的，并给出简短结论。"


def run_one(base, prefix, name):
    created = m.http_json("POST", base + prefix + "/session",
                          json={"agent": "eureka",
                                "model": {"provider": m.PROVIDER, "model_id": m.MODEL},
                                "title": "perf_delta_probe_" + name})
    sid = m._extract_sid(created)
    rec = {"target": name, "base": base, "session_id": sid}
    t_send = m.epoch_ms()
    body = {"text": LONG_PROMPT} if prefix == "" else {"prompt": {"text": LONG_PROMPT}}
    pr = __import__("requests").post(base + prefix + "/session/%s/prompt" % sid, json=body,
                                     timeout=(8, 30))
    rec["prompt_status"] = pr.status_code
    t_term, st = m.wait_terminal(sid, time.monotonic() + 60)
    rec["state_last"] = st
    rec["client_terminal_ms"] = round(t_term - t_send, 1) if t_term else None
    frames = m.read_events_replay(base, sid, window_s=2.5)
    clean = [f for f in frames if "_stream_error" not in f]
    rec["sse_error"] = next((f["_stream_error"] for f in frames if "_stream_error" in f), None)
    rec["frame_types"] = [f.get("type") for f in clean]
    rec["classify"] = m.classify_stream(rec["frame_types"])
    text_frames = [f for f in clean if f.get("type") in m.TEXT_TYPES]
    rec["n_text_frames"] = len(text_frames)
    rec["text_len_max"] = max([f.get("text_len") or 0 for f in text_frames], default=0)
    rec["frames"] = [{"type": f.get("type"), "seq": f.get("seq"),
                      "appended_at_ms": f.get("appended_at_ms"),
                      "text_len": f.get("text_len")} for f in clean]
    asst = [f for f in clean if f.get("type") == "message.assistant" and f.get("model")]
    if asst:
        rec["model"] = asst[-1]["model"]
    return rec


def main():
    out = {"prompt": LONG_PROMPT, "detector_selftest": m.detector_selftest(), "runs": []}
    out["runs"].append(run_one(m.KERNEL, "", "kernel"))
    out["runs"].append(run_one(m.BRIDGE, "/api", "bridge"))
    path = os.path.join(m.OUT_BASE, "run-baseline_20261201", "delta_probe.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("WROTE", path)
    for r in out["runs"]:
        print(json.dumps({k: r.get(k) for k in ("target", "session_id", "prompt_status",
              "state_last", "client_terminal_ms", "frame_types", "classify",
              "n_text_frames", "text_len_max", "sse_error")}, ensure_ascii=False))
        print("  model:", json.dumps(r.get("model"), ensure_ascii=False))


if __name__ == "__main__":
    main()
