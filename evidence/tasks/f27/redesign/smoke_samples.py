from pathlib import Path

from playwright.sync_api import sync_playwright

base = Path(r"D:\eureka_agent\test_reports\f27\redesign")
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    for name in ["v1-eukaryon", "v2-garden", "v3-orbit", "v4-merged"]:
        page = browser.new_page(viewport={"width": 1600, "height": 980})
        errors = []
        console_errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "console",
            lambda m: console_errors.append(m.text) if m.type == "error" else None,
        )
        page.goto((base / name / "index.html").as_uri())
        page.wait_for_timeout(1800)
        overflow = page.evaluate(
            "document.documentElement.scrollWidth - document.documentElement.clientWidth"
        )
        nodes = page.evaluate(
            "document.querySelectorAll('[data-node], .node, .agent-node, .iso-node').length"
        )
        print(
            name,
            "overflowX=", overflow,
            "nodes=", nodes,
            "errors=", errors[:2],
            "console=", console_errors[:2],
            flush=True,
        )
        page.close()
    browser.close()
