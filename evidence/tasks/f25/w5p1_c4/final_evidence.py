# -*- coding: utf-8 -*-
"""W5-P1 C4 live: final evidence snapshot (hashes, ledgers, GN-004, bound check)."""
import hashlib
import json
import os
import pathlib
import re
import sqlite3

OUT = pathlib.Path(r"D:\eureka_agent\test_reports\f25\w5p1_c4")
ROOT = pathlib.Path(r"D:\eureka_agent")
TASK_DIR = ROOT / ".eureka" / "specs" / "w5p1-c4-live"
ANCHORS = ("spec.md", "topology.md", "tasks.md", "checklist.md", "note.md")
KDB = pathlib.Path.home() / ".local" / "share" / "opencode" / "opencode-dev.db"
SUBMIT = ROOT / "modules" / "模块3_控制面闸门" / "data" / "submission_events.jsonl"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    rec = {"task_dir": str(TASK_DIR), "anchors": {}, "submissions": {}, "gn004": []}
    for n in ANCHORS:
        p = TASK_DIR / n
        rec["anchors"][n] = {"exists": p.is_file(), "bytes": p.stat().st_size if p.is_file() else 0,
                             "sha256": sha(p) if p.is_file() else None}
    for line in SUBMIT.read_text(encoding="utf-8", errors="replace").splitlines():
        if "f25-plan-landed" not in line:
            continue
        try:
            ev = json.loads(line)
        except Exception:
            continue
        sid = ev.get("submission_id")
        rec["submissions"].setdefault(sid, {"events": [], "target": None, "trigger": None, "fingerprint": None})
        rec["submissions"][sid]["events"].append(ev.get("event_type"))
        pl = (ev.get("payload") or {}).get("payload") or {}
        if pl:
            rec["submissions"][sid]["target"] = pl.get("target")
            w = pl.get("what") or ""
            m = re.search(r"触发类型=([A-Z\-]+)", w)
            rec["submissions"][sid]["trigger"] = m.group(1) if m else None
            m2 = re.search(r"内容指纹=(sha256:[0-9a-f]+)", w)
            rec["submissions"][sid]["fingerprint"] = m2.group(1) if m2 else None
    # GN-004 sessions in our window
    c = sqlite3.connect(str(KDB))
    try:
        for gid, title, created, parent in c.execute(
            "SELECT id,title,time_created,parent_id FROM session WHERE agent='GN-004' AND time_created>=? ORDER BY time_created",
            (1794087600000,),
        ).fetchall():
            msgs = c.execute("SELECT data FROM message WHERE session_id=? ORDER BY time_created", (gid,)).fetchall()
            finish = None
            blob = ""
            for (d,) in msgs:
                try:
                    inf = json.loads(d)
                except Exception:
                    continue
                if inf.get("role") == "assistant":
                    finish = inf.get("finish") or finish
            # re-read text parts
            for (mid,) in c.execute("SELECT id FROM message WHERE session_id=? ORDER BY time_created", (gid,)).fetchall():
                for (pd,) in c.execute("SELECT data FROM part WHERE message_id=? ORDER BY time_created", (mid,)).fetchall():
                    try:
                        p = json.loads(pd)
                    except Exception:
                        continue
                    if p.get("type") == "text":
                        blob += p.get("text", "")
            m = re.search(r"结论等级[\s\S]{0,500}?(HARD_BLOCK|SOFT_BLOCK|警示放行|通过|PASS)", blob)
            rec["gn004"].append({"id": gid, "title": title, "created": created, "parent_id": parent,
                                 "finish": finish, "conclusion": m.group(1) if m else None,
                                 "text_bytes": len(blob)})
    finally:
        c.close()
    (OUT / "final_evidence.json").write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"anchors": {k: (v["exists"], v["bytes"]) for k, v in rec["anchors"].items()},
                      "submissions": {k: v["events"] for k, v in rec["submissions"].items()},
                      "gn004": rec["gn004"]}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
