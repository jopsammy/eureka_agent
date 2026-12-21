# -*- coding: utf-8 -*-
"""案50 补验二：环结构勘正（s.snapshot.sessionRing）+ 会话视图进入后消息回填 + 日志定位。只读。"""
import glob
import json
import os
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b6_lib import save  # noqa: E402

rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}

# 1. 环结构勘正
rec["ring"] = cdp_eval_sync(
    "(async () => { try { const s = await window.api.blackbox.getSnapshot();"
    " const snap = s.snapshot || {}; const ring = snap.sessionRing || snap.ring || null;"
    " return JSON.stringify({snapKeys: Object.keys(snap).slice(0, 30),"
    " ringKeys: ring ? Object.keys(ring) : null, totalCount: ring ? ring.totalCount : null,"
    " ringSample: ring && ring.sessions ? (ring.sessions[0] || null) : null});"
    " } catch(e) { return JSON.stringify({err: String(e).slice(0,150)}); } })()")

# 2. 当前视图状态 + 会话条目在场性
rec["view"] = cdp_eval_sync(
    r"""(() => {
  const items = [...document.querySelectorAll('[data-rfd-drag-handle-draggable-id]')]
    .map(e => e.getAttribute('data-rfd-drag-handle-draggable-id'))
    .filter(v => /^session_\d+_/.test(v || ''));
  const ta = document.querySelectorAll('textarea').length;
  const back = [...document.querySelectorAll('button')].some(b => (b.textContent||'').includes('返回主会话'));
  return JSON.stringify({href: location.href, sessItems: items.length, sample: items.slice(0,3), textarea: ta, inChildView: back});
})()""")

# 3. 日志文件盘点（找 06:5x Kernel 行的真实载体）
cands = glob.glob(os.path.join(os.environ["APPDATA"], "cherrystudioDev", "logs", "app.*.log"))
rec["log_files"] = [os.path.basename(p) for p in sorted(cands)[-5:]]
hits = []
for p in sorted(cands)[-2:]:
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            for l in f:
                if ("06:5" in l[:60] or "06:5" in l[:6]) and any(
                        k in l for k in ("Kernel", "opencode", "Spawning", "healthy", "ensureReady")):
                    hits.append(os.path.basename(p) + " | " + l.strip()[:200])
    except Exception as e:
        hits.append(f"{p} ERR {e}")
rec["kernel_lines"] = hits[-20:]

path = save("case50_killoff/r1_followup2.json", rec)
print(json.dumps(rec, ensure_ascii=False, indent=1)[:3500])
print("saved:", path)
