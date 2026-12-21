# -*- coding: utf-8 -*-
"""F20 G4 判据标定实勘：进入已中止子会话的子视图，转储真实终态呈现面 DOM。
一次性标定探针（只读，不造场景）——产出供 w6_p1p2.py P2 判据校准。"""
import asyncio
import json
import sys

sys.path.insert(0, r'D:\eureka_agent\test_reports\f20_live\wave')
from wlib import ev, pw_connect  # noqa: E402

DUMP_JS = r"""
(() => {
  const main = document.querySelector('main') || document.body;
  const blockTexts = Array.from(main.querySelectorAll('[data-block-id], .subagent-block, [class*="ubagent"], [class*="elegation"]'))
    .slice(0, 12).map(e => (e.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 160));
  const headerTexts = Array.from(main.querySelectorAll('header, [class*="eader"], [class*="itle"], [class*="tatus"], [class*="adge"]'))
    .slice(0, 20).map(e => (e.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 100));
  const TERM = /中止|停止|失败|完成|FAILED|ABORTED|aborted|failed|succeeded|委派|只读/i;
  const leafTerm = Array.from(main.querySelectorAll('div,span,p,section,article'))
    .filter(e => e.children.length === 0 && TERM.test((e.textContent || '').trim()))
    .slice(0, 30).map(e => (e.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 90));
  const fullText = (main.textContent || '').replace(/\s+/g, ' ').slice(0, 1200);
  return { url: location.href, blockTexts, headerTexts, leafTerm, fullText };
})()
"""

ENTRY_JS = r"""
(() => {
  const els = Array.from(document.querySelectorAll('[data-block-id], [class*="ubagent"], [class*="elegation"]'))
    .filter(e => (e.textContent || '').trim().length > 0);
  return els.slice(0, 6).map((e, i) => ({
    i, tag: e.tagName, cls: String(e.className).slice(0, 50),
    text: (e.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 60),
    x: Math.round(e.getBoundingClientRect().x), y: Math.round(e.getBoundingClientRect().y),
    w: Math.round(e.getBoundingClientRect().width), h: Math.round(e.getBoundingClientRect().height)
  }));
})()
"""


async def main():
    async with pw_connect() as w:
        entry = await ev(w.page, ENTRY_JS)
        print('MAIN delegation entries:', json.dumps(entry, ensure_ascii=False, indent=1))
        if not entry:
            print('no entry found — abort')
            return
        target = next((e for e in entry if e.get('w', 0) > 40 and e.get('h', 0) > 12), entry[0])
        await w.page.mouse.click(target['x'] + target['w'] // 2, target['y'] + target['h'] // 2)
        await asyncio.sleep(2.5)
        dump = await ev(w.page, DUMP_JS)
        out = r'D:\eureka_agent\test_reports\f20_live\wave\g4_subview_dom_dump.json'
        json.dump(dump, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('dump ->', out)
        print('url =', dump['url'])
        print('--- leafTerm ---')
        for t in dump['leafTerm']:
            print(' ', t)
        print('--- headerTexts (first 10) ---')
        for t in dump['headerTexts'][:10]:
            print(' ', t)


if __name__ == '__main__':
    asyncio.run(main())
