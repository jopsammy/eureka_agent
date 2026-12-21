# -*- coding: utf-8 -*-
"""Read the kernel sqlite (truth source) for a session's parts."""
import json
import os
import sqlite3
import sys

DB = os.path.expanduser("~/.local/share/opencode/opencode-dev.db")


def main():
    sid = sys.argv[1] if len(sys.argv) > 1 else None
    c = sqlite3.connect(DB)
    if sid:
        rows = list(c.execute(
            "SELECT id, data FROM part WHERE session_id=? ORDER BY time_created", (sid,)))
    else:
        rows = list(c.execute("SELECT id, data FROM part ORDER BY time_created DESC LIMIT 20"))
    print("parts", len(rows))
    for pid, data in rows:
        d = json.loads(data)
        typ = d.get("type")
        if typ == "tool":
            st = d.get("state") or {}
            inp = st.get("input") or {}
            cmd = inp.get("command") or inp.get("pattern") or inp.get("filePath") or inp.get("url") or ""
            print("TOOL", d.get("tool"), st.get("status"), repr(str(cmd)[:400]))
        elif typ == "text":
            t = d.get("text", "")
            if t.strip():
                print("TEXT", repr(t[:600]))
        elif typ == "reasoning":
            pass
        else:
            print("PART", typ)


if __name__ == "__main__":
    main()
