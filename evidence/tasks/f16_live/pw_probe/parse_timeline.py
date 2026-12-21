# -*- coding: utf-8 -*-
"""协议日志时间线：过滤 Network 噪声，打印关键事件序列（attachedToTarget / 命令 / 非 Network 事件）。"""
import json
import re
import sys

p = sys.argv[1]
tail = int(sys.argv[2]) if len(sys.argv) > 2 else 120
rows = []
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
    ts = line[:24]
    try:
        d = json.loads(line[j:].strip())
    except Exception:
        rows.append((ts, kind, "?", "UNPARSED", line[j:j+100].strip()))
        continue
    if kind == "SEND":
        rows.append((ts, "SEND", d.get("id"), d.get("method"), str(d.get("sessionId") or "-")[:8]))
    else:
        if "id" in d:
            continue  # 命令响应
        m = d.get("method")
        sid = str(d.get("sessionId") or "-")[:8]
        if m in ("Network.responseReceived", "Network.dataReceived", "Network.loadingFinished",
                 "Network.requestWillBeSent", "Network.loadingFailed"):
            continue
        extra = ""
        if m == "Target.attachedToTarget":
            ti = d.get("params", {}).get("targetInfo", {})
            extra = f"type={ti.get('type')} id={ti.get('targetId','')[:12]} url={str(ti.get('url',''))[:70]}"
        rows.append((ts, "RECV", "-", m, f"sid={sid} {extra}"))
print(f"timeline rows (Network-filtered): {len(rows)}")
for r in rows[-tail:]:
    ts, kind, mid, meth, extra = r
    print(f"{ts[11:23]} {kind} id={str(mid):>4} {meth:44} {extra[:140]}")
