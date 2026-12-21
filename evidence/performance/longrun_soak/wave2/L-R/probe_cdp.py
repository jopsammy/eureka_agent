# -*- coding: utf-8 -*-
"""Quick CDP probe: list pages, DOM anchors, timeOrigin, heap, document listeners count attempt."""
import json
import sys

from playwright.sync_api import sync_playwright

CDP = "http://127.0.0.1:9673"


def main():
    out = {"cdp": CDP, "pages": []}
    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp(CDP, timeout=15000)
        out["contexts"] = len(browser.contexts)
        for ctx in browser.contexts:
            for page in ctx.pages:
                info = {"url": page.url, "title": None, "probe": None}
                try:
                    info["title"] = page.title()
                except Exception as exc:  # noqa: BLE001
                    info["title"] = f"<err {exc!r}>"
                try:
                    info["probe"] = page.evaluate("""() => {
                        const q = (s) => document.querySelectorAll(s).length;
                        return {
                          readyState: document.readyState,
                          timeOrigin: performance.timeOrigin,
                          now: performance.now(),
                          nodeCount: document.getElementsByTagName('*').length,
                          bodyChildren: document.body ? document.body.children.length : -1,
                          htmlLen: document.documentElement ? document.documentElement.outerHTML.length : -1,
                          anchors: {
                            '#root': q('#root'),
                            '[class*=message]': q('[class*=message]'),
                            '[class*=Message]': q('[class*=Message]'),
                            textarea: q('textarea'),
                            '[contenteditable]': q('[contenteditable]'),
                            '[data-testid]': q('[data-testid]'),
                            '[class*=sidebar]': q('[class*=sidebar]'),
                            '[class*=Sidebar]': q('[class*=Sidebar]'),
                            '[class*=agent]': q('[class*=agent]'),
                            '[class*=Agent]': q('[class*=Agent]'),
                            '[class*=cluster]': q('[class*=cluster]'),
                            '[class*=Cluster]': q('[class*=Cluster]'),
                          },
                          memory: performance.memory ? {
                            usedJSHeapSize: performance.memory.usedJSHeapSize,
                            totalJSHeapSize: performance.memory.totalJSHeapSize,
                          } : null,
                          hash: location.hash,
                          href: location.href,
                        };
                    }""")
                except Exception as exc:  # noqa: BLE001
                    info["probe"] = {"error": repr(exc)}
                out["pages"].append(info)
        try:
            browser.close()
        except Exception:
            pass
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    main()
