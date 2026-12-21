# -*- coding: utf-8 -*-
"""Read-only DOM diagnostic: how is the cluster panel bound to a session? (exploratory)."""
import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
LIVE = r"D:\eureka_agent\test_reports\f39\w7\live_20261105"
sys.path.insert(0, LIVE)
import live_common as L  # noqa: E402

JS = r"""
(() => {
  const out = {};
  try {
    const s = window.store.getState();
    out.activeSessionId = s?.sessions?.activeSessionId || s?.chat?.activeSessionId || null;
    out.sessionsKeys = Object.keys(s?.sessions || {});
    // find session list items
    const cand = Array.from(document.querySelectorAll('[data-session-id], [data-testid*="session"], [class*="session-item"], [class*="SessionItem"]'));
    out.sessionAnchors = cand.slice(0, 40).map(el => ({
      tag: el.tagName,
      cls: String(el.className).slice(0, 70),
      sid: el.getAttribute('data-session-id'),
      testid: el.getAttribute('data-testid'),
      text: (el.innerText || '').slice(0, 40)
    }));
    out.panelRootNode = Array.from(document.querySelectorAll('[data-cluster-node]')).map(el => el.getAttribute('data-cluster-node'));
    out.topText = (document.body.innerText || '').slice(0, 200);
  } catch (e) { out.err = String(e); }
  return out;
})()
"""


async def main():
    async with L.C.Cdp() as cdp:
        await L.ensure_agents(cdp, 20)
        r = await cdp.eval(JS)
        print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
