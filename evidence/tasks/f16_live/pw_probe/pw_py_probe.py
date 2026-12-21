# -*- coding: utf-8 -*-
"""F16·playwright 攻坚 — Python playwright connect_over_cdp 协议级诊断探针。

用法（在 pw_probe/ 下）：
    $env:DEBUG='pw:browser*,pw:protocol'; python pw_py_probe.py <tag> <timeout_s>
        <tag>: 日志/结果文件名标签（如 py155_http / py155_ws）
        <timeout_s>: connect 超时（默认 15）
输出：
    pw_py_<tag>.result.json  — 结构化结果（成功则含 contexts/pages）
    stderr 由外部重定向到 pw_py_<tag>.debug.log（DEBUG 协议流）

纪律：硬 deadline（外层 wait_for 包裹）；成功即打印页面清单；失败打印异常类型与消息。
只读连接，不做任何页面操作（交互操作在 smoke 脚本）。
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))

TAG = sys.argv[1] if len(sys.argv) > 1 else "py"
TIMEOUT = float(sys.argv[2]) if len(sys.argv) > 2 else 15.0
ENDPOINT = sys.argv[3] if len(sys.argv) > 3 else "http://127.0.0.1:9333"


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


async def main():
    from playwright.async_api import async_playwright

    result = {"tag": TAG, "endpoint": ENDPOINT, "timeout_s": TIMEOUT,
              "playwright_version": None, "ok": False, "error_type": None,
              "error": None, "contexts": [], "pages": [], "elapsed_s": None,
              "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    t0 = time.monotonic()
    try:
        import playwright
        try:
            from playwright._repo_version import version as pw_version
            result["playwright_version"] = pw_version
        except Exception:
            result["playwright_version"] = getattr(playwright, "__version__", "unknown")

        async with async_playwright() as p:
            log(f"connecting {ENDPOINT} (timeout={TIMEOUT}s) ...")
            browser = await asyncio.wait_for(
                p.chromium.connect_over_cdp(ENDPOINT, timeout=TIMEOUT * 1000),
                timeout=TIMEOUT + 5.0)
            result["ok"] = True
            try:
                result["browser_version"] = browser.version
            except Exception as e:
                result["browser_version"] = f"ERR {e}"
            for ci, ctx in enumerate(browser.contexts):
                pages = []
                for pg in ctx.pages:
                    pages.append({"url": pg.url[:150], "title": None})
                result["contexts"].append({"index": ci, "n_pages": len(pages)})
                result["pages"].extend(pages)
            log(f"CONNECTED. browser={result.get('browser_version')} "
                f"contexts={len(result['contexts'])} pages={len(result['pages'])}")
            for pg in result["pages"]:
                log(f"  page: {pg['url'][:110]}")
            # 轻量读操作验证驱动可用（不改变页面状态）
            try:
                if browser.contexts and browser.contexts[0].pages:
                    page = browser.contexts[0].pages[0]
                    title = await asyncio.wait_for(page.title(), timeout=10)
                    result["pages"][0]["title"] = title
                    log(f"  title() ok: {title[:80]}")
            except Exception as e:
                result["read_probe_error"] = f"{type(e).__name__}: {e}"
                log(f"  title() FAILED: {type(e).__name__}: {e}")
            await browser.close()
    except asyncio.TimeoutError:
        result["error_type"] = "asyncio.TimeoutError"
        result["error"] = f"connect_over_cdp did not return within {TIMEOUT}s (outer guard)"
        log(f"TIMEOUT: {result['error']}")
    except Exception as e:
        result["error_type"] = type(e).__name__
        result["error"] = str(e)[:2000]
        log(f"FAILED: {type(e).__name__}: {str(e)[:500]}")
    result["elapsed_s"] = round(time.monotonic() - t0, 2)
    out = os.path.join(HERE, f"pw_py_{TAG}.result.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    log(f"result -> {out} (ok={result['ok']}, {result['elapsed_s']}s)")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
