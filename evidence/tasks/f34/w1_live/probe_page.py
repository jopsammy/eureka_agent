"""Small read-only page-state probe (f34 W1 live, offset 26).

Reuses the f27 R9 probe helpers (read-only import). No writes outside
``test_reports/f34/**``.
"""
import asyncio
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROBES = r"D:\eureka_agent\test_reports\f27\r9\probes"
T3T5 = r"D:\eureka_agent\test_reports\f27\r9\t3t5\probes"
for p in (PROBES, T3T5, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import cdp_common as C  # noqa: E402
import p2_common as P2  # noqa: E402
import v4_probe as V  # noqa: E402

EXPRS = {
    "title": "document.title",
    "html_len": "document.documentElement.outerHTML.length",
    "body_html": "document.body ? document.body.innerHTML.slice(0,300) : null",
    "href": "location.href",
    "hash": "location.hash",
    "root_count": "document.querySelectorAll('#root, #app, .app').length",
    "all_count": "document.querySelectorAll('*').length",
    "body_text": "document.body ? document.body.innerText.slice(0,500) : null",
}


async def main() -> int:
    out = {}
    async with C.Cdp() as cdp:
        snap = await V._sample(cdp)
        for k, expr in EXPRS.items():
            try:
                out[k] = await cdp.eval(expr)
            except Exception as exc:  # noqa: BLE001
                out[k] = "ERR: %s" % str(exc)[:200]
        for k in (
            "sessionSelected",
            "r9CoreHits",
            "panelRootPresent",
            "panelOpen",
            "panelScene",
            "entryPhase",
            "messageInputCount",
            "nodes",
            "terminalEvents",
            "composer",
            "inputbarPresent",
        ):
            out["snap_" + k] = snap.get(k)
    target = os.path.join(HERE, "page_state.json")
    with open(target, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print("wrote", target)
    print(
        "sessionSelected=%s r9CoreHits=%s panelRoot=%s nodes=%s title=%s"
        % (
            out.get("snap_sessionSelected"),
            out.get("snap_r9CoreHits"),
            out.get("snap_panelRootPresent"),
            len(out.get("snap_nodes") or []),
            str(out.get("title"))[:40],
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
