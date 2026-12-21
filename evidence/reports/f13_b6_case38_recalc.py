# -*- coding: utf-8 -*-
"""案38 复算（r1 证据重判）：核侧会话 user 消息 ref 块正则（浮点 mtime 修正）+
md5 与磁盘等值复算 → evidence/B6/case38_ref_pull/recalc.json。"""
import hashlib
import json
import re
import sys

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b3_lib import messages  # noqa: E402
from test_reports.f13_b6_lib import save, uri_path  # noqa: E402

TARGET = r"d:\eureka_agent\STARTUP.md"
REF_RE = re.compile(r"\[ref:file\]\s+(\S+)\s+\(mtime=([\d.]+),\s*size=(\d+),\s*md5=([0-9a-f]{32})\)")


def md5_file(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    disk = md5_file(TARGET)
    rec = {"target": uri_path(TARGET), "disk_md5": disk, "runs": {}}
    for run, sid in [("r1", "ses_f3347e160ffe8lyWqw2bAAZaK6")]:
        user_texts = []
        for m in messages(sid):
            if m["info"].get("role") != "user":
                continue
            for p in m.get("parts", []):
                if p.get("type") == "text":
                    user_texts.append(p.get("text") or "")
        blob = "\n".join(user_texts)
        hits = REF_RE.findall(blob)
        rec["runs"][run] = {
            "sid": sid,
            "ref_blocks": [h[0] for h in hits],
            "md5_in_message": [h[3] for h in hits],
            "md5_eq_disk": any(h[3] == disk for h in hits),
            "path_eq": any(h[0].replace("\\", "/") == uri_path(TARGET) for h in hits),
        }
    rec["verdict"] = "通过（复算修正：r1 假红=正则浮点 mtime 失配；消息含完整 ref 块且 md5 等值磁盘）" \
        if all(r["md5_eq_disk"] and r["path_eq"] for r in rec["runs"].values()) else "复算仍红"
    path = save("case38_ref_pull/recalc.json", rec)
    print(json.dumps(rec, ensure_ascii=False, indent=1))
    print("saved:", path)


if __name__ == "__main__":
    main()
