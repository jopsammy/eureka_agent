# -*- coding: utf-8 -*-
"""T9-N6c：new_export2 的帧预算 + 隐私 + turnTrace 真值核验（不改既有 analysis 脚本）。

产出：evidence/T9N/e29/beta/t9n6c_frame_privacy.json
"""
import glob
import io
import json
import os
import re
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

EVID = r"d:\eureka_agent\evidence\T9N\e29\beta"
FRAME_BUDGET = 49152  # cadence.ts FRAME_PAYLOAD_MAX_BYTES
CONTENT_CANARY = "复跑自检"  # 本次注入提示词正文（应因 #9 内容层排除而不出现在包内）


def analyze(d):
    files = {os.path.basename(f): os.path.getsize(f) for f in glob.glob(os.path.join(d, "*"))}
    path_re = re.compile(r"[A-Za-z]:[\\/][^\s\"'|]+")
    privacy, secrets, content_leak = {}, {}, {}
    for name in files:
        txt = io.open(os.path.join(d, name), encoding="utf-8", errors="replace").read()
        privacy[name] = {"path_leak_count": len(path_re.findall(txt)), "samples": sorted(set(path_re.findall(txt)))[:6]}
        secrets[name] = {"PROMPT_SECRET": "PROMPT_SECRET" in txt}
        content_leak[name] = {"prompt_text_present": CONTENT_CANARY in txt}
    snap = json.load(io.open(os.path.join(d, "snapshot.json"), encoding="utf-8"))
    return {
        "package": d,
        "files_bytes": files,
        "frame_budget_bytes": FRAME_BUDGET,
        "snapshot_json_bytes": files.get("snapshot.json"),
        "snapshot_under_budget": (files.get("snapshot.json") or 0) <= FRAME_BUDGET,
        "largest_file": max(files.items(), key=lambda kv: kv[1]),
        "privacy_path_leaks": privacy,
        "prompt_secret_absent_all": all(not v["PROMPT_SECRET"] for v in secrets.values()),
        "prompt_secret_detail": secrets,
        "content_canary_absent_all": all(not v["prompt_text_present"] for v in content_leak.values()),
        "content_canary_detail": content_leak,
        "turnTrace": (snap.get("turnTrace") or {}),
    }


if __name__ == "__main__":
    d = sorted(glob.glob(os.path.join(EVID, "new_export2", "blackbox_*")))[-1]
    out = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "frame_privacy": analyze(d)}
    with open(os.path.join(EVID, "t9n6c_frame_privacy.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    fp = out["frame_privacy"]
    print(json.dumps({
        "package": fp["package"], "snapshot_bytes": fp["snapshot_json_bytes"],
        "under_budget": fp["snapshot_under_budget"], "largest": fp["largest_file"],
        "prompt_secret_absent": fp["prompt_secret_absent_all"],
        "content_canary_absent": fp["content_canary_absent_all"],
        "path_leaks_total": sum(v["path_leak_count"] for v in fp["privacy_path_leaks"].values()),
        "turnTrace_turns": len(fp["turnTrace"].get("turns") or []),
        "turnTrace_last": (fp["turnTrace"].get("turns") or [None])[-1],
    }, ensure_ascii=False, indent=1))
