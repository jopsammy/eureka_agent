# -*- coding: utf-8 -*-
"""f13 B8 DK-1/DK-2 修复批 · 一次性小探针集（不改判据脚本）。

用法：
  python test_reports/f13_b8_dk_probe.py page      # 渲染层页面状态
  python test_reports/f13_b8_dk_probe.py navagents # 导航 #/agents 并等待裁决中心挂载
"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b5c_lib import awaiting_dom  # noqa: E402

PAGE = r"""
(() => JSON.stringify({
  href: location.href,
  rs: document.readyState,
  moduleTop: !!document.querySelector('[data-testid="module-top"]'),
  center: !!document.querySelector('[data-testid="u6-adjudication-center"]'),
  body: (document.body.innerText || '').slice(0, 100)
}))()
"""


def main(cmd):
    if cmd == "page":
        print(cdp_eval_sync(PAGE))
        return
    if cmd == "navagents":
        cdp_eval_sync("location.hash = '#/agents'")
        for _ in range(15):
            time.sleep(1)
            d = json.loads(cdp_eval_sync(PAGE))
            if d.get("moduleTop"):
                print(json.dumps({"ok": True, "page": d}, ensure_ascii=False))
                return
        print(json.dumps({"ok": False, "page": json.loads(cdp_eval_sync(PAGE))}, ensure_ascii=False))
        return
    if cmd == "dom":
        print(json.dumps(awaiting_dom(), ensure_ascii=False))
        return
    print("unknown cmd", cmd)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "page")
