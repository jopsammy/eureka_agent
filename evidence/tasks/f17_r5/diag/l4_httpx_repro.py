# -*- coding: utf-8 -*-
"""E-R5-1 L4：桥上游 1:1 复现（httpx）与分流对照（URL/编码头）。

只读：对核 4096 /event 做短订阅（15s 每例），不做任何写入。
"""
import asyncio
import sys
import time
from pathlib import Path

import httpx

HERE = Path(r"d:\eureka_agent\test_reports\f17_r5\diag")
SSE_TIMEOUT = httpx.Timeout(connect=30, read=None, write=30, pool=30)
KERNEL_SSE_LIMITS = httpx.Limits(max_connections=32, max_keepalive_connections=0, keepalive_expiry=5.0)


async def probe(label, base_url, headers=None, dur=15):
    client = httpx.AsyncClient(base_url=base_url, timeout=SSE_TIMEOUT, trust_env=False,
                               limits=KERNEL_SSE_LIMITS, headers=headers)
    t0 = time.time()
    lines = []
    info = {"label": label, "base": base_url, "headers": headers}
    try:
        req = client.build_request("GET", "/event")
        resp = await client.send(req, stream=True)
        info["status"] = resp.status_code
        info["http_version"] = resp.http_version
        info["content_type"] = resp.headers.get("content-type")
        info["content_encoding"] = resp.headers.get("content-encoding")
        info["transfer_encoding"] = resp.headers.get("transfer-encoding")
        info["connection"] = resp.headers.get("connection")
        first = None
        async for line in resp.aiter_lines():
            if first is None:
                first = time.time() - t0
            lines.append((round(time.time() - t0, 1), line[:120]))
            if time.time() - t0 > dur or len(lines) > 200:
                break
        info["first_line_s"] = first
        await resp.aclose()
    except Exception as e:
        info["err"] = f"{type(e).__name__}: {e}"
    await client.aclose()
    info["n_lines"] = len(lines)
    print(f"--- {label}: status={info.get('status')} http={info.get('http_version')} "
          f"ctype={info.get('content_type')} cenc={info.get('content_encoding')} "
          f"tenc={info.get('transfer_encoding')} first_s={info.get('first_line_s')} "
          f"lines={len(lines)} err={info.get('err')}", flush=True)
    for t, l in lines[:6]:
        print(f"    t={t}s {l}", flush=True)
    return info


async def main():
    out = []
    out.append(await probe("1_httpx_localhost_default", "http://localhost:4096"))
    out.append(await probe("2_httpx_127_default", "http://127.0.0.1:4096"))
    out.append(await probe("3_httpx_127_identity", "http://127.0.0.1:4096", headers={"Accept-Encoding": "identity"}))
    out.append(await probe("4_httpx_localhost_identity", "http://localhost:4096", headers={"Accept-Encoding": "identity"}))
    (HERE / "l4_httpx_repro.txt").write_text(
        "\n".join(str(o) for o in out), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
