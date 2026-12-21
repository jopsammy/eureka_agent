"""Behavior probe: dossier button in embedded iframe + same-family fold layer.

Headless Chromium (Playwright), short-lived server on an ephemeral 127.0.0.1
port (never 8779), whole wall 90s, finally closes browser/server.

Run:
  python modules/<module13>/ui/tests/probe_doc_button_embed.py
"""

from __future__ import annotations

import http.server
import json
import os
import re
import sys
import threading
import time
from collections import Counter
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

UI = Path(__file__).resolve().parents[1]
SNAPSHOT = UI / "data" / "real_snapshot.json"
START = time.monotonic()
WHOLE_LIMIT_S = 90.0
PAGE_TIMEOUT_MS = 15_000
STEP_LIMIT_S = 30.0
_hard_stop = False


def elapsed() -> float:
    return time.monotonic() - START


def watchdog() -> None:
    while elapsed() < WHOLE_LIMIT_S:
        if _hard_stop:
            return
        time.sleep(0.2)
    if not _hard_stop:
        print("WALL whole_deadline_exceeded", flush=True)
        os._exit(124)


def step(name: str, started: float) -> None:
    cost = time.monotonic() - started
    if cost > STEP_LIMIT_S:
        raise AssertionError("step wall exceeded: %s %.1fs" % (name, cost))


PARENT_HTML = """<!doctype html>
<html><head><meta charset="utf-8"><title>hsg parent probe</title></head>
<body>
<script>
window.__messages = [];
window.addEventListener('message', function (event) {
  window.__messages.push(event.data);
});
window.__sendHost = function (openDocument) {
  var frame = document.getElementById('f');
  frame.contentWindow.postMessage({
    v: 1,
    type: 'hsg:host',
    capabilities: { openDocument: openDocument, close: true }
  }, window.location.origin);
};
</script>
<iframe id="f" src="/constellation.html" style="width:1280px;height:800px;border:0"></iframe>
</body></html>
"""


def make_server():
    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(UI), **kwargs)

        def do_GET(self):  # noqa: N802
            if self.path.split("?", 1)[0] == "/__parent__.html":
                body = PARENT_HTML.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            super().do_GET()

        def log_message(self, fmt, *args):  # noqa: D401
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, name="hsg-probe-static", daemon=True).start()
    return server, server.server_address[1]


def expected_groups(snapshot: dict) -> Counter:
    def scope_of(member: dict) -> str:
        direct = member.get("scope")
        if isinstance(direct, str) and direct.strip():
            return direct.strip()
        ref = str(member.get("document_ref") or "").replace("\\", "/")
        match = re.search(r"(?:^|/)\.?eureka/\.anchors/specs/([^/]+)(?:/|$)", ref)
        if match:
            return match.group(1)
        corpus = member.get("corpus")
        if isinstance(corpus, str) and corpus.strip():
            return corpus.strip()
        return "unknown"

    counts: Counter = Counter()
    for member in snapshot["members"]:
        scope = scope_of(member)
        claim_type = member.get("claim_type") or "unknown"
        counts[f"{scope}::{claim_type}"] += 1
    return counts


STATE_JS = """() => {
  const app = document.getElementById('app');
  const scene = document.getElementById('clusterScene');
  const markers = [...document.querySelectorAll('#clusterLayer .cluster-marker')].map((n) => ({
    key: n.getAttribute('data-cluster-key'),
    count: Number(n.getAttribute('data-cluster-count')),
    state: n.getAttribute('data-cluster-state'),
    expanded: n.getAttribute('aria-expanded'),
    title: n.getAttribute('title'),
    visible: getComputedStyle(n).display !== 'none'
  }));
  const claims = [...document.querySelectorAll('#expandedLayer .claim')].map((n) => {
    const style = getComputedStyle(n);
    return {
      id: n.getAttribute('data-claim'),
      collapsed: n.getAttribute('data-cluster-collapsed'),
      visibility: style.visibility,
      opacity: style.opacity,
      pointerEvents: style.pointerEvents,
      display: style.display
    };
  });
  const links = [...document.querySelectorAll('#clusterLinkLayer [data-cluster-link="true"]')];
  return {
    loadState: app.getAttribute('data-load-state'),
    markers,
    claims,
    hiddenClaims: claims.filter((c) => c.collapsed === '1').length,
    hiddenCssOk: claims.filter((c) => c.collapsed === '1')
      .every((c) => c.visibility === 'hidden' && c.opacity === '0' && c.pointerEvents === 'none'),
    displayNoneCount: claims.filter((c) => c.display === 'none').length,
    linkCount: Number(document.getElementById('clusterLinkLayer').getAttribute('data-cluster-link-count') || 0),
    linkNodes: links.length,
    linkHasRealAttr: links.some((n) => n.getAttribute('data-relation-real') === 'true'),
    counts: {
      global: scene.getAttribute('data-lens-global'),
      unclosed: scene.getAttribute('data-lens-unclosed'),
      archive: scene.getAttribute('data-lens-archive'),
      ringClosed: scene.getAttribute('data-ring-closed'),
      ringOpen: scene.getAttribute('data-ring-open'),
      ringUnknown: scene.getAttribute('data-ring-unknown'),
      band: scene.getAttribute('data-archive-band'),
      visibleClaims: app.getAttribute('data-visible-claims')
    },
    realCount: document.getElementById('edgeLayer').getAttribute('data-real-relation-count'),
    rosterCluster: [...document.querySelectorAll('#rosterList [data-cluster-toggle]')].map((b) => ({
      key: b.getAttribute('data-cluster-toggle'),
      expanded: b.getAttribute('aria-expanded'),
      title: b.getAttribute('title')
    })).slice(0, 8)
  };
}"""


def find_frame(page, timeout_ms: int = PAGE_TIMEOUT_MS):
    deadline = time.monotonic() + timeout_ms / 1000.0
    while time.monotonic() < deadline:
        for frame in page.frames:
            if "constellation.html" in frame.url:
                return frame
        page.wait_for_timeout(50)
    raise AssertionError("constellation frame not found")


def expand_first_and_open_dossier(frame, page) -> None:
    marker = frame.locator(".cluster-marker").first
    marker.click()
    frame.wait_for_function(
        "() => document.querySelector('.cluster-marker').getAttribute('aria-expanded') === 'true'",
        timeout=PAGE_TIMEOUT_MS,
    )
    row = frame.locator(".roster-row:not(.is-cluster-hidden)").first
    row.click()
    frame.wait_for_function(
        "() => !document.getElementById('dossier').hidden",
        timeout=PAGE_TIMEOUT_MS,
    )


def main() -> int:
    threading.Thread(target=watchdog, name="watchdog", daemon=True).start()
    snapshot = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    groups = expected_groups(snapshot)
    foldable = {key: count for key, count in groups.items() if count >= 2}
    single = sum(count for count in groups.values() if count < 2)
    expected_hidden = sum(foldable.values())
    assert expected_hidden > 0, "snapshot has no foldable family"
    results: list[dict] = []

    def check(label: str, condition: bool, detail: object = "") -> None:
        results.append({"id": label, "ok": bool(condition), "detail": "" if condition else detail})
        print(("PASS " if condition else "FAIL ") + label + ("" if condition else " :: " + repr(detail)), flush=True)

    server = None
    browser = None
    try:
        server, port = make_server()
        base = f"http://127.0.0.1:{port}"

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            errors: list[str] = []

            # ---- embedded without any hsg:host handshake (race simulation) ----
            started = time.monotonic()
            page = browser.new_page(viewport={"width": 1366, "height": 900})
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.goto(base + "/__parent__.html", wait_until="domcontentloaded", timeout=PAGE_TIMEOUT_MS)
            frame = find_frame(page)
            frame.wait_for_function(
                "() => document.getElementById('app')?.getAttribute('data-load-state') === 'ready'",
                timeout=PAGE_TIMEOUT_MS,
            )
            page.wait_for_timeout(150)
            step("embedded_load", started)

            started = time.monotonic()
            state = frame.evaluate(STATE_JS)
            step("fold_state", started)
            check(
                "B.markers_match_foldable_families",
                sorted(m["key"] for m in state["markers"]) == sorted(foldable.keys()),
                {"got": [m["key"] for m in state["markers"]], "want": sorted(foldable.keys())},
            )
            check(
                "B.default_all_foldable_collapsed",
                all(m["state"] == "collapsed" and m["expanded"] == "false" for m in state["markers"]),
                state["markers"],
            )
            check(
                "B.marker_title_has_fold_copy",
                all("展开同族" in m["title"] for m in state["markers"]),
                [m["title"] for m in state["markers"]],
            )
            check(
                "B.default_hidden_members_hidden_and_nonclickable",
                state["hiddenClaims"] == expected_hidden and state["hiddenCssOk"],
                {"hidden": state["hiddenClaims"], "expected": expected_hidden, "cssOk": state["hiddenCssOk"]},
            )
            check(
                "B.display_not_collapsed_for_existing_probes",
                state["displayNoneCount"] == 0,
                state["displayNoneCount"],
            )
            check(
                "B.single_member_family_stays_visible",
                state["claims"].__len__() - state["hiddenClaims"] == single,
                {"visible": state["claims"].__len__() - state["hiddenClaims"], "single": single},
            )
            base_counts = state["counts"]
            check(
                "B.default_links_zero_when_collapsed",
                state["linkCount"] == 0 and state["linkNodes"] == 0 and state["linkHasRealAttr"] is False,
                {"count": state["linkCount"], "nodes": state["linkNodes"]},
            )

            # keyboard expand/collapse on first visually rendered marker
            started = time.monotonic()
            first_marker = frame.locator(".cluster-marker").nth(0)
            first_marker.focus()
            first_marker.press("Enter")
            frame.wait_for_function(
                "() => document.querySelector('.cluster-marker').getAttribute('aria-expanded') === 'true'",
                timeout=PAGE_TIMEOUT_MS,
            )
            expanded_state = frame.evaluate(STATE_JS)
            first_key = expanded_state["markers"][0]["key"]
            first_count = foldable[first_key]
            check(
                "B.keyboard_enter_expands_marker",
                expanded_state["markers"][0]["state"] == "expanded"
                and expanded_state["markers"][0]["expanded"] == "true",
                expanded_state["markers"][0],
            )
            check(
                "B.expanded_members_shown_and_links_drawn",
                expanded_state["hiddenClaims"] == expected_hidden - first_count
                and expanded_state["linkCount"] == first_count
                and expanded_state["linkNodes"] == first_count
                and expanded_state["linkHasRealAttr"] is False,
                {
                    "hidden": expanded_state["hiddenClaims"],
                    "linkCount": expanded_state["linkCount"],
                    "firstCount": first_count,
                },
            )
            check(
                "B.expand_does_not_change_counts",
                expanded_state["counts"] == base_counts
                and expanded_state["realCount"] == state["realCount"],
                {"before": base_counts, "after": expanded_state["counts"]},
            )
            check(
                "B.expanded_marker_title_has_fold_copy",
                "同族折叠" in expanded_state["markers"][0]["title"],
                expanded_state["markers"][0]["title"],
            )
            first_marker.press("Enter")
            frame.wait_for_function(
                "() => document.querySelector('.cluster-marker').getAttribute('aria-expanded') === 'false'",
                timeout=PAGE_TIMEOUT_MS,
            )
            check("B.keyboard_enter_collapses_marker", True)
            step("keyboard_fold", started)

            # click expand + open dossier; button must be enabled without any host message
            started = time.monotonic()
            expand_first_and_open_dossier(frame, page)
            doc_state = frame.evaluate(
                """() => {
                  const button = document.getElementById('dosDocLink');
                  const claim = document.querySelector('.roster-row:not(.is-cluster-hidden)');
                  return {
                    disabled: button.disabled,
                    ariaDisabled: button.getAttribute('aria-disabled'),
                    title: button.title,
                    text: button.textContent,
                    disabledByAttr: button.hasAttribute('disabled')
                  };
                }"""
            )
            check(
                "A.embedded_without_host_handshake_button_enabled",
                doc_state["disabled"] is False and doc_state["ariaDisabled"] == "false",
                doc_state,
            )
            frame.locator("#dosDocLink").click()
            page.wait_for_function(
                "() => window.__messages.some((m) => m && m.type === 'hsg:open-document')",
                timeout=PAGE_TIMEOUT_MS,
            )
            messages = page.evaluate(
                "() => window.__messages.filter((m) => m && m.type === 'hsg:open-document')"
            )
            first_message = messages[-1]
            check(
                "A.click_posts_open_document_to_parent",
                isinstance(first_message, dict)
                and first_message.get("v") == 1
                and bool(first_message.get("path"))
                and "anchor_id" in first_message
                and "repo_root" in first_message,
                first_message,
            )
            step("embedded_doc_button", started)

            # explicit hostCapabilities.openDocument === false disables the button
            started = time.monotonic()
            page.evaluate("() => window.__sendHost(false)")
            page.wait_for_timeout(80)
            disabled_after_host = frame.evaluate(
                "() => document.getElementById('dosDocLink').disabled"
            )
            check("A.host_openDocument_false_disables_button", disabled_after_host is True, disabled_after_host)
            step("host_false", started)
            check("A.no_page_errors_embedded", errors == [], errors[:3])
            page.close()

            # ---- top-level (not embedded): button stays disabled ----
            started = time.monotonic()
            errors2: list[str] = []
            page2 = browser.new_page(viewport={"width": 1366, "height": 900})
            page2.on("pageerror", lambda exc: errors2.append(str(exc)))
            page2.goto(base + "/constellation.html", wait_until="domcontentloaded", timeout=PAGE_TIMEOUT_MS)
            page2.wait_for_function(
                "() => document.getElementById('app')?.getAttribute('data-load-state') === 'ready'",
                timeout=PAGE_TIMEOUT_MS,
            )
            page2.wait_for_timeout(120)
            expand_first_and_open_dossier(page2, page2)
            top_state = page2.evaluate(
                """() => {
                  const button = document.getElementById('dosDocLink');
                  return {
                    disabled: button.disabled,
                    ariaDisabled: button.getAttribute('aria-disabled'),
                    title: button.title
                  };
                }"""
            )
            check(
                "A.not_embedded_button_disabled",
                top_state["disabled"] is True and top_state["ariaDisabled"] == "true",
                top_state,
            )
            check(
                "A.not_embedded_title_guides_cherry",
                "Cherry IDE" in (top_state["title"] or ""),
                top_state,
            )
            check("A.no_page_errors_top_level", errors2 == [], errors2[:3])
            step("top_level_doc_button", started)
            page2.close()
            browser.close()
            browser = None

        failed = [item for item in results if not item["ok"]]
        print(json.dumps({
            "status": "PASS" if not failed else "FAIL",
            "checks": len(results),
            "failed": len(failed),
            "elapsed_s": round(elapsed(), 2),
            "foldable": foldable,
            "single": single,
        }, ensure_ascii=False), flush=True)
        return 0 if not failed else 1
    finally:
        global _hard_stop
        _hard_stop = True
        try:
            if browser is not None:
                browser.close()
        except Exception:
            pass
        try:
            if server is not None:
                server.shutdown()
                server.server_close()
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(main())
