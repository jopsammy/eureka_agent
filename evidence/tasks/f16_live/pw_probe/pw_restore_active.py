# -*- coding: utf-8 -*-
"""收尾：把活动会话恢复为本 subagent 介入前的原值（session_1791142608034_cbki8h1ge）。

背景：F16 playwright 攻坚期间为复现委派路径把活动会话切到 session_1791118518465_sdseqj234；
测试完毕恢复原活动会话（真实点击），最小化对共享 dev 实例的扰动。
"""
import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

from pw_e2lib import ensure_active_session, ev, GET_ACTIVE_JS  # noqa: E402
from pw_lib import pw_connect, log  # noqa: E402

ORIGINAL = "session_1791142608034_cbki8h1ge"


async def main():
    async with pw_connect() as w:
        page = w.page
        r = await ensure_active_session(page, sid=ORIGINAL)
        print("restore:", json.dumps(r, ensure_ascii=False)[:400])
        cur = await ev(page, GET_ACTIVE_JS)
        print("active now:", cur.get("sessionId"))
        out = os.path.join(HERE, "pw_restore_active.result.json")
        with open(out, "w", encoding="utf-8") as f:
            json.dump({"restore": r, "active": cur}, f, ensure_ascii=False, indent=1)
        log(f"-> {out}")


asyncio.run(main())
