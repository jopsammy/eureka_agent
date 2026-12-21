# -*- coding: utf-8 -*-
"""f13 B5 案32（f8⑤ 嵌套下钻复评，轻量）：H5 生效后重评「嵌套下钻」判定。
原判定（case27_f8_recheck_v2）：结构性不可满足——GN-004 task=deny 不能嵌套；
task 路径不产 SUBAGENT 块（F6-γ）。H5 后 eureka task=ask 可批 → 嵌套链有块/有条目，
复评中间层会话的下钻可达性：Sessions 面板条目 → 点击进入子会话视图 → 消息 DOM 非空。
判据：结构（条目在位/可进入/消息非空）+ 三值（原判定是否翻案）。
用法：python test_reports/f13_b5_case32.py r1|r2
"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b5_lib import (  # noqa: E402
    cdp_eval_sync, deleg_zone_dom, save, subagent_block_dom,
)

RUN = sys.argv[1] if len(sys.argv) > 1 else "r1"
EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B5"
SRC = sys.argv[2] if len(sys.argv) > 2 else "case29_d_b5_2_nest/r1.json"

with open(EV + "\\" + SRC.replace("/", "\\"), encoding="utf-8") as f:
    c29 = json.load(f)
chain = c29.get("chain", [])
rec = {"run": RUN, "src": SRC, "chain_meta": [
    {"layer": c["layer"], "id_tail": c["id"][-12:], "title": c["title"]} for c in chain]}
assert chain, "源链为空"

# 步0：确保 Sessions 面板挂载（未挂载则点击「会话」侧栏 tab）
ENSURE_PANEL = r"""
(() => {
  const tabs = [...document.querySelectorAll('button')].filter(b =>
    (b.textContent||'').trim() === '会话' && b.getBoundingClientRect().height > 10);
  if (!tabs.length) return 'NO_TAB';
  const vis = tabs.filter(b => b.getBoundingClientRect().width > 0);
  if (!vis.length) return 'NO_VISIBLE_TAB';
  vis[0].dispatchEvent(new MouseEvent('click', {bubbles: true}));
  return 'TAB_CLICKED';
})()"""
rec["ensure_panel"] = cdp_eval_sync(ENSURE_PANEL)
time.sleep(2.5)

rec["zone_before"] = deleg_zone_dom()
rec["block_before"] = subagent_block_dom()

# 步1：委派条目在场判定（结构：zone found + items 数）
zone = rec["zone_before"]
items_in = (zone or {}).get("items") or []
rec["items_present"] = bool((zone or {}).get("found")) and len(items_in) > 0

# 步2：点击第一个委派条目 → 进入子会话视图（母本 bb6_live5 三重判据）
TRIPLE_VIEW = r"""
(() => {
  const ta = !!document.querySelector('textarea');
  const backAlive = [...document.querySelectorAll('button,[role="button"]')].some(b =>
    ((b.textContent||'')+(b.title||'')).includes('返回主会话'));
  const msgs = [...document.querySelectorAll('[class*="message" i]')].length;
  const bodyLen = (document.body.innerText || '').length;
  const heads = [...document.querySelectorAll('h1,h2,h3')].map(x=>(x.textContent||'').trim().slice(0,16))
    .filter(Boolean).slice(0,3);
  return JSON.stringify({ta, backAlive, msgNodes: msgs, bodyLen, heads});
})()"""
ENTER = r"""
(() => {
  // 坐标点击：复用 deleg_zone_dom 同款条目探测，elementFromPoint 命中真实元素后点击
  const zone = [...document.querySelectorAll('div')].filter(d => {
    const t = d.textContent || '';
    return t.includes('Delegated') && t.length < 600 && d.getBoundingClientRect().width > 0;
  });
  const z = zone.sort((a, b) => a.textContent.length - b.textContent.length)[0];
  if (!z) return 'NO_ZONE';
  const items = [...z.querySelectorAll('div')].filter(el => {
    const cs = getComputedStyle(el);
    const t = (el.textContent || '').trim();
    return cs.cursor === 'pointer' && t.length > 0 && t.length < 30 && el.children.length <= 4
      && el.getBoundingClientRect().height > 16 && el.getBoundingClientRect().height < 60;
  }).sort((a,b)=>a.textContent.length-b.textContent.length);
  if (!items.length) return 'NO_CLICKABLE';
  const it = items[0];
  const r = it.getBoundingClientRect();
  const real = document.elementFromPoint(r.left + r.width/2, r.top + r.height/2) || it;
  const label = (it.textContent || '').trim().slice(0, 30);
  for (const ev of ['mousedown','mouseup','click']) {
    real.dispatchEvent(new MouseEvent(ev, {bubbles: true}));
    it.dispatchEvent(new MouseEvent(ev, {bubbles: true}));
  }
  return 'ENTERED:' + label;
})()"""
enter = cdp_eval_sync(ENTER)
rec["enter_click"] = enter
time.sleep(4)
rec["in_child_view"] = json.loads(cdp_eval_sync(TRIPLE_VIEW))

# 步3：消息 DOM 非空（结构）
iv = rec["in_child_view"]
rec["verdict_items"] = {
    "Sessions面板挂载(分态)": (zone or {}).get("sessionsPanelMounted"),
    "条目在位(zone found+items)": rec["items_present"],
    "可进入(click ENTERED)": str(enter).startswith("ENTERED"),
    "子会话视图三重(ta+返回键)": bool(iv.get("ta")) and bool(iv.get("backAlive")),
    "消息DOM非空(msgNodes>0)": (iv.get("msgNodes") or 0) > 0,
}
save(f"case32_f8v5_nested_drill/{RUN}.json", rec)
print("RUN", RUN, "src", SRC)
for k, v in rec["verdict_items"].items():
    print(" ", k, "=", v)
print("enter:", enter)
print("in_child_view:", rec["in_child_view"])
print("zone items:", items_in[:6])
