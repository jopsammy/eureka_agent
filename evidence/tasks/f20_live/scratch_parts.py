# -*- coding: utf-8 -*-
"""F20 R1 临检：会话 parts 转储（只读）。"""
import json
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
core = "http://127.0.0.1:4096"


def parts(sid, label, max_text=220):
    msgs = json.loads(urllib.request.urlopen(f"{core}/session/{sid}/message", timeout=8).read())
    print(f"===== {label} ({sid[-10:]}) n={len(msgs)}")
    for m in msgs:
        info = m.get("info", {})
        role = info.get("role")
        created = info.get("time", {}).get("created")
        completed = info.get("time", {}).get("completed")
        print(f"-- msg {role} created={created} completed={completed}")
        for p in m.get("parts", []):
            t = p.get("type")
            if t == "text":
                txt = (p.get("text") or "")[:max_text].replace("\n", " | ")
                print("   text:", txt)
            elif t == "tool":
                st = p.get("state", {})
                inp = json.dumps(st.get("input", {}), ensure_ascii=False)[:200]
                print(f"   tool {p.get('tool')} status={st.get('status')} input={inp}")
                out = st.get("output") or st.get("error") or ""
                print("   out:", str(out)[:180].replace("\n", " | "))
            elif t == "step-start" or t == "step-finish":
                print(f"   {t}")
            else:
                print(f"   part type={t} keys={list(p.keys())[:6]}")


if __name__ == "__main__":
    for sid, label in [
        ("ses_ef587f67dffe1CXxyUjHQdF2u4", "MAIN"),
        ("ses_ef587a59affeukINcIwqz505wJ", "KID-A"),
        ("ses_ef5878472ffeUGqEp54MUqQJhE", "FI3"),
    ]:
        parts(sid, label)
