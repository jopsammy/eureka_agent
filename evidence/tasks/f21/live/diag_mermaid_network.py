# -*- coding: utf-8 -*-
"""Network 域捕获：重挂载预览，抓 mermaid 相关请求（含 pending）+ deps 清单。"""
import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from b1_lib import click_selector_or_none, dump  # noqa: E402
from pw_e2lib import wait_for  # noqa: E402
from pw_lib import ev, pw_connect  # noqa: E402


async def main():
    async with pw_connect() as w:
        page = w.page
        cdp = await page.context.new_cdp_session(page)
        await cdp.send("Network.enable")
        reqs = {}
        cdp.on("Network.requestWillBeSent", lambda p: reqs.setdefault(
            p["requestId"], {"url": p["request"]["url"][:160], "t": p.get("timestamp")}) and
            reqs[p["requestId"]].update({"type": p.get("type", "")}))
        for ev_name in ("Network.responseReceived", "Network.loadingFailed"):
            def on_resp(p, _n=ev_name):
                r = reqs.get(p["requestId"])
                if r:
                    r[_n] = (p.get("response", {}).get("status") if _n == "Network.responseReceived"
                             else p.get("errorText", "")[:80])
            cdp.on(ev_name, on_resp)

        # 重挂载预览触发 MermaidPreview 重试
        await click_selector_or_none(page, '[data-testid="ide-panel-editor-preview-toggle"]')
        await wait_for(page, "document.querySelectorAll('[data-testid=\"ide-panel-editor-body\"] .monaco-editor').length > 0", 25, "source")
        await asyncio.sleep(1.0)
        await click_selector_or_none(page, '[data-testid="ide-panel-editor-preview-toggle"]')
        await wait_for(page, "document.querySelectorAll('[data-testid=\"ide-panel-editor-preview\"]').length > 0", 25, "preview remount")
        await asyncio.sleep(8.0)

        meta = await ev(page, "(async () => { try { const r = await fetch('/node_modules/.vite/deps/_metadata.json');"
                              " const j = await r.json(); return {status: r.status,"
                              " has_mermaid: !!(j.optimized && (j.optimized.mermaid || 'mermaid' in j.optimized)),"
                              " dep_count: Object.keys(j.optimized || {}).length,"
                              " sample: Object.keys(j.optimized || {}).slice(0, 20)}; }"
                              " catch (e) { return {err: String(e).slice(0,120)}; } })()", timeout_ms=15000)
        dump("diag_mermaid_network", {"requests": reqs, "deps_metadata": meta})
        mer = {k: v for k, v in reqs.items() if "mermaid" in v["url"].lower()}
        print(json.dumps({"mermaid_requests": list(mer.values()), "total_requests": len(reqs),
                          "deps_metadata": meta}, ensure_ascii=False, indent=1))


asyncio.run(main())
