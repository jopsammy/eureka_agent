# -*- coding: utf-8 -*-
"""f13 B7 案组B 收口自检：四端口 + 核 health + pending 零残留 + awaiting 折叠桶归零
+ GES 通道活性 + 三方对账快照（D1 重判 2026-09-25，变更档 模块0-20260925-02：
K2C 应为 0=核有的 cherry 也应有；非 0 残留须逐条归因到具体会话 id 与成因，未归因即红）
+ 两案证据文件存在性核查 + 面板复位（关面板还原案组A 收口形态）。"""
import json
import os
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b6a_lib import ports_green, recon3  # noqa: E402
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b5c_lib import u6store  # noqa: E402
from test_reports.f13_b7_lib import pending_summary, save  # noqa: E402

ALIVE = r"""
(async () => {
  try {
    const s = await window.api.blackbox.getSnapshot();
    return JSON.stringify({channelAlive: (s.snapshot||{}).eventTail?.channelAlive ?? null});
  } catch (e) { return JSON.stringify({err: String(e).slice(0,100)}); }
})()"""

TOGGLE_PANEL = r"""
(() => {
  const btn = [...document.querySelectorAll('button')].find(b => (b.title || '').includes('IDE 面板'));
  if (!btn) return JSON.stringify({ok: false, why: 'no_btn'});
  btn.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  return JSON.stringify({ok: true, clicked: btn.title});
})()"""

FOLD = r"""
(() => {
  const rootEl = document.getElementById('root');
  const fkey = rootEl && Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));
  if (!fkey) return JSON.stringify({ err: 'no container' });
  let f = rootEl[fkey]; let store = null; let hop = 0;
  while (f && hop < 4000 && !store) {
    if (f.memoizedProps && f.memoizedProps.store && typeof f.memoizedProps.store.getState === 'function') { store = f.memoizedProps.store; break; }
    f = f.child !== null && f.child !== undefined ? f.child : (f.sibling !== null && f.sibling !== undefined ? f.sibling : (f.return ? f.return.sibling : null));
    hop++;
  }
  if (!store) return JSON.stringify({ err: 'no store' });
  const u6 = store.getState().u6Signal || {};
  const folded = new Map();
  for (const sigId of (u6.awaitingHuman || [])) {
    const sig = (u6.bySignalId || {})[sigId];
    const p = (sig || {}).payload || {};
    if (typeof p.submission_id !== 'string') continue;
    if (p.state === 'enter') folded.set(p.submission_id, 1);
    else if (p.state === 'clear') folded.delete(p.submission_id);
  }
  const bar = document.querySelector('[data-testid="u6-awaiting-human"]');
  return JSON.stringify({foldedN: folded.size, barPresent: !!bar});
})()"""

rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
rec["ports"] = ports_green()
rec["pending_final"] = pending_summary()
try:
    rec["channel_alive"] = json.loads(cdp_eval_sync(ALIVE))
except Exception as e:
    rec["channel_alive"] = {"err": str(e)[:100]}
try:
    rec["await_fold"] = json.loads(cdp_eval_sync(FOLD))
except Exception as e:
    rec["await_fold"] = {"err": str(e)[:100]}
rec["u6store"] = u6store()
rec["recon"] = recon3("b7_casegroupB_closeout")

# 面板复位（case60 开面 → 关面还原）
try:
    rec["panel_close"] = json.loads(cdp_eval_sync(TOGGLE_PANEL))
except Exception as e:
    rec["panel_close"] = {"err": str(e)[:100]}

EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B7"
expect = [
    "t0_env_casegroupB/t0.json",
    "case59_x2_dualpending/r1.json", "case59_x2_dualpending/r1_rescue_reload.json",
    "case59_x2_dualpending/r1b.json", "case59_x2_dualpending/diag2_eventtail.json",
    "case59_x2_dualpending/revive_ges.json", "case59_x2_dualpending/r2_prep_reload.json",
    "case59_x2_dualpending/r2.json", "case59_x2_dualpending/r3.json",
    "case60_x7_multiroot_lock/prediag.json", "case60_x7_multiroot_lock/prediag2.json",
    "case60_x7_multiroot_lock/r1.json", "case60_x7_multiroot_lock/r2.json",
    "case60_x7_multiroot_lock/r3.json",
]
rec["evidence_files"] = {rel: os.path.exists(os.path.join(EV, rel)) for rel in expect}
save("closeout_casegroupB.json", rec)
print(json.dumps({"ports": rec["ports"], "pending_n": len(rec["pending_final"]),
                  "channel_alive": rec["channel_alive"], "await_fold": rec["await_fold"],
                  "k2c_n": rec["recon"]["k2c_n"], "c2k_n": rec["recon"]["c2k_n"],
                  "files_all_present": all(rec["evidence_files"].values())},
                 ensure_ascii=False, indent=1))
