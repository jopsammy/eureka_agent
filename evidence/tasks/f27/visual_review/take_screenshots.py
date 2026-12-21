"""
f27 visual_review: render the static samples and capture screenshots.

Constraints (AGENTS.md §4.13 / §4.16):
- headless only; no dev server, no kernel/bridge, no fixed ports (Playwright uses a pipe);
- every run has a deadline; bounded loop; no visible window;
- observations are self-checked: state attrs, anchor counts, image hashes, dimensions.

Run:
    python test_reports/f27/visual_review/take_screenshots.py
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

BASE = Path(__file__).resolve().parent
OUT = BASE / "screenshots"
INDEX_URL = (BASE / "index.html").as_uri()
PERF_URL = (BASE / "perf.html").as_uri()
DEADLINE_S = 240
START = time.monotonic()

REQUIRED = [
    "legend_A.png",
    "legend_B.png",
    "legend_C.png",
    "breathing_inactive.png",
    "breathing_active.png",
    "confirm_bar.png",
    "perf_2000.png",
    "perf_5000.png",
]
EXTRA = [
    "breathing_tiers.png",
    "confirm_success_empty.png",
    "confirm_success_message.png",
]


def check_deadline(stage: str) -> None:
    if time.monotonic() - START > DEADLINE_S:
        raise TimeoutError(f"deadline {DEADLINE_S}s exceeded at {stage}")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def describe_image(path: Path) -> dict:
    with Image.open(path) as im:
        width, height = im.size
        mode = im.mode
    return {
        "path": path.name,
        "bytes": path.stat().st_size,
        "width": width,
        "height": height,
        "mode": mode,
        "sha256": sha256(path),
    }


def screenshot(page, selector: str, name: str, *, animations: str | None = "disabled") -> dict:
    check_deadline(f"shot {name}")
    loc = page.locator(selector)
    loc.scroll_into_view_if_needed(timeout=15000)
    page.wait_for_timeout(120)
    kwargs = {"path": str(OUT / name)}
    if animations is not None:
        kwargs["animations"] = animations
    loc.screenshot(**kwargs)
    check_deadline(f"shot {name} (after)")
    return describe_image(OUT / name)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    evidence: dict = {
        "generatedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "generator": "take_screenshots.py",
        "environment": {
            "viewport": {"width": 1440, "height": 1000},
            "deviceScaleFactor": 2,
            "headless": True,
            "reducedMotion": "no-preference",
        },
        "screenshots": [],
        "anchors": {},
        "sample": {},
        "perf": {},
        "consoleErrors": [],
        "pageErrors": [],
        "checks": {},
    }
    errors: list[str] = []

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            evidence["environment"]["browser"] = f"Chromium {browser.version}"
            context = browser.new_context(
                viewport={"width": 1440, "height": 1000},
                device_scale_factor=2,
                reduced_motion="no-preference",
            )
            page = context.new_page()
            page.set_default_timeout(30000)
            page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
            page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))

            # ---------- index ----------
            check_deadline("goto index")
            page.goto(INDEX_URL, wait_until="load")
            page.wait_for_function("window.__SAMPLE_READY__ === true", timeout=15000)
            page.evaluate("document.fonts.ready.then(() => true)")
            evidence["sample"]["initialState"] = page.evaluate("window.__SAMPLE__.state()")
            evidence["sample"]["selfCheck"] = page.evaluate("window.__SAMPLE_SELFCHECK__")
            evidence["anchors"]["index"] = page.evaluate(
                "Array.from(document.querySelectorAll('[data-anchor]')).map(e => e.getAttribute('data-anchor'))"
            )

            for variant in ("A", "B", "C"):
                check_deadline(f"legend {variant}")
                page.evaluate("v => window.__SAMPLE__.setLegend(v)", variant)
                state = page.evaluate("window.__SAMPLE__.state()")
                visible = page.evaluate(
                    "v => { const p = document.querySelector('#panel-' + v); return p && !p.hidden && p.dataset.visible === 'true'; }",
                    variant,
                )
                if not visible or state["legend"] != variant:
                    raise RuntimeError(f"legend {variant} not visible / state mismatch: {state}")
                info = screenshot(page, f"#panel-{variant}", f"legend_{variant}.png")
                info["state"] = {"legend": state["legend"], "variant": variant, "visible": visible}
                info["nodeCount"] = page.evaluate(
                    "v => document.querySelectorAll('#panel-' + v + ' [data-node-id]').length", variant
                )
                evidence["screenshots"].append(info)

            # ---------- breathing ----------
            page.evaluate("window.__SAMPLE__.setBreathing('inactive'); window.__SAMPLE__.setFreeze(false)")
            page.wait_for_timeout(150)
            if page.evaluate("document.body.dataset.breathing") != "inactive":
                raise RuntimeError("breathing inactive state not set")
            inactive_info = screenshot(page, '[data-anchor="breathing-stage"]', "breathing_inactive.png")
            inactive_info["state"] = {"breathing": "inactive", "frozen": False}
            evidence["screenshots"].append(inactive_info)

            page.evaluate("window.__SAMPLE__.setBreathing('active'); window.__SAMPLE__.setFreeze(true)")
            page.wait_for_timeout(250)
            if page.evaluate("document.body.dataset.breathing") != "active":
                raise RuntimeError("breathing active state not set")
            active_info = screenshot(page, '[data-anchor="breathing-stage"]', "breathing_active.png", animations=None)
            active_info["state"] = {"breathing": "active", "frozen": True, "freezeDelay": "-0.35s"}
            evidence["screenshots"].append(active_info)

            tiers_info = screenshot(page, '[data-anchor="breathing-tiers"]', "breathing_tiers.png")
            tiers_info["state"] = {"breathing": "active", "tiers": ["gte1", "gte2", "ratio"]}
            evidence["screenshots"].append(tiers_info)

            # ---------- F3/F4 ----------
            page.evaluate("window.__SAMPLE__.setConfirm('confirming', '')")
            page.wait_for_timeout(150)
            if page.evaluate("document.querySelector('[data-anchor=\"confirm-demo\"]').dataset.phase") != "confirming":
                raise RuntimeError("confirm phase not set")
            confirm_info = screenshot(page, '[data-anchor="confirm-demo"]', "confirm_bar.png")
            confirm_info["state"] = {"phase": "confirming", "message": "empty"}
            evidence["screenshots"].append(confirm_info)

            page.evaluate("window.__SAMPLE__.setConfirm('terminated', '')")
            page.wait_for_timeout(150)
            confirm_empty_info = screenshot(page, '[data-anchor="confirm-demo"]', "confirm_success_empty.png")
            confirm_empty_info["state"] = {"phase": "terminated", "message": "empty"}
            evidence["screenshots"].append(confirm_empty_info)

            page.evaluate(
                "window.__SAMPLE__.setConfirm('terminated', '采样偏慢，先停；证据留在 visual_review。')"
            )
            page.wait_for_timeout(150)
            confirm_msg_info = screenshot(page, '[data-anchor="confirm-demo"]', "confirm_success_message.png")
            confirm_msg_info["state"] = {"phase": "terminated", "message": "present"}
            evidence["screenshots"].append(confirm_msg_info)

            page.evaluate("window.__SAMPLE__.setConfirm('confirming', '')")
            page.evaluate("window.__SAMPLE__.setBreathing('inactive'); window.__SAMPLE__.setFreeze(false)")
            page.evaluate("window.__SAMPLE__.setLegend('A')")

            # ---------- perf ----------
            perf_page = context.new_page()
            perf_page.set_default_timeout(30000)
            perf_page.on(
                "console",
                lambda m: errors.append(f"perf.console.{m.type}: {m.text}") if m.type == "error" else None,
            )
            perf_page.on("pageerror", lambda e: errors.append(f"perf.pageerror: {e}"))
            check_deadline("goto perf")
            perf_page.goto(PERF_URL, wait_until="load")
            perf_page.wait_for_function("window.__PERF_READY__ === true", timeout=15000)
            perf_page.evaluate("document.fonts.ready.then(() => true)")
            evidence["anchors"]["perf"] = perf_page.evaluate(
                "Array.from(document.querySelectorAll('[data-anchor]')).map(e => e.getAttribute('data-anchor'))"
            )

            perf_runs = {}
            for n in (500, 2000, 5000):
                check_deadline(f"perf N={n}")
                perf_page.click(f'button[data-n="{n}"]')
                perf_page.click("#run")
                perf_page.wait_for_function(
                    "document.querySelector('[data-anchor=\"perf-root\"]').dataset.state === 'done'",
                    timeout=120000,
                )
                perf_page.wait_for_timeout(450)
                st = perf_page.evaluate("window.__PERF__.state()")
                perf_runs[str(n)] = st
                if n in (2000, 5000):
                    check_deadline(f"perf screenshot N={n}")
                    perf_page.screenshot(path=str(OUT / f"perf_{n}.png"), full_page=True, animations="disabled")
                    info = describe_image(OUT / f"perf_{n}.png")
                    info["state"] = {
                        "n": n,
                        "rootState": perf_page.evaluate(
                            "document.querySelector('[data-anchor=\"perf-root\"]').dataset.state"
                        ),
                        "combinedP95": st["last"]["combined"]["p95"] if st.get("last") else None,
                        "scaleMax": perf_page.evaluate(
                            "document.querySelector('[data-anchor=\"threshold-chart\"]').dataset.scaleMax"
                        ),
                        "refLineCount": perf_page.evaluate(
                            "document.querySelectorAll('[data-field=\"chart-lines\"] .ref').length"
                        ),
                        "barWidths": perf_page.evaluate(
                            "Array.from(document.querySelectorAll('.chart-row .bar')).map(b => b.style.width)"
                        ),
                        "thresholds": perf_page.evaluate(
                            "Array.from(document.querySelectorAll('[data-candidate]')).map(c => ({id:c.dataset.candidate, applicable:c.dataset.applicable, verdict:c.dataset.verdict, threshold:c.querySelector('[data-field=threshold]').textContent, measured:c.querySelector('[data-field=measured]').textContent}))"
                        ),
                    }
                    if info["state"]["refLineCount"] != 4 or len(info["state"]["barWidths"]) != 3:
                        errors.append(f"perf N={n}: chart structure mismatch ({info['state']})")
                    evidence["screenshots"].append(info)
            evidence["perf"] = perf_runs

            # ---------- checks ----------
            ids = [s["path"] for s in evidence["screenshots"]]
            missing = [name for name in REQUIRED if name not in ids]
            evidence["checks"]["requiredScreenshotsPresent"] = not missing
            evidence["checks"]["missing"] = missing

            dims = {s["path"]: [s["width"], s["height"]] for s in evidence["screenshots"]}
            evidence["checks"]["dimensions"] = dims
            evidence["checks"]["distinctImages"] = {
                "legend_A_vs_B": next(s["sha256"] for s in evidence["screenshots"] if s["path"] == "legend_A.png")
                != next(s["sha256"] for s in evidence["screenshots"] if s["path"] == "legend_B.png"),
                "legend_B_vs_C": next(s["sha256"] for s in evidence["screenshots"] if s["path"] == "legend_B.png")
                != next(s["sha256"] for s in evidence["screenshots"] if s["path"] == "legend_C.png"),
                "breathing_inactive_vs_active": next(
                    s["sha256"] for s in evidence["screenshots"] if s["path"] == "breathing_inactive.png"
                )
                != next(s["sha256"] for s in evidence["screenshots"] if s["path"] == "breathing_active.png"),
                "confirm_confirming_vs_empty": next(
                    s["sha256"] for s in evidence["screenshots"] if s["path"] == "confirm_bar.png"
                )
                != next(s["sha256"] for s in evidence["screenshots"] if s["path"] == "confirm_success_empty.png"),
                "perf_2000_vs_5000": next(
                    s["sha256"] for s in evidence["screenshots"] if s["path"] == "perf_2000.png"
                )
                != next(s["sha256"] for s in evidence["screenshots"] if s["path"] == "perf_5000.png"),
            }
            evidence["checks"]["allPairsDistinct"] = all(evidence["checks"]["distinctImages"].values())
            evidence["checks"]["selfCheckOk"] = bool(evidence["sample"]["selfCheck"]["ok"])
            evidence["checks"]["perfSelfCheckOk"] = all(
                (perf_runs[k].get("selfCheck") or {}).get("ok") for k in ("2000", "5000") if k in perf_runs
            )
            evidence["checks"]["consoleErrors"] = len(errors)
            evidence["checks"]["allOk"] = (
                not missing
                and evidence["checks"]["allPairsDistinct"]
                and evidence["checks"]["selfCheckOk"]
                and evidence["checks"]["perfSelfCheckOk"]
                and len(errors) == 0
            )

            context.close()
            browser.close()
    except Exception as exc:  # noqa: BLE001 - evidence must record the failure
        errors.append(f"fatal: {exc}")
        evidence["checks"]["allOk"] = False
        evidence["checks"]["fatal"] = str(exc)
    finally:
        evidence["consoleErrors"] = errors
        evidence["checks"]["consoleErrors"] = len(errors)
        (OUT / "evidence.json").write_text(
            json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        elapsed = time.monotonic() - START
        print(f"[f27-visual-review] elapsed {elapsed:.2f}s")
        for item in evidence["screenshots"]:
            print(
                f"  {item['path']:30s} {item['width']}x{item['height']} "
                f"{item['bytes'] / 1024:.1f} KiB"
            )
        print(f"[f27-visual-review] checks={json.dumps(evidence['checks'], ensure_ascii=False)}")
        if errors:
            print("[f27-visual-review] errors:")
            for err in errors:
                print("  " + err)

    return 0 if evidence.get("checks", {}).get("allOk") else 1


if __name__ == "__main__":
    sys.exit(main())
