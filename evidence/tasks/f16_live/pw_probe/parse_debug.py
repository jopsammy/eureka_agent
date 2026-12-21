# -*- coding: utf-8 -*-
"""解析 pw:protocol 调试日志：列出全部 SEND 命令与哪些未获响应（按 id 配对）。"""
import re
import sys

p = sys.argv[1]
sends = []
resp_ids = set()
recv_no_id = 0
for line in open(p, encoding="utf-16"):
    if "pw:protocol" not in line:
        continue
    if "SEND" in line:
        mid = re.search(r'"id":(\d+)', line)
        meth = re.search(r'"method":"([^"]+)"', line)
        sid = re.search(r'"sessionId":"([^"]+)"', line)
        sends.append((mid.group(1) if mid else "?",
                      meth.group(1) if meth else "?",
                      (sid.group(1) if sid else "-")[:14]))
    else:
        mid = re.search(r'"id":(\d+)', line)
        if mid:
            resp_ids.add(mid.group(1))
        else:
            recv_no_id += 1
print(f"file: {p}")
print(f"sends={len(sends)}  responses(with id)={len(resp_ids)}  events(no id)={recv_no_id}")
print()
for mid, meth, sid in sends:
    st = "OK" if mid in resp_ids else "NO-RESPONSE"
    print(f"  id={mid:>4} [{st:11}] {meth:42} sid={sid}")
