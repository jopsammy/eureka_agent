# -*- coding: utf-8 -*-
import io
import json
import re
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
d = json.load(open(r"d:\eureka_agent\test_reports\f13_t9ob28_recon.json", encoding="utf-8"))
for s in d["samples"]:
    ph = s["phase"]
    data = s["data"]
    if ph.endswith("log_new"):
        print(f"== {ph} ==")
        for w in data.get("watcher_lines", []):
            print("  root =", re.findall(r"root: '([^']+)'", w))
    elif ph.endswith("_settle"):
        print(f"== {ph} ==")
        print("  domDeepFinal =", json.dumps(data.get("domDeepFinal")))
        fl = data.get("fiberLast") or {}
        at = fl.get("antdTree") or {}
        it = fl.get("ideTree") or {}
        print("  ideTree.nonce =", it.get("revealNonce"), " selectedFile =", (it.get("selectedFile") or "")[-40:])
        print("  antdTree =", json.dumps({k: at.get(k) for k in ("topLevelN", "expandedN", "expandedHasDeepChain", "selectedKeys", "deepKeysInTreeData")}))
        tl = data.get("traceDomDeepTimeline") or []
        print("  timeline first3 =", json.dumps(tl[:3]))
        print("  timeline last2 =", json.dumps(tl[-2:]))
