# -*- coding: utf-8 -*-
"""T9-N6a/E29-β：真实 dev 内驱动一次会话 → 新包导出（复用既有探针模式）。

产出：
  evidence/T9N/e29/beta/live_probe.json
  evidence/T9N/e29/beta/new_export/blackbox_*/（五件）
"""
import json
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"d:\eureka_agent\test_reports")
from f13_t9n_e29b_cdp import ev  # noqa: E402

EVID = r"d:\eureka_agent\evidence\T9N\e29\beta"
OUT_DIR = EVID + r"\new_export"
AGENT_WINDOW_S = 200

WATCH_JS = r"""(async () => {
  try {
    if (!window.api || !window.api.idePanel || typeof window.api.idePanel.watchRoots !== 'function') return { ok: false, why: 'no watchRoots api' };
    const r = await window.api.idePanel.watchRoots(['d:\\eureka_agent\\public']);
    await new Promise(rs => setTimeout(rs, 3500));
    return { ok: true, keys: Object.keys(r || {}), atMs: Date.now() };
  } catch (e) { return { ok: false, error: String(e) }; }
})()"""

SEND_JS = r"""((msg) => {
  const shell = document.querySelector('[data-testid=agent-session-inputbar-shell]');
  if (!shell) return { ok: false, why: 'no shell' };
  const ta = shell.querySelector('textarea');
  if (!ta) return { ok: false, why: 'no textarea' };
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, msg);
  ta.dispatchEvent(new Event('input', { bubbles: true }));
  return { ok: true, step: 'typed' };
})"""

SEND_CLICK_JS = r"""(() => {
  const shell = document.querySelector('[data-testid=agent-session-inputbar-shell]');
  const ta = shell && shell.querySelector('textarea');
  if (!ta) return { ok: false, why: 'no ta' };
  const kd = new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true, cancelable: true });
  ta.dispatchEvent(kd);
  return { ok: true, at: Date.now(), via: 'enter' };
})()"""

SNAP_JS = r"""(async () => {
  const bb = (window.api || {}).blackbox;
  if (!bb || typeof bb.getSnapshot !== 'function') return { present: false };
  try {
    const r = await bb.getSnapshot();
    const s = r && r.snapshot;
    if (!s) return { present: true, why: 'no snapshot' };
    const et = s.eventTail || {};
    const rp = s.rendererProbe || null;
    return {
      present: true,
      schemaVersion: s.meta && s.meta.schemaVersion,
      distMd5: s.meta && s.meta.distMd5,
      turnTrace: s.turnTrace ? { count: s.turnTrace.turns.length, turns: s.turnTrace.turns } : null,
      eventTail: {
        n: (et.events || []).length, seqCursor: et.seqCursor, firstSeq: et.firstSeq ?? null,
        dropped: et.droppedCount ?? null, suppressed: et.suppressedCount ?? null, aggregated: et.aggregatedCount ?? null,
        channelAlive: et.channelAlive,
        last5: (et.events || []).slice(-5).map(e => ({ seq: e.seq, type: e.type, src: e.source, summary: e.summary }))
      },
      delegation: s.delegation || null,
      governance: { pendingCount: s.governance.pendingCount, pendingListN: (s.governance.pendingList || []).length },
      wch: (s.processBus || []).filter(p => p.member === 'WCH').map(p => p.detail || null),
      m8: (s.moduleMatrix.cells || []).filter(c => c.unitId === 'M8'),
      chainLine: s.chainLine,
      rp: rp ? { asOfMs: rp.asOfMs, pulseAgeMs: rp.pulseAgeMs ?? null, lineState: rp.lineState ?? null, longTaskCount: rp.longTaskCount ?? null, revealRequests: rp.revealRequests ?? null, reportAgeMs: rp.reportAgeMs ?? null } : null
    };
  } catch (e) { return { present: true, why: 'getSnapshot failed: ' + String(e).slice(0, 160) }; }
})()"""

EXPORT_JS = r"""(async (dir) => {
  const bb = (window.api || {}).blackbox;
  if (!bb || typeof bb.exportDiagnostics !== 'function') return { ok: false, why: 'no export api' };
  try { const r = await bb.exportDiagnostics(dir); return { ok: true, exportPath: r && r.exportPath, atMs: Date.now() }; }
  catch (e) { return { ok: false, why: String(e).slice(0, 200) }; }
})"""

MSG = "请只回复四个字：黑盒自检。不要调用任何工具，不要做其他事。"


def save(o):
    with open(EVID + r"\live_probe.json", "w", encoding="utf-8") as f:
        json.dump(o, f, ensure_ascii=False, indent=2)


def main():
    out = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    out["obs_pre"] = ev(SNAP_JS, timeout=60)
    print("obs_pre turnTrace.count =", (out["obs_pre"].get("turnTrace") or {}).get("count"))

    out["watchRoots"] = ev(WATCH_JS, timeout=60)
    print("watchRoots ->", json.dumps(out["watchRoots"], ensure_ascii=False))
    out["baseline"] = ev(SNAP_JS, timeout=60)
    save(out)

    typed = ev(SEND_JS + "(" + json.dumps(MSG) + ")", timeout=60)
    out["typed"] = typed
    if not (isinstance(typed, dict) and typed.get("ok") is True):
        out["verdict"] = "FAIL_TYPE"; save(out); print("FAIL_TYPE", typed); return 1
    time.sleep(1.2)
    out["send"] = ev(SEND_CLICK_JS, timeout=60)
    save(out)
    print("send ->", out["send"])

    out["phase"] = "wait_turn"
    base_count = ((out["baseline"].get("turnTrace") or {}).get("count") or 0)
    deadline = time.time() + AGENT_WINDOW_S
    polls = 0
    snap = None
    while time.time() < deadline:
        time.sleep(3)
        polls += 1
        try:
            snap = ev(SNAP_JS, timeout=60)
        except Exception as e:
            out.setdefault("probe_errors", []).append(str(e)[:120])
            continue
        turns = (snap.get("turnTrace") or {}).get("turns") or []
        if turns and (snap.get("turnTrace") or {}).get("count", 0) > base_count and turns[-1].get("promptAdmittedAtMs") is not None:
            break
    out["polls"] = polls
    out["after_turn"] = snap
    save(out)
    print("after turn polls =", polls, "eventTail.n =", (snap or {}).get("eventTail", {}).get("n"))

    out["phase"] = "export"
    out["export"] = ev(EXPORT_JS + "(" + json.dumps(OUT_DIR) + ")", timeout=180)
    save(out)
    print("export ->", json.dumps(out["export"], ensure_ascii=False))

    turns = ((snap or {}).get("turnTrace") or {}).get("turns") or []
    out["verdict"] = "PASS" if (turns and turns[-1].get("promptAdmittedAtMs") is not None) else "INCONCLUSIVE"
    save(out)
    print(json.dumps({"verdict": out["verdict"], "turnTrace_count": len(turns), "last_turn": turns[-1] if turns else None,
                      "eventTail": (snap or {}).get("eventTail"), "wch": (snap or {}).get("wch")},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
