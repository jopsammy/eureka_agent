# -*- coding: utf-8 -*-
"""Read-only poll: GN-004 sessions created after 21:40 with finish + conclusion level."""
import json, os, re, sqlite3, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
DB = os.path.expanduser("~/.local/share/opencode/opencode-dev.db")
c = sqlite3.connect(DB)


def parts(mid):
    out = []
    for (pd,) in c.execute("SELECT data FROM part WHERE message_id=? ORDER BY time_created", (mid,)).fetchall():
        try:
            out.append(json.loads(pd))
        except Exception:
            pass
    return out


def txt(ps):
    return "".join(p.get("text", "") for p in ps if isinstance(p, dict) and p.get("type") == "text")


for gid, title, created, parent in c.execute("SELECT id,title,time_created,parent_id FROM session WHERE agent='GN-004' ORDER BY time_created DESC LIMIT 12").fetchall():
    if created < 1794087600000:
        continue
    finish = None
    blob = ""
    for mid, data in c.execute("SELECT id,data FROM message WHERE session_id=? ORDER BY time_created", (gid,)).fetchall():
        try:
            inf = json.loads(data)
        except Exception:
            continue
        if inf.get("role") == "assistant":
            finish = inf.get("finish") or finish
            blob += txt(parts(mid)) + "\n"
    lv = re.findall(r"结论(?:等级)?\s*[:：]\s*\**\s*(HARD_BLOCK|SOFT_BLOCK|PASS|通过|警示放行|阻断)", blob)
    print(json.dumps({"id": gid, "created": created, "finish": finish, "level": lv[-1] if lv else None,
                      "blob_len": len(blob)}, ensure_ascii=False))
c.close()
