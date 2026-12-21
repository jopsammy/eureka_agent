# -*- coding: utf-8 -*-
"""诊断：重连后页面/面板/树实况（TargetClosedError 后勘察）。"""
import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from b1_lib import dump, zones  # noqa: E402
from pw_lib import ev, pw_connect  # noqa: E402


async def main():
    async with pw_connect() as w:
        page = w.page
        out = {"url": page.url, "ts": __import__("time").strftime("%H:%M:%S")}
        out["nav"] = await ev(page, "({hash: location.hash, timeOrigin: Math.round(performance.timeOrigin), navType: performance.getEntriesByType('navigation')[0]?.type || null})")
        out["zones"] = await zones(page)
        out["tree_paths"] = await ev(page, "(() => Array.from(document.querySelectorAll('[data-testid=\"ide-panel-tree\"] span[data-path]')).map(e => e.getAttribute('data-path')).slice(0,80))()")
        out["node_classes"] = await ev(page, r"""(() => {
          const dirs = ['d:/eureka_agent','d:/eureka_agent/test_reports','d:/eureka_agent/test_reports/f21','d:/eureka_agent/test_reports/f21/live'];
          return dirs.map(d => {
            const span = Array.from(document.querySelectorAll('span[data-path]')).find(e => e.getAttribute('data-path') === d);
            if (!span) return {d, state: 'missing'};
            const node = span.closest('.ant-tree-treenode');
            return {d, state: node ? node.className : 'no-treenode'};
          });
        })()""")
        out["md_visible"] = await ev(page, "Array.from(document.querySelectorAll('[data-testid=\"ide-panel-tree\"] span[data-path]')).filter(e => /\.md$/i.test(e.getAttribute('data-path')||'')).map(e => e.getAttribute('data-path'))")
        dump("diag_after_close", out)
        print(json.dumps({"url": out["url"], "nav": out["nav"],
                          "panel": out["zones"].get("panel_present"),
                          "toolbar": out["zones"].get("editor_toolbar_path"),
                          "preview": out["zones"].get("preview_toggle_state"),
                          "node_states": [(n["d"], (n.get("state") or "")[:80]) for n in out["node_classes"]],
                          "md_count": len(out["md_visible"])}, ensure_ascii=False, indent=1))


asyncio.run(main())
