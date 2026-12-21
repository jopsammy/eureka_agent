# -*- coding: utf-8 -*-
"""协议日志配对分析 v2：处理截断行；find SEND without response（区分会话）。"""
import re
import sys
from collections import OrderedDict

p = sys.argv[1]
sends = OrderedDict()   # id -> (method, sessionId, line_time)
resp = set()            # id with response
for line in open(p, encoding="utf-16"):
    if "pw:protocol" not in line:
        continue
    i = line.find("SEND")
    kind = "SEND"
    if i < 0:
        i = line.find("RECV")
        kind = "RECV"
    if i < 0:
        continue
    j = line.find("{", i)
    if j < 0:
        continue
    body = line[j:].strip()
    ts = line[11:23]
    if kind == "SEND":
        m_id = re.match(r'\{"id":(\d+)', body)
        m_meth = re.search(r'"method":"([^"]+)"', body)
        m_sid = re.search(r'"sessionId":"([^"]+)"', body)
        if m_id:
            sends[m_id.group(1)] = (m_meth.group(1) if m_meth else "?",
                                    (m_sid.group(1) if m_sid else "-")[:14], ts)
    else:
        if re.match(r'\{"id":\d+', body):
            m_id = re.match(r'\{"id":(\d+)', body)
            resp.add(m_id.group(1))

print(f"SENDs={len(sends)}  with-response={len(resp)}")
print("\nNO-RESPONSE commands:")
for i, (meth, sid, ts) in sends.items():
    if i not in resp:
        print(f"  id={i:>4}  {ts}  {meth:44} sid={sid}")
print("\nALL SEND (order):")
for i, (meth, sid, ts) in sends.items():
    print(f"  id={i:>4}  {'OK ' if i in resp else 'MISS'}  {ts}  {meth:44} sid={sid}")
