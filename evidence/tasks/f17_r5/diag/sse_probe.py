# -*- coding: utf-8 -*-
"""F17 R5 器械修复（E-R5-1）：桥/核 SSE 端点**增量读标准探针**。

背景（2026-10-06 器械假红案例）：
  桥 /api/event 响应 = HTTP/1.0 + 无 Content-Length + 无 chunked（body-until-EOF）。
  `requests.iter_content` 对该形态 `read(amt)` 阻塞到缓冲满/EOF ⇒ 小帧永不浮现
  ⇒ 观测为「零帧」（器械假红）。**凡观测无长度/无 chunked 流式端点必须用增量读器。**

本探针 = httpx `iter_bytes`（增量）+ 器械自检（首帧计数 + 阳/阴性判定）。

用法：
  python sse_probe.py --url http://127.0.0.1:8770/api/event --seconds 15
  python sse_probe.py --url http://127.0.0.1:4096/event --seconds 15
退出码：0 = 观测链成立（≥1 帧）；2 = 观测窗口内零帧（按 §4.13 器械自检：先判
「观测动作是否发生」，零帧时不得直接报产品红——须附注窗口内是否有预期帧源）。
"""
import argparse
import json
import sys
import time

import httpx


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--seconds", type=float, default=15.0)
    args = ap.parse_args()

    frames = []
    t0 = time.time()
    err = None
    status = None
    raw_head = None
    try:
        with httpx.stream("GET", args.url,
                          timeout=httpx.Timeout(connect=8, read=args.seconds + 8, write=8, pool=8)) as r:
            status = r.status_code
            http = r.http_version
            buf = b""
            for chunk in r.iter_bytes():
                if time.time() - t0 > args.seconds:
                    break
                if raw_head is None and chunk:
                    raw_head = chunk[:200].decode("utf-8", "replace")
                buf += chunk
                while b"\n\n" in buf:
                    raw, buf = buf.split(b"\n\n", 1)
                    text = raw.decode("utf-8", "replace")
                    data = "".join(l[5:].strip() for l in text.splitlines() if l.startswith("data:"))
                    if not data:
                        continue
                    try:
                        obj = json.loads(data)
                        props = obj.get("properties") or {}
                        frames.append({
                            "t": round(time.time() - t0, 2),
                            "type": obj.get("type"),
                            "sid": props.get("sessionID") or (obj.get("data") or {}).get("sessionID"),
                        })
                    except Exception:
                        frames.append({"t": round(time.time() - t0, 2), "type": "unparsed"})
    except Exception as e:
        err = f"{type(e).__name__}: {e}"

    types = {}
    for f in frames:
        types[f["type"]] = types.get(f["type"], 0) + 1

    print(f"url={args.url}")
    print(f"status={status} err={err}")
    print(f"raw_head={raw_head!r}")
    print(f"frames={len(frames)} types={types}")
    for f in frames[:12]:
        print(f"   {f}")

    # 器械自检：观测动作发生性（首帧证据）
    if frames:
        print("[自检] 观测链成立：≥1 帧到达（增量读器生效）")
        return 0
    print("[自检] 观测窗口内零帧——不得直接报产品红；须核对窗口内是否存在预期帧源"
          "（跑 sse_probe 阳性对照：核直连 /event 应见 server.connected+心跳）")
    return 2


if __name__ == "__main__":
    sys.exit(main())
