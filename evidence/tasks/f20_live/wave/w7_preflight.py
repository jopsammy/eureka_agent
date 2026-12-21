# -*- coding: utf-8 -*-
"""F20 G4 收口轮 — 前置自检（放行门）。

- 端口 owner：5173/4096/8770/9333（Get-NetTCPConnection 双栈全列、owner 去重）
- 核 4096 /api/health 200、桥 8770 /healthz 200
- prepare() 前置面：onboarding-completed flag（false ⇒ set + reload，带 timeOrigin 断言登记）、hash、textarea
- CDP 可达性经 pw_connect prewarm 验证
存 w7_preflight.json。
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wlib import CORE, BRG, http_json, port_owners, save, log  # noqa: E402
from pw_lib import pw_connect  # noqa: E402
from pw_e2lib import ev  # noqa: E402


async def main():
    t0 = time.time()
    rec = {"entry": "F20 G4 收口轮 前置自检", "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
           "ports": {}, "health": {}, "onboarding": {}, "steps": []}

    for port, tag in ((5173, "renderer"), (4096, "core"), (8770, "bridge"), (9333, "cdp")):
        rec["ports"][tag] = {"port": port, "owners": port_owners(port)}
    log(f"ports: {json.dumps(rec['ports'])}")

    rec["health"]["core_api_health"] = http_json("GET", f"{CORE}/api/health", timeout=8)
    rec["health"]["bridge_healthz"] = http_json("GET", f"{BRG}/healthz", timeout=8)
    log(f"health: core={rec['health']['core_api_health'][0]} bridge={rec['health']['bridge_healthz'][0]}")

    async with pw_connect() as w:
        rec["prewarm"] = w.prewarm_result
        page = w.page
        rec["page_url"] = page.url
        ob = await ev(page, "(() => ({flag: localStorage.getItem('onboarding-completed'), hash: location.hash,"
                            " textareas: document.querySelectorAll('textarea').length}))()")
        rec["onboarding"]["before"] = ob
        log(f"onboarding before: {json.dumps(ob)}")
        if ob.get("flag") != "true":
            t_before = await ev(page, "performance.timeOrigin")
            await ev(page, "localStorage.setItem('onboarding-completed','true')")
            await page.reload(timeout=60000, wait_until="domcontentloaded")
            await asyncio.sleep(8)
            t_after = await ev(page, "performance.timeOrigin")
            ob2 = await ev(page, "(() => ({flag: localStorage.getItem('onboarding-completed'),"
                                 " hash: location.hash, textareas: document.querySelectorAll('textarea').length}))()")
            rec["onboarding"]["repaired"] = {"needed": True, "timeOrigin_changed": t_before != t_after,
                                             "after": ob2}
            log(f"onboarding repaired: {json.dumps(rec['onboarding']['repaired'])}")
        else:
            rec["onboarding"]["repaired"] = {"needed": False}

    rec["elapsed_s"] = round(time.time() - t0, 1)
    save("w7_preflight", rec)

    ports_ok = all(rec["ports"][t]["owners"] for t in ("renderer", "core", "bridge", "cdp"))
    health_ok = rec["health"]["core_api_health"][0] == 200 and rec["health"]["bridge_healthz"][0] == 200
    ob_final = rec["onboarding"].get("before", {}).get("flag")
    if rec["onboarding"]["repaired"].get("needed"):
        ob_final = (rec["onboarding"]["repaired"].get("after") or {}).get("flag")
    ob_ok = ob_final == "true"
    print(json.dumps({"preflight_ok": bool(ports_ok and health_ok and ob_ok),
                      "ports_ok": ports_ok, "health_ok": health_ok, "onboarding_ok": ob_ok,
                      "onboarding": rec["onboarding"],
                      "health": {k: v[0] for k, v in rec["health"].items()},
                      "ports": rec["ports"]}, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
