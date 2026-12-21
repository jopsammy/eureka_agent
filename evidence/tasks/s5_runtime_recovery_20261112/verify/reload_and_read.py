import json, os, sys, time, re
from playwright.sync_api import sync_playwright

OUT = r"D:\eureka_agent\test_reports\s5_runtime_recovery_20261112\verify"
os.makedirs(OUT, exist_ok=True)
CDP = "http://127.0.0.1:9384"
DEADLINE = time.monotonic() + 110  # whole-case wall (MDLT <=120s)


def snap(page):
    return page.evaluate(
        """() => {
            const txt = document.body ? document.body.innerText : '';
            const draggables = document.querySelectorAll('[draggable="true"]').length;
            const textareas = document.querySelectorAll('textarea').length;
            const insp = document.querySelectorAll('[data-insp-path]').length;
            return {
                url: location.href,
                textLen: txt.length,
                text: txt.slice(0, 1500),
                draggables,
                textareas,
                inspNodes: insp,
                hasEureka: /eureka/i.test(txt),
                timeOrigin: performance.timeOrigin
            };
        }"""
    )


result = {"cdp": CDP, "steps": []}
with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp(CDP, timeout=15000)
    try:
        page = None
        for ctx in browser.contexts:
            for pg in ctx.pages:
                if "5224" in (pg.url or ""):
                    page = pg
                    break
        if page is None:
            raise RuntimeError("dev-51 renderer page (5224) not found")
        result["pageTitle"] = page.title()

        # pre-reload state (RED side: stale undefined agents data)
        pre = snap(page)
        result["preReload"] = pre
        result["steps"].append({"step": "pre_reload_snapshot", "ok": True, "ts": time.time()})

        # action: reload renderer only (no process restart, no shared plane)
        r = page.reload(wait_until="domcontentloaded", timeout=20000)
        result["steps"].append({"step": "reload", "ok": True, "status": getattr(r, "status", None), "ts": time.time()})

        # bounded polling (10s step wall) for agent list + session area
        ok = False
        t0 = time.monotonic()
        while time.monotonic() - t0 < 15 and time.monotonic() < DEADLINE:
            st = snap(page)
            if st["hasEureka"] and st["draggables"] > 0:
                ok = True
                break
            time.sleep(0.5)
        post = snap(page)
        result["postReload"] = post
        result["steps"].append({"step": "poll_agent_and_sessions", "ok": ok, "elapsedMs": int((time.monotonic() - t0) * 1000)})

        # navigate to agents route explicitly if not there
        if "#/agents" not in (post["url"] or ""):
            page.goto("http://127.0.0.1:5224/#/agents", wait_until="domcontentloaded", timeout=20000)
            time.sleep(2)
            result["postReload"] = snap(page)

        # 器械自检：目标锚点命中数 > 0
        sel = page.evaluate(
            """() => ({
                root: !!document.querySelector('#root'),
                nav: document.querySelectorAll('a[href*=\"agents\"]').length,
                anyAgentText: (document.body.innerText.match(/eureka/gi) || []).length
            })"""
        )
        result["selftest"] = sel
    finally:
        browser.close()

result["judgement"] = {
    "preReload_agentVisible": bool(result.get("preReload", {}).get("hasEureka")),
    "postReload_agentVisible": bool(result.get("postReload", {}).get("hasEureka")),
    "postReload_sessionItems": result.get("postReload", {}).get("draggables"),
    "red_side_observed": not bool(result.get("preReload", {}).get("hasEureka")),
}
with open(os.path.join(OUT, "reload_and_read.json"), "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=2)
print(json.dumps(result["judgement"], ensure_ascii=False))
print("pre.text:", (result.get("preReload", {}).get("text") or "")[:400].replace("\n", " | "))
print("post.text:", (result.get("postReload", {}).get("text") or "")[:400].replace("\n", " | "))
print("selftest:", result.get("selftest"))
