"""Read-only: dump tool.result events for a prokaryon session from the truth DB."""

from __future__ import annotations

import json
import sqlite3
import sys

DB = r"modules/模块i_EurekaProkaryon/data/truth_eureka.db"


def main() -> int:
    sid = sys.argv[1] if len(sys.argv) > 1 else ""
    con = sqlite3.connect(DB, timeout=5)
    try:
        rows = list(con.execute(
            "SELECT seq, type, data FROM event WHERE aggregate_id=? ORDER BY seq", (sid,)))
    finally:
        con.close()
    out = []
    for seq, typ, data in rows:
        try:
            parsed = json.loads(data)
        except Exception:
            parsed = {"_raw": data[:200]}
        if typ in ("tool.call", "tool.result", "session.terminal", "part.text"):
            if typ == "tool.result":
                parsed = {"name": parsed.get("name"), "ok": parsed.get("ok"),
                          "error_code": parsed.get("error_code"),
                          "content_keys": sorted((parsed.get("content") or {}).keys()),
                          "content_preview": str((parsed.get("content") or {}).get("text", ""))[:80]}
            out.append({"seq": seq, "type": typ, "data": parsed})
    print(json.dumps({"session_id": sid, "events": out}, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
