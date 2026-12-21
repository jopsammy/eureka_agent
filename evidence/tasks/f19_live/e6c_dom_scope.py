# -*- coding: utf-8 -*-
"""e6c 探针4：DOM 归属分离验证——「委派异常」文案是否仅出自陈旧消息子树（与新鲜「历史重放」不同祖先）。"""
import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "f16_live")))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "f16_live", "pw_probe")))
from pw_lib import pw_connect, ev  # noqa: E402

PARENTS = {"PB": "session_1791118518465_sdseqj234", "PC": "session_1791118334849_sz8dl5wz1"}

ACTIVATE_JS = r"""(() => { const st = window.store.getState(); const c = st.runtime.chat;
  const agent = c.activeAgentId;
  window.store.dispatch({ type: 'runtime/setActiveSessionIdAction', payload: { agentId: agent, sessionId: __SID__ } });
  return true; })()"""

SCOPE_JS = r"""(() => {
  const leaves = (pred) => Array.from(document.querySelectorAll('*'))
    .filter(e => e.children.length === 0 && pred((e.textContent || '').trim()));
  const failEls = leaves(t => t === '委派异常' || /个委派失败$/.test(t));
  const freshEls = leaves(t => t.startsWith('历史重放') || t.startsWith('核态对账'));
  const msgRoot = (e) => {
    let cur = e;
    while (cur) {
      const insp = cur.getAttribute && cur.getAttribute('data-insp-path') || '';
      if (/Messages?\\(Message|GroupMessage|index)/.test(insp) || /MessageItem|Message\b/.test(insp)) return insp;
      cur = cur.parentElement;
    }
    return null;
  };
  const shareAncestor = (a, b) => {
    let cur = a;
    while (cur) { if (cur.contains && cur.contains(b)) return cur; cur = cur.parentElement; }
    return null;
  };
  // 找每个「委派异常」叶与任一「历史重放/核态对账」叶的最近共同祖先层级是否小到同一消息
  const pairs = [];
  for (const f of failEls) {
    for (const fr of freshEls) {
      const ca = shareAncestor(f, fr);
      if (ca) {
        const insp = ca.getAttribute && ca.getAttribute('data-insp-path');
        // 共同祖先若带 Message 级 insp，则同属一消息
        pairs.push({ same_msg: !!(insp && /Message/.test(insp)), ca_insp: (insp || '').slice(0, 90) });
      }
    }
  }
  // 消息容器级归属：枚举含 data-insp-path 含 Message.tsx 的容器，统计其内两类文案
  const containers = Array.from(document.querySelectorAll('[data-insp-path*="Message"]'))
    .filter(e => /Message(Item)?\.tsx/.test(e.getAttribute('data-insp-path') || ''));
  const perMsg = containers.map(c => {
    const insp = (c.getAttribute('data-insp-path') || '').slice(0, 100);
    const txt = (el, pred) => Array.from(el.querySelectorAll('*'))
      .filter(x => x.children.length === 0 && pred((x.textContent || '').trim())).length;
    return { insp, fail: txt(c, t => t === '委派异常' || /个委派失败$/.test(t)),
             fresh: txt(c, t => t.startsWith('历史重放') || t.startsWith('核态对账')),
             third: c.querySelectorAll('[data-delegation-third-state="restored-unknown"]').length };
  }).filter(m => m.fail > 0 || m.fresh > 0 || m.third > 0);
  return { fail_n: failEls.length, fresh_n: freshEls.length,
           same_msg_pairs: pairs.filter(p => p.same_msg).length, pairs_n: pairs.length,
           per_msg: perMsg };
})()"""


async def main():
    out = {}
    async with pw_connect() as w:
        for tag, sid in PARENTS.items():
            await ev(w.page, ACTIVATE_JS.replace("__SID__", json.dumps(sid)))
            await asyncio.sleep(8)  # 历史消息完整渲染窗
            out[tag] = await ev(w.page, SCOPE_JS)
            out[tag]["sid"] = sid
    print(json.dumps(out, ensure_ascii=False, indent=1))
    with open(os.path.join(HERE, "e6c_dom_scope.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    asyncio.run(main())
