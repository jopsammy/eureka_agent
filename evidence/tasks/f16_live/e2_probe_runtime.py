# -*- coding: utf-8 -*-
"""E2 临时探针：runtime store 形态（activeAgentId/activeSessionId）+ DB 核 id 映射（只读）。"""
import asyncio
import json
import os
import sqlite3
import sys

sys.stdout.reconfigure(encoding="utf-8")

from e2_human_input import cdp_lock, connect_page

JS = r"""(() => {
  const st = window.store.getState();
  const rt = st.runtime || {};
  const chat = rt.chat || {};
  return {
    runtimeKeys: Object.keys(rt),
    chatKeys: Object.keys(chat),
    activeAgentId: chat.activeAgentId,
    activeSessionIds: chat.activeSessionIds || chat.activeSessionIdMap || null,
    chatRaw: JSON.parse(JSON.stringify(chat, (k,v)=> typeof v==='function'?undefined:v)),
  };
})()"""


async def main():
    async with cdp_lock("e2_probe_runtime", expected_seconds=30):
        async with connect_page() as cdp:
            v = await cdp.eval_js(JS)
            print(json.dumps(v, ensure_ascii=False, indent=1)[:2000])

    db = os.path.expandvars(r"%APPDATA%\CherryStudioDev\Data\agents.db")
    c = sqlite3.connect(db)
    for sid in ("session_1791118518465_sdseqj234", "session_1791118334849_sz8dl5wz1"):
        print(sid, "->", c.execute("SELECT agent_session_id,model,agent_id FROM sessions WHERE id=?", (sid,)).fetchone())
        for r in c.execute("SELECT id,agent_session_id,name FROM sessions WHERE parent_session_id=?", (sid,)):
            print("   child:", r)


asyncio.run(main())
