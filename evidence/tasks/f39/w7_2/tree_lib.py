# -*- coding: utf-8 -*-
"""W7-2 shared helpers for f39 W1 residual live probes (dev-45).

Reuses live_common (CDP + kernel + cherry db). Adds: tree build, node snapshot,
renderer terminal-facts (localStorage) read, mutation observer, red-first helper.
Read-only on product; writes only test_reports/f39/w7_2/.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
LIVE = r"D:\eureka_agent\test_reports\f39\w7\live_20261105"
if LIVE not in sys.path:
    sys.path.insert(0, LIVE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import live_common as L  # noqa: E402

OUT = HERE


def write(name, payload):
    path = name if os.path.isabs(name) else os.path.join(OUT, name)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
    return path


def progress(obj):
    print("PROGRESS " + json.dumps(obj, ensure_ascii=False), flush=True)
    pf = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if pf:
        try:
            with open(pf, "a", encoding="utf-8") as fh:
                fh.write("PROGRESS " + json.dumps(obj, ensure_ascii=False) + "\n")
        except Exception:
            pass


NODES_JS = r"""
(() => {
  const qa=(s)=>Array.from(document.querySelectorAll(s));
  const attr=(e,k)=>(e?e.getAttribute(k):null);
  const rec = document.querySelector('[data-terminal-record="true"]');
  return {
    href: location.href,
    timeOrigin: performance.timeOrigin,
    nodes: qa('[data-cluster-node]').map(el=>({
      id: attr(el,'data-cluster-node'), depth: attr(el,'data-cluster-depth'),
      state: attr(el,'data-state') || attr(el,'data-cluster-state'),
      activity: attr(el,'data-node-activity'), runId: attr(el,'data-run-id'),
      terminated: attr(el,'data-cluster-terminated'),
      bucket: attr(el,'data-cluster-bucket'), role: attr(el,'data-cluster-role')
    })),
    nodeCount: qa('[data-cluster-node]').length,
    receipts: qa('[data-terminal-record="true"]').length,
    receiptFrame: rec ? rec.getAttribute('data-frame-id') : null,
    receiptScope: rec ? rec.getAttribute('data-terminal-record-scope') : null,
    runningResidue: qa('[data-cluster-node][data-state="running"]').length,
    panelOpen: !!document.querySelector('[data-cluster-panel-root]'),
    stopPresent: !!(document.querySelector('svg.lucide-circle-pause, .lucide-circle-pause'))
  };
})()
"""


def facts_js(root_cherry):
    return r"""
    (() => {
      const root = %s;
      const keys = [];
      for (let i=0;i<localStorage.length;i++){
        const k = localStorage.key(i) || '';
        if (k.indexOf('eureka:cluster-terminal-facts:') === 0) keys.push(k);
      }
      const out = { rootKey: 'eureka:cluster-terminal-facts:' + (root || 'none'), keys: keys, facts: {} };
      try {
        const raw = localStorage.getItem(out.rootKey);
        if (raw) out.facts = JSON.parse(raw) || {};
      } catch(e) { out.err = String(e); }
      return out;
    })()
    """ % json.dumps(root_cherry or "")


STOP_CLICK_JS = r"""
(() => {
  const icon = document.querySelector('svg.lucide-circle-pause, .lucide-circle-pause');
  const btn = icon ? icon.closest('button') : null;
  if (!btn) return {ok:false, reason:'no_stop'};
  const info = {aria: btn.getAttribute('aria-label'), title: btn.getAttribute('title'), disabled: !!btn.disabled};
  btn.click();
  return {ok:true, info, t: Date.now()};
})()
"""


def observer_js(leaf_cherry):
    return r"""
    (() => {
      const leaf = %s;
      const preRec = document.querySelector('[data-terminal-record="true"]');
      const preFrame = preRec ? preRec.getAttribute('data-frame-id') : null;
      window.__w72 = { leaf: leaf, preFrame: preFrame, cancelledAt: null, recordAt: null,
                       recordFrame: null, leafStateAtCancel: null, events: [] };
      const now = () => performance.now();
      const tick = () => {
        const s = window.__w72;
        const el = document.querySelector('[data-cluster-node="' + leaf + '"]');
        if (s.cancelledAt === null && el && (el.getAttribute('data-state') === 'cancelled'
            || el.getAttribute('data-state') === 'failed'
            || el.getAttribute('data-cluster-terminated') === 'true')) {
          s.cancelledAt = now();
          s.leafStateAtCancel = el.getAttribute('data-state');
        }
        const rec = document.querySelector('[data-terminal-record="true"]');
        if (rec) {
          const f = rec.getAttribute('data-frame-id');
          if (s.recordAt === null && f && f !== s.preFrame) {
            s.recordAt = now();
            s.recordFrame = f;
          }
        }
      };
      const obs = new MutationObserver(tick);
      obs.observe(document.body, { subtree:true, attributes:true, childList:true });
      window.__w72.obs = obs;
      tick();
      return { ok:true, leaf, preFrame };
    })()
    """ % json.dumps(leaf_cherry)


READ_OBS_JS = r"""
(() => {
  const s = window.__w72;
  if (!s) return { present:false };
  return {
    present: true, leaf: s.leaf, preFrame: s.preFrame,
    cancelledAt: s.cancelledAt, recordAt: s.recordAt, recordFrame: s.recordFrame,
    leafStateAtCancel: s.leafStateAtCancel,
    deltaMs: (s.cancelledAt !== null && s.recordAt !== null) ? Math.abs(s.recordAt - s.cancelledAt) : null
  };
})()
"""


async def snapshot(cdp):
    return await cdp.eval(NODES_JS) or {}


async def wait_dom_nodes(cdp, target, leaf, budget_s=20.0):
    """Poll DOM until both target and leaf cluster nodes are rendered (instrumentation)."""
    start = time.monotonic()
    last = {}
    while time.monotonic() - start < budget_s:
        last = await snapshot(cdp)
        by = {n.get("id"): n for n in last.get("nodes") or []}
        if target in by and leaf in by:
            last["ready"] = True
            return last
        await asyncio.sleep(0.3)
    last["ready"] = False
    return last


def dom_root_of(snap):
    for n in snap.get("nodes") or []:
        if str(n.get("depth")) == "0":
            return n.get("id")
    return None


async def facts_of(cdp, root_cherry):
    return await cdp.eval(facts_js(root_cherry)) or {}


async def wait_tree(cdp, kernel_ids_hint, nonce, require_leaf_busy=True, budget_s=100.0, root_kernel=None):
    """Wait until root -> B -> C tree exists (B and C registered) and (optionally) C busy."""
    start = time.monotonic()
    last = {}
    t0 = L.now_ms()
    rk = root_kernel
    while time.monotonic() - start < budget_s:
        if not rk and kernel_ids_hint:
            rk = (L.kernel_ids_for([kernel_ids_hint]) or {}).get(kernel_ids_hint)
        if not rk:
            for s in L.kernel_sessions(240):
                sid = s.get("id")
                if not sid or s.get("parentID"):
                    continue
                if int((s.get("time") or {}).get("updated") or 0) < t0:
                    continue
                if nonce in json.dumps(L.kernel_messages(sid), ensure_ascii=False):
                    rk = sid
                    break
        if not rk:
            await asyncio.sleep(1.5)
            continue
        tree = L.session_tree(rk, depth=5)
        st = L.kernel_map_status()
        edges = tree.get("edges") or {}
        b = (edges.get(rk) or [None])[0]
        c = (edges.get(b) or [None])[0] if b else None
        last = {"root_kernel": rk, "target_kernel": b, "leaf_kernel": c,
                "status": {s: st.get(s) for s in tree.get("sessions") or []}}
        if b and c:
            m2 = L.kernel_to_cherry_map()
            last["cherry"] = {"root": (m2.get(rk) or {}).get("cherry"),
                              "target": (m2.get(b) or {}).get("cherry"),
                              "leaf": (m2.get(c) or {}).get("cherry")}
            leaf_busy = st.get(c) == "busy"
            if (leaf_busy or not require_leaf_busy) and last["cherry"]["root"] and last["cherry"]["target"] and last["cherry"]["leaf"]:
                last["ready"] = True
                last["waited_ms"] = round((time.monotonic() - start) * 1000, 1)
                return last
        await asyncio.sleep(1.5)
    last["waited_ms"] = round((time.monotonic() - start) * 1000, 1)
    return last


def red_first_t9():
    """T9 oracle must be able to go red on negative sample (non-tautological)."""
    def oracle(delta, frame_equal):
        return (delta is not None and delta <= 200) and bool(frame_equal)
    assert oracle(120, True) is True
    assert oracle(500, True) is False       # delta too large -> red
    assert oracle(120, False) is False      # frame mismatch -> red
    return {"ok": True, "negative_cases": ["delta>200", "frame_mismatch"]}


def red_first_s3():
    def oracle(root_stopped, desc_stopped, delivered, residue):
        return bool(root_stopped) and bool(desc_stopped) and bool(delivered) and residue == 0
    assert oracle(True, True, True, 0) is True
    assert oracle(False, True, True, 0) is False
    assert oracle(True, True, False, 0) is False
    assert oracle(True, True, True, 1) is False
    return {"ok": True, "negative_cases": ["root_busy", "record_absent", "running_residue"]}
