# -*- coding: utf-8 -*-
"""f13 B5 案26（D-B5-1b）F5 委派区呈现归零：task 委派进行中/完成后双时点 DOM 断言
+ Dexie message_blocks SUBAGENT 块检索 + 子会话进出往返（母本 bb6_live5 三重判据/三重反转）。
r1 = 委派双时点；r2 = 往返（若委派区有条目）。判据：结构（DelegatedList DOM）+ 差分。
用法：python test_reports/f13_b5_case26.py r1
"""
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import now_ms, wait_done  # noqa: E402
from test_reports.f13_b4_lib import brg_post, log_size  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session  # noqa: E402
from test_reports.f13_b5_lib import (  # noqa: E402
    badge_count, cdp_eval_sync, core_children_of, core_permission_reply,
    deleg_count_dom, deleg_zone_dom, save, wait_ask,
)

RUN = sys.argv[1] if len(sys.argv) > 1 else "r1"
MARKER = f"B5-C26-{RUN}"

# 母本 bb6_live5 三重判据（子会话视图）与三重反转（返回后）
TRIPLE_VIEW = r"""
(() => {
  const dlgBtn = [...document.querySelectorAll('button')].some(b => (b.textContent||'').includes('在委派区查看'));
  const ta = !!document.querySelector('textarea');
  const backAlive = [...document.querySelectorAll('button,[role="button"]')].some(b => ((b.textContent||'')+(b.title||'')).includes('返回主会话'));
  const heads = [...document.querySelectorAll('h1,h2,h3')].map(x=>(x.textContent||'').trim().slice(0,18)).filter(Boolean).slice(0,3);
  return JSON.stringify({ dlgBtn, ta, backAlive, heads });
})()"""

CLICK_BACK = r"""
(() => {
  const hits = [...document.querySelectorAll('button,[role="button"]')].filter(b => {
    const r = b.getBoundingClientRect();
    return r.width > 0 && ((b.textContent||'')+(b.title||'')).includes('返回主会话');
  });
  if (!hits.length) return 'NO_HIT';
  hits[0].dispatchEvent(new MouseEvent('mousedown', {bubbles:true}));
  hits[0].dispatchEvent(new MouseEvent('mouseup', {bubbles:true}));
  hits[0].dispatchEvent(new MouseEvent('click', {bubbles:true}));
  return 'CLICKED';
})()"""

# Dexie message_blocks 异步检索（SUBAGENT/委派块）
DEXIE_BLOCKS = r"""
(async () => {
  const dbs = await indexedDB.databases();
  const has = dbs.map(d => d.name).filter(n => n && n.includes('Cherry'));
  function readBlocks(name) {
    return new Promise((resolve) => {
      const req = indexedDB.open(name);
      req.onsuccess = () => {
        const db = req.result;
        if (!db.objectStoreNames.contains('message_blocks')) { resolve({db:name, err:'no_store'}); return; }
        const tx = db.transaction('message_blocks', 'readonly');
        const st = tx.objectStore('message_blocks');
        const all = st.getAll();
        all.onsuccess = () => {
          const rows = all.result || [];
          const sub = rows.filter(r => {
            const t = String(r.type || '').toLowerCase();
            const j = JSON.stringify(r);
            return t.includes('subagent') || j.includes('childSessionId') || j.includes('delegationId');
          });
          resolve({db: name, total: rows.length, subCount: sub.length,
                   subSample: sub.slice(-4).map(r => ({id: String(r.id).slice(0,20),
                     type: r.type, msgId: String(r.messageId||'').slice(0,24),
                     status: r.status || (r.metadata && r.metadata.status),
                     child: r.childSessionId || (r.metadata && r.metadata.childSessionId)}))});
          db.close();
        };
      };
      req.onerror = () => resolve({db:name, err:'open_err'});
    });
  }
  const out = [];
  for (const n of has) out.push(await readBlocks(n));
  return JSON.stringify(out);
})()"""


def dexie_blocks():
    try:
        return cdp_eval_sync(DEXIE_BLOCKS)
    except Exception as e:
        return f"ERR {str(e)[:150]}"


rec = {"run": RUN, "marker": MARKER}
sid = active_eureka_session()
rec["parent_sid"] = sid
rec["baseline_dom"] = {"zone": deleg_zone_dom(), "count": deleg_count_dom(), "badge": badge_count()}
rec["baseline_dexie"] = dexie_blocks()

PROMPT = (f"用 task 工具委派一个 eureka 类型子代理，任务：只回复文本 {MARKER}，"
          "不做任何其他事。拿到回复后原样报告。")
t0 = now_ms()
code, body = brg_post(f"/api/session/{sid}/prompt",
                      {"prompt": {"text": PROMPT}, "agent": "eureka"}, timeout=60)
rec["inject"] = {"http": code, "t0": t0}
ask = wait_ask(log_size(), "task", timeout=240, interval=2)
rec["ask"] = bool(ask)
if ask:
    rec["reply"] = core_permission_reply(ask["rid"], "once", f"f13-B5 case26 {RUN}")[0]
    # 进行中采样（reply 后立即——委派块创建窗口）
    time.sleep(2)
    rec["during_dom"] = {"zone": deleg_zone_dom(), "count": deleg_count_dom()}
    time.sleep(4)
    rec["during_dom_2"] = {"zone": deleg_zone_dom(), "count": deleg_count_dom()}

msgs, done, _snaps = wait_done(sid, t0, timeout=360)
rec["parent_done"] = done
rec["after_dom"] = {"zone": deleg_zone_dom(), "count": deleg_count_dom()}
rec["after_dexie"] = dexie_blocks()
rec["children_new"] = core_children_of(sid, t0)
rec["badge_after"] = badge_count()

# 子会话进出往返（若委派区有可点条目）
zone = (rec["after_dom"].get("zone") or {})
if zone.get("found") and zone.get("items"):
    rec["roundtrip"]["enter"] = "SKIP_NO_IMPL"
rec["roundtrip"] = {}
if zone.get("found"):
    # 点击委派区第一个条目（母本 ENTER_CHILD）
    enter = cdp_eval_sync(r"""
(() => {
  const zone = [...document.querySelectorAll('div')].filter(d => {
    const t = d.textContent || '';
    return t.includes('Delegated') && t.length < 600 && d.getBoundingClientRect().width > 0;
  });
  const z = zone.sort((a, b) => a.textContent.length - b.textContent.length)[0];
  if (!z) return 'NO_ZONE';
  const clickable = [...z.querySelectorAll('[draggable], [role="button"], button, div[class*="item"]')]
    .filter(el => el.getBoundingClientRect().height > 20)[0];
  if (!clickable) return 'NO_CLICKABLE';
  const label = (clickable.textContent || '').trim().slice(0, 30);
  clickable.dispatchEvent(new MouseEvent('click', {bubbles: true}));
  return 'ENTERED:' + label;
})()""")
    rec["roundtrip"]["enter"] = enter
    time.sleep(3)
    rec["roundtrip"]["in_child_view"] = cdp_eval_sync(TRIPLE_VIEW)
    back = cdp_eval_sync(CLICK_BACK)
    rec["roundtrip"]["back_click"] = back
    time.sleep(2.5)
    rec["roundtrip"]["after_back_view"] = cdp_eval_sync(TRIPLE_VIEW)
else:
    rec["roundtrip"] = {"skip_reason": "委派区 found=false——task 路径委派无委派区条目，无可进出的子会话视图"}

rec["verdict"] = {
    "委派区_found_before": rec["baseline_dom"]["zone"].get("found"),
    "委派区_found_during": (rec.get("during_dom", {}).get("zone") or {}).get("found"),
    "委派区_found_after": (rec["after_dom"]["zone"] or {}).get("found"),
    "subagent主线块_after": (rec["after_dom"]["count"] or {}).get("subBlocks"),
    "dlgBtn_after": (rec["after_dom"]["count"] or {}).get("dlgBtn"),
    "子会话在核": bool(rec["children_new"]),
    "parent_done": done,
    "往返": ("已执行" if "enter" in rec.get("roundtrip", {}) else rec["roundtrip"].get("skip_reason", "—")),
}

# r2 增补：task 委派在主线的实际呈现形态（工具调用卡 dump + 全 body 扫描）
rec["taskcard_dom"] = cdp_eval_sync(r"""
(() => {
  const els = [...document.querySelectorAll('*')].filter(el =>
    el.children.length <= 2 && /子代理（eureka|task id ses_/.test(el.textContent || '')
    && el.getBoundingClientRect().height > 5);
  const pick = els.sort((a,b)=>(a.textContent||'').length-(b.textContent||'').length)[0];
  if (!pick) return 'NO_TASKCARD';
  let host = pick;
  for (let i = 0; i < 8 && host.parentElement; i++) { host = host.parentElement;
    const r = host.getBoundingClientRect();
    if (r.width > 200 && r.height > 24 && String(host.className).length > 3) break; }
  return JSON.stringify({leaf: (pick.textContent||'').slice(0,80),
    hostCls: String(host.className).slice(0,80),
    hostTag: host.tagName, hostRect: {w: Math.round(host.getBoundingClientRect().width), h: Math.round(host.getBoundingClientRect().height)},
    bodyScan: {delegated: (document.body.innerText||'').includes('Delegated'),
               weipai: (document.body.innerText||'').includes('委派区')}});
})()""")
rec["body_scan"] = cdp_eval_sync(r"""
(() => { const b = document.body.innerText || '';
  return JSON.stringify({len: b.length, hasDelegated: b.includes('Delegated'),
    hasWeipaiZone: b.includes('委派区'), hasZidaili: b.includes('子代理')}); })()""")

save(f"case26_f5_deleg_zone/{RUN}.json", rec)
print("RUN", RUN)
for k, v in rec["verdict"].items():
    print(" ", k, "=", v)
print("dexie_after:", str(rec["after_dexie"])[:400])
print("children:", [(c["id"][-10:], c["agent"], c["title"][:40]) for c in rec["children_new"]])
print("taskcard:", rec.get("taskcard_dom"))
print("body_scan:", rec.get("body_scan"))
if "in_child_view" in rec.get("roundtrip", {}):
    print("in_child:", rec["roundtrip"]["in_child_view"])
    print("after_back:", rec["roundtrip"]["after_back_view"])
