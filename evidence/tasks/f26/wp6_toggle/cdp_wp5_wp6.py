# -*- coding: utf-8 -*-
"""f26 WP5/WP6 通道 B 探针（offset 25, CDP 9358）。单次 < 5min，无窗。"""
import json
import pathlib
import sys
import time

from playwright.sync_api import sync_playwright

CDP = "http://127.0.0.1:9358"
OUT = pathlib.Path(r"D:\eureka_agent\test_reports\f26\wp6_toggle")
OUT.mkdir(parents=True, exist_ok=True)
RESULT = OUT / "channel_b_wp5_wp6.json"
SHOT = OUT / "wp6_after_leave.png"

result = {
    "cdp": CDP,
    "selfcheck": {},
    "wp6": {},
    "wp5": {},
    "console_errors": [],
    "verdict": "undecidable",
}


def state(page):
    return page.evaluate(
        """() => {
          const el = document.querySelector('[data-madoka-switch]');
          return {
            exists: !!el,
            count: document.querySelectorAll('[data-madoka-switch]').length,
            state: el ? el.getAttribute('data-madoka-state') : null,
            phase: el ? el.getAttribute('data-madoka-phase') : null,
            url: location.href
          };
        }"""
    )


def tier(page):
    return page.evaluate(
        """() => {
          const el = document.querySelector('[data-eureka-mode-tool]');
          return {
            exists: !!el,
            count: document.querySelectorAll('[data-eureka-mode-tool]').length,
            tier: el ? el.getAttribute('data-eureka-tier') : null,
            label: el ? (el.textContent || '').trim() : null
          };
        }"""
    )


try:
    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp(CDP, timeout=15000)
        ctx = browser.contexts[0]
        page = None
        for pg in ctx.pages:
            if "5198" in (pg.url or ""):
                page = pg
                break
        if page is None:
            page = ctx.pages[0]

        page.on("console", lambda m: result["console_errors"].append(m.text) if m.type == "error" else None)

        page.wait_for_selector("[data-madoka-switch]", timeout=15000)
        result["selfcheck"]["before"] = state(page)
        result["selfcheck"]["madoka_hits"] = result["selfcheck"]["before"]["count"]
        result["selfcheck"]["mode_tool"] = tier(page)

        # ---- WP6: ON -> OFF ----
        start = state(page)
        result["wp6"]["start"] = start
        if start["state"] == "eureka":
            page.locator("[data-madoka-switch] [role='switch']").first.click()
            deadline = time.time() + 12
            while time.time() < deadline:
                s = state(page)
                if s["state"] == "chatbox" and s["phase"] == "idle":
                    break
                time.sleep(0.3)
            result["wp6"]["after_leave"] = state(page)
            page.screenshot(path=str(SHOT))

            # ---- back to eureka（engage 幂等；给足窗口）----
            page.locator("[data-madoka-switch] [role='switch']").first.click()
            deadline = time.time() + 40
            while time.time() < deadline:
                s = state(page)
                if s["state"] == "eureka" and s["phase"] == "idle":
                    break
                time.sleep(0.5)
            result["wp6"]["after_enter"] = state(page)
        else:
            result["wp6"]["skipped"] = "start state != eureka"

        # ---- WP5: home inputbar three-tier toggle ----
        reqs = []
        page.on("request", lambda r: reqs.append({"url": r.url, "method": r.method}) if "/api/governance/mode" in r.url else None)
        page.goto("http://127.0.0.1:5198/#/", wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(2500)
        t0 = tier(page)
        result["wp5"]["before"] = t0
        result["wp5"]["selfcheck_hits"] = t0["count"]
        if t0["exists"]:
            page.locator("[data-eureka-mode-tool] [role='switch']").first.click()
            page.wait_for_timeout(2200)
            result["wp5"]["after_click"] = tier(page)
            result["wp5"]["requests"] = reqs
        else:
            result["wp5"]["skipped"] = "mode tool not found on /#/"
            result["wp5"]["requests"] = reqs

        result["verdict"] = "green" if (
            result["selfcheck"].get("madoka_hits", 0) > 0
            and result["wp6"].get("after_leave", {}).get("state") == "chatbox"
            and result["wp6"].get("after_enter", {}).get("state") == "eureka"
        ) else "undecidable"
        browser.close()
except Exception as exc:  # noqa: BLE001
    result["error"] = f"{type(exc).__name__}: {exc}"
    result["verdict"] = "undecidable"
finally:
    RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(0)
