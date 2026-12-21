# -*- coding: utf-8 -*-
"""案38 r1 归因：核侧 user 消息全文 + UI 侧 chips 发送时序检查。"""
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b3_lib import messages  # noqa: E402

SID = "ses_f3347e160ffe8lyWqw2bAAZaK6"


def main():
    out = []
    for m in messages(SID):
        role = m["info"].get("role")
        for p in m.get("parts", []):
            t = p.get("type")
            if t == "text":
                out.append({"role": role, "type": t, "text": (p.get("text") or "")[:500]})
            elif t == "tool":
                out.append({"role": role, "type": "tool", "tool": p.get("tool"),
                            "state_excerpt": json.dumps(p.get("state"), ensure_ascii=False)[:200]})
    print(json.dumps(out[-8:], ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
