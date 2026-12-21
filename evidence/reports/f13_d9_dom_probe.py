# -*- coding: utf-8 -*-
"""f13 T7.5 / D9 绿侧器械修复前置诊断 r2：#/agents 视图 DOM 深探。
r1 结论：视图已挂载但无「添加会话」按钮，且有「跳过 SKIP」疑似导览蒙层。
r2 探：①aria-label/title 图标按钮 ②蒙层结构 ③点「会话」页签后再探。
落盘 evidence/T75/d9_fix/dom_probe_step0_r2.json
"""
import json
import os
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402

EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\T75\d9_fix"

DUMP_FULL = r"""
(() => {
  const aria = [...document.querySelectorAll('[aria-label], [title]')]
    .map(el => ({tag: el.tagName, al: (el.getAttribute('aria-label')||'').slice(0,40),
                 ti: (el.getAttribute('title')||'').slice(0,40),
                 cls: (el.className||'').toString().slice(0,60)}))
    .filter(x => x.al || x.ti);
  // 蒙层/导览检测
  const overlays = [...document.querySelectorAll('div')]
    .filter(el => {
      const s = getComputedStyle(el);
      return (s.position === 'fixed' || s.position === 'absolute') &&
             Number(s.zIndex) >= 100 && el.getBoundingClientRect().width > 400;
    })
    .map(el => ({cls: (el.className||'').toString().slice(0,80),
                 text: (el.innerText||'').trim().replace(/\s+/g,' ').slice(0,80),
                 z: getComputedStyle(el).zIndex}));
  return JSON.stringify({hash: location.hash, aria: aria.slice(0,40), overlays: overlays.slice(0,8)});
})()
"""

CLICK_SESSION_TAB = r"""
(() => {
  const tab = [...document.querySelectorAll('button, [role="tab"], div, span')]
    .find(el => (el.innerText || '').trim() === '会话' && el.getBoundingClientRect().width > 0);
  if (!tab) return 'NO_TAB';
  tab.click(); return 'CLICKED';
})()
"""

DUMP_BTNS = r"""
(() => {
  const btns = [...document.querySelectorAll('button')]
    .map(b => (b.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 40))
    .filter(t => t);
  const cand = [...document.querySelectorAll('button, [role="button"], a')]
    .filter(el => el.getBoundingClientRect().width > 0)
    .map(el => (el.innerText || el.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' '))
    .filter(t => t && t.length <= 24 && /添加|新建|会话|session|New|\+/.test(t));
  return JSON.stringify({hash: location.hash, n_btns: btns.length,
    btns: [...new Set(btns)].slice(0, 50), candidates: [...new Set(cand)].slice(0, 30)});
})()
"""


def main():
    out = {"t": time.strftime("%Y-%m-%d %H:%M:%S")}
    cdp_eval_sync("location.hash = '#/agents'")
    time.sleep(3)
    out["full"] = json.loads(cdp_eval_sync(DUMP_FULL))
    out["click_session_tab"] = cdp_eval_sync(CLICK_SESSION_TAB)
    time.sleep(2)
    out["after_tab_click"] = json.loads(cdp_eval_sync(DUMP_BTNS))
    os.makedirs(EV, exist_ok=True)
    p = os.path.join(EV, "dom_probe_step0_r2.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
