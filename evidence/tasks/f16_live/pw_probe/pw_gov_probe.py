# -*- coding: utf-8 -*-
"""即时探针：主视图消息流中委派组/块锚点状态。"""
import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from pw_lib import pw_connect, ev, log  # noqa: E402

JS = r"""(() => {
  const qa = (s) => Array.from(document.querySelectorAll(s));
  const st = window.store.getState();
  const chat = st.runtime.chat;
  const active = chat.activeSessionIdMap[chat.activeAgentId];
  return {
    active,
    hash: location.hash,
    govBlocks: qa('[data-gov-block]').map(e => e.getAttribute('data-gov-block')),
    delegationGroups: qa('[data-gov-block="delegation-group"]').length,
    delegatedBlocks: qa('[data-gov-block="delegated-block"]').length,
    collapseHeaders: qa('.ant-collapse-header').length,
    inspDelegation: qa('[data-insp-path*="elegation"]').map(e => e.getAttribute('data-insp-path')).slice(0, 10),
    messagesCount: qa('[data-insp-path*="Message"]').length,
    bodyHas委派: /委派/.test(document.body.textContent || ''),
    bodyTextHead: (document.body.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 400),
    loadingMap: st.runtime.loadingMap,
  };
})()"""


async def main():
    async with pw_connect() as w:
        r = await ev(w.page, JS)
        print(json.dumps(r, ensure_ascii=False, indent=1)[:3000])
        out = os.path.join(HERE, "pw_gov_probe.result.json")
        with open(out, "w", encoding="utf-8") as f:
            json.dump(r, f, ensure_ascii=False, indent=1)
        log(f"-> {out}")


asyncio.run(main())
