# -*- coding: utf-8 -*-
"""Q3 探源脚本：检查治理台账 / 锚点状态 / 文档时间戳分布，为候选抽取定口径。"""
import json, io, os, glob, collections

ROOT = r"D:\eureka_agent"

def probe_gov():
    p = os.path.join(ROOT, r"modules\模块3_控制面闸门\data\submission_events.jsonl")
    if not os.path.exists(p):
        print("gov ledger MISSING"); return
    types = collections.Counter(); subs = set(); samples = []; n = 0
    with io.open(p, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line: continue
            n += 1
            try: o = json.loads(line)
            except Exception: continue
            et = o.get("event_type") or o.get("type") or o.get("event") or "?"
            types[et] += 1
            sid = o.get("submission_id")
            if sid: subs.add(sid)
            if len(samples) < 2: samples.append(o)
    print("== GOV LEDGER ==")
    print("lines", n, "distinct submission_id", len(subs))
    print("event types:", dict(types))
    for s in samples:
        print("keys:", list(s.keys()))
        print(json.dumps(s, ensure_ascii=False)[:600])
        print()

def probe_anchor_state():
    base = os.path.join(ROOT, r".eureka\.anchors\state")
    fs = [x for x in glob.glob(base + r"\**\*", recursive=True) if os.path.isfile(x)]
    print("== .eureka/.anchors/state files:", len(fs))
    for x in fs[:12]: print("  ", os.path.relpath(x, base))
    # sample one json
    for x in fs:
        if x.endswith(".json"):
            print("--- sample:", os.path.relpath(x, base))
            try:
                print(io.open(x, encoding="utf-8").read()[:500])
            except Exception as e:
                print("err", e)
            break

def probe_anchors_json():
    base = os.path.join(ROOT, ".anchors")
    fs = [x for x in glob.glob(base + r"\*.json")]
    print("== .anchors/*.json count:", len(fs))
    for x in fs[:1]:
        print("--- sample:", os.path.basename(x))
        try: print(io.open(x, encoding="utf-8").read()[:500])
        except Exception as e: print("err", e)

def probe_doc_dates():
    base = os.path.join(ROOT, r".trae\documents")
    top = [x for x in glob.glob(base + r"\*.md")]
    rec = [x for x in glob.glob(base + r"\**\*.md", recursive=True)]
    print("== .trae/documents md top:", len(top), "recurse:", len(rec))
    # year-month histogram from filename prefix YYYYMMDD
    ym = collections.Counter()
    bad = 0
    for x in rec:
        name = os.path.basename(x)
        if len(name) >= 6 and name[:6].isdigit():
            ym[name[:6]] += 1
        else:
            bad += 1
    print("yearmonth hist:", dict(sorted(ym.items())))
    print("non-dated md files:", bad)

if __name__ == "__main__":
    probe_gov()
    probe_anchor_state()
    probe_anchors_json()
    probe_doc_dates()
